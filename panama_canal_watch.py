"""
panama_canal_watch.py -- Asifah Analytics -- WHA backend
v1.0.0 -- 6 December 2026

THE CANAL, READ IN THE ORDER THINGS GO WRONG
  1. WATER  -- Gatun Lake level (Panama Canal Authority's own published data).
               The lake feeds the locks. When it falls, the ACP cuts the
               maximum draft first, then the number of daily transits.
  2. DRAFT  -- the maximum draft and daily-transit limits the ACP announces,
               read from news reports (EN / ES) with the outlet named.
  3. SHIPS  -- daily ship counts through the canal against the 2025 average
               (IMF PortWatch, already read by the ME backend's
               chokepoint_transits.py and stored in shared Redis -- this
               module only READS it), plus the Strait of Magellan, the backup
               route when the canal tightens.

Water leads, draft follows, ships come last. A falling lake with ships still
normal is the early warning; ships falling is the event.

WHY IT MATTERS (the So What)
  About 5% of world seaborne trade and the main route for US Gulf grain and
  LNG to Asia. In the 2023-24 drought the ACP cut daily transits and slots
  sold at auction for record prices; ships went round South America instead.
  The same water also supplies drinking water for half of Panama's people --
  so a dry year is a domestic political fight as well as a shipping one.

SOURCES (all free, no keys)
  * Gatun Lake history (CSV) and projection (CSV) from evtms-rpts.pancanal.com.
    Rachel, Dec 6 2026: read them straight from the ACP; if the page changes,
    this module says "unread, not calm" and we fix it when it breaks.
  * Google News RSS (EN / ES) for draft and transit notices.
  * Redis chokepoint:transits:v1 (IMF PortWatch, written by the ME backend).

OUTPUT
  Redis  panama:canal:watch   full payload (TTL 30h), refreshed every 12h
  GET    /api/wha/panama/canal              cached read (never fetches on a page load
                                            unless nothing is stored yet)
  GET    /api/wha/panama/canal?force=true   rescan (public force gate, 15 min)

Nothing here calls Claude. Absence-honest: any source that cannot be read is
labelled unread; no number is ever guessed.

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

import os
import re
import io
import csv
import json
import time
import threading
from datetime import datetime, timezone, date, timedelta
from urllib.parse import quote_plus

import requests

try:
    import feedparser
except ImportError:                                   # pragma: no cover
    feedparser = None

try:
    from evidence_gate import outlet_of, drop_stale
except ImportError:                                   # pragma: no cover
    def outlet_of(a):
        return str(a.get('source') or 'unknown').lower()

    def drop_stale(a, max_age_days=10):
        return list(a), 0

__version__ = '1.0.0'

UPSTASH_REDIS_URL = os.environ.get('UPSTASH_REDIS_URL') or os.environ.get('UPSTASH_REDIS_REST_URL')
UPSTASH_REDIS_TOKEN = os.environ.get('UPSTASH_REDIS_TOKEN') or os.environ.get('UPSTASH_REDIS_REST_TOKEN')

CACHE_KEY = 'panama:canal:watch'
TRANSITS_KEY = 'chokepoint:transits:v1'          # written by the ME backend (chokepoint_transits.py)
TTL_SECONDS = 30 * 3600
SCAN_INTERVAL_SECONDS = 12 * 3600
UA = 'Mozilla/5.0 (compatible; AsifahAnalytics-WHA/panama_canal_watch %s; +https://asifahanalytics.com)' % __version__

GATUN_HISTORY_URL = 'https://evtms-rpts.pancanal.com/eng/h2o/Download_Gatun_Lake_Water_Level_History.csv'
GATUN_PROJECTION_URL = 'https://evtms-rpts.pancanal.com/eng/h2o/Gatun_Water_Level_Projection.csv'
GATUN_PAGE = 'https://evtms-rpts.pancanal.com/eng/h2o/index.html'

# Gatun Lake is reported in FEET above sea level. Plausible operating range;
# anything outside is a parsing error, never a reading.
LEVEL_MIN_FT, LEVEL_MAX_FT = 70.0, 92.0
# Reference points (ACP public reporting): the lake's maximum operating level is
# about 87.5 ft; the 2023-24 drought took it below 80 ft, when transits were cut.
REF_FULL_FT = 87.5
REF_DROUGHT_FT = 80.0

NEWS_QUERIES = [
    ('Panama Canal draft restriction', 'en-US', 'US', 'US:en'),
    ('Panama Canal daily transits', 'en-US', 'US', 'US:en'),
    ('Panama Canal Gatun Lake', 'en-US', 'US', 'US:en'),
    ('Canal de Panamá calado', 'es-419', 'PA', 'PA:es-419'),
    ('Canal de Panamá tránsitos diarios', 'es-419', 'PA', 'PA:es-419'),
    ('lago Gatún nivel', 'es-419', 'PA', 'PA:es-419'),
]
_DRAFT_RX = re.compile(r'(?:draft|draught|calado)[^.]{0,60}?(\d{2}(?:[.,]\d{1,2})?)\s*(?:feet|foot|ft|pies)'
                       r'|(\d{2}(?:[.,]\d{1,2})?)\s*(?:feet|foot|ft|pies)[^.]{0,40}?(?:draft|draught|calado)', re.I)
_TRANSITS_RX = re.compile(r'(\d{2})\s*(?:daily transits|transits (?:a|per) day|tr[aá]nsitos diarios|'
                          r'tr[aá]nsitos por d[ií]a|buques diarios|vessels (?:a|per) day)', re.I)
_RESTRICT_WORDS = ('restrict', 'restricción', 'restriccion', 'reduce', 'reduces', 'cut', 'cuts', 'limit',
                   'limita', 'lower', 'reduc', 'recorta')
_EASE_WORDS = ('lift', 'lifts', 'eases', 'ease', 'increase', 'increases', 'raises', 'aumenta', 'levanta',
               'elimina', 'amplía', 'amplia')

_lock = threading.Lock()
_mem = {'data': None, 'at': 0.0}


# ── Redis ────────────────────────────────────────────────────────────────
def _redis_get(key):
    if not (UPSTASH_REDIS_URL and UPSTASH_REDIS_TOKEN):
        return None
    try:
        r = requests.get(f'{UPSTASH_REDIS_URL}/get/{key}',
                         headers={'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}'}, timeout=6)
        raw = r.json().get('result')
        return json.loads(raw) if raw else None
    except Exception:
        return None


def _redis_set(key, value, ttl=TTL_SECONDS):
    if not (UPSTASH_REDIS_URL and UPSTASH_REDIS_TOKEN):
        return False
    try:
        r = requests.post(f'{UPSTASH_REDIS_URL}/setex/{key}/{int(ttl)}',
                          headers={'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}'},
                          data=json.dumps(value, default=str), timeout=8)
        return r.status_code == 200
    except Exception:
        return False


# ── 1. WATER ─────────────────────────────────────────────────────────────
def _decode(raw):
    """The ACP files are not plain UTF-8 (WebFetch saw them as binary): try the
    usual suspects, UTF-16 first when there is a byte-order mark."""
    if raw[:2] in (b'\xff\xfe', b'\xfe\xff'):
        try:
            return raw.decode('utf-16')
        except Exception:
            pass
    for enc in ('utf-8-sig', 'utf-16', 'cp1252', 'latin-1'):
        try:
            txt = raw.decode(enc)
            if txt.count('\x00') < 5:
                return txt
        except Exception:
            continue
    return ''


_DATE_FORMATS = ('%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y', '%Y/%m/%d', '%d-%b-%Y', '%d-%b-%y', '%b %d, %Y',
                 '%m/%d/%y', '%Y-%m-%d %H:%M:%S', '%m/%d/%Y %H:%M', '%m/%d/%Y %I:%M:%S %p')


def _as_date(cell):
    s = str(cell or '').strip().strip('"')
    if not s or not any(ch.isdigit() for ch in s):
        return None
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', s)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    return None


def _as_level(cell):
    s = str(cell or '').strip().strip('"').replace(',', '.')
    try:
        v = float(s)
    except ValueError:
        return None
    if LEVEL_MIN_FT <= v <= LEVEL_MAX_FT:
        return v
    if LEVEL_MIN_FT * 0.3048 <= v <= LEVEL_MAX_FT * 0.3048:        # metres, just in case
        return round(v / 0.3048, 2)
    return None


def parse_level_csv(txt):
    """[(date, feet), ...] sorted by date. Format-agnostic: in each row, the
    first cell that is a date and the first cell that is a plausible lake
    level win. Rows without both are skipped (headers, notes)."""
    if not txt:
        return []
    sample = txt[:4000]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=',;\t|')
    except Exception:
        dialect = csv.excel
    out = {}
    for row in csv.reader(io.StringIO(txt), dialect):
        d = lv = None
        for cell in row:
            if d is None:
                d = _as_date(cell)
                if d is not None:
                    continue
            if lv is None:
                lv = _as_level(cell)
        if d and lv is not None:
            out[d] = lv
    return sorted(out.items())


def _fetch_csv(url):
    try:
        r = requests.get(url, headers={'User-Agent': UA}, timeout=25)
        if r.status_code != 200 or not r.content:
            return None, 'HTTP %s' % r.status_code
        return _decode(r.content), None
    except Exception as e:
        return None, str(e)[:120]


def read_gatun():
    txt, err = _fetch_csv(GATUN_HISTORY_URL)
    rows = parse_level_csv(txt) if txt else []
    if len(rows) < 10:
        return {'state': 'unread', 'reading': ('Gatun Lake level could not be read from the Panama Canal '
                                               'Authority this scan -- unread, not calm.'),
                'error': err or 'no rows parsed', 'source_page': GATUN_PAGE}
    latest_d, latest = rows[-1]
    by_date = dict(rows)

    def back(days):
        for k in range(days, days + 5):
            v = by_date.get(latest_d - timedelta(days=k))
            if v is not None:
                return v
        return None

    wk, mo = back(7), back(30)
    # Same calendar date in past years: the median of the last 10 years, and
    # 2023 (the drought year) on its own.
    same = []
    for y in range(1, 11):
        try:
            d0 = latest_d.replace(year=latest_d.year - y)
        except ValueError:
            continue
        v = next((by_date.get(d0 + timedelta(days=k)) for k in (0, -1, 1, -2, 2) if by_date.get(d0 + timedelta(days=k)) is not None), None)
        if v is not None:
            same.append((d0.year, v))
    norm = sorted(v for _, v in same)
    median = norm[len(norm) // 2] if norm else None
    y2023 = next((v for y, v in same if y == 2023), None)
    lag = (date.today() - latest_d).days

    if latest < REF_DROUGHT_FT:
        state, words = 'drought_low', 'below the 2023-24 drought line'
    elif median is not None and latest < median - 1.5:
        state, words = 'low_for_season', 'well below normal for the date'
    elif wk is not None and latest - wk <= -0.5:
        state, words = 'falling', 'falling'
    elif median is not None and latest > median + 1.0:
        state, words = 'high_for_season', 'above normal for the date'
    else:
        state, words = 'normal', 'normal for the date'

    reading = 'Gatun Lake stood at %.1f ft on %s (%s)' % (latest, latest_d.strftime('%b %d, %Y'), words)
    bits = []
    if wk is not None:
        bits.append('%+.1f ft in a week' % (latest - wk))
    if mo is not None:
        bits.append('%+.1f ft in a month' % (latest - mo))
    if median is not None:
        bits.append('the 10-year median for the date is %.1f ft' % median)
    if y2023 is not None:
        bits.append('on this date in 2023, the drought year, it was %.1f ft' % y2023)
    if bits:
        reading += ': ' + '; '.join(bits) + '.'
    else:
        reading += '.'
    reading += (' The lake is full near %.1f ft; in 2023-24 it fell below %.0f ft and the canal cut daily transits.'
                % (REF_FULL_FT, REF_DROUGHT_FT))
    if lag > 4:
        reading += ' (The ACP file is %d days old.)' % lag

    proj = None
    ptxt, _ = _fetch_csv(GATUN_PROJECTION_URL)
    prows = [r for r in parse_level_csv(ptxt) if r[0] > latest_d] if ptxt else []
    if prows:
        target = latest_d + timedelta(days=30)
        p30 = min(prows, key=lambda r: abs((r[0] - target).days))
        low = min(prows[:120], key=lambda r: r[1])
        proj = {'date_30d': p30[0].isoformat(), 'level_30d_ft': p30[1],
                'lowest_date': low[0].isoformat(), 'lowest_ft': low[1], 'points': len(prows)}
        reading += (' The ACP\'s own projection puts it near %.1f ft by %s (lowest in its window: %.1f ft on %s). '
                    'A projection is the ACP\'s planning case, not a forecast by Asifah.'
                    % (p30[1], p30[0].strftime('%b %d'), low[1], low[0].strftime('%b %d')))

    return {'state': state, 'state_words': words, 'reading': reading,
            'level_ft': latest, 'date': latest_d.isoformat(), 'lag_days': lag,
            'change_7d_ft': round(latest - wk, 2) if wk is not None else None,
            'change_30d_ft': round(latest - mo, 2) if mo is not None else None,
            'median_10y_ft': median, 'same_date_2023_ft': y2023,
            'ref_full_ft': REF_FULL_FT, 'ref_drought_ft': REF_DROUGHT_FT,
            'last_30': [{'date': d.isoformat(), 'ft': v} for d, v in rows[-30:]],
            'projection': proj, 'source_page': GATUN_PAGE,
            'source': 'Panama Canal Authority (ACP) -- Gatun Lake level history and projection'}


# ── 2. DRAFT & TRANSIT NOTICES (news) ───────────────────────────────────
def _fetch_news():
    out = []
    if feedparser is None:
        return out
    for q, hl, gl, ceid in NEWS_QUERIES:
        url = ('https://news.google.com/rss/search?q=%s+when:14d&hl=%s&gl=%s&ceid=%s'
               % (quote_plus(q), hl, gl, ceid))
        try:
            r = requests.get(url, headers={'User-Agent': UA}, timeout=12)
            for e in feedparser.parse(r.content).entries[:20]:
                src = (e.get('source') or {}).get('title') if isinstance(e.get('source'), dict) else None
                title = e.get('title') or ''
                if src and title.endswith(' - ' + src):
                    title = title[:-(len(src) + 3)]
                out.append({'title': title[:300], 'url': e.get('link', ''), 'source': src or 'Google News',
                            'published': e.get('published', ''), 'language': hl[:2]})
        except Exception:
            continue
        time.sleep(0.3)
    seen, ded = set(), []
    for a in out:
        k = a['title'].lower()[:90]
        if k not in seen:
            seen.add(k)
            ded.append(a)
    fresh, _ = drop_stale(ded, 14)
    return fresh


def read_notices():
    arts = _fetch_news()
    drafts, transits, items = [], [], []
    restrict_outlets, ease_outlets = set(), set()
    for a in arts:
        t = a['title']
        low = t.lower()
        if not any(w in low for w in ('canal', 'gatun', 'gatún', 'neopanamax', 'panamax')):
            continue
        outlet = outlet_of(a)
        hit = False
        for m in _DRAFT_RX.finditer(t):
            v = float((m.group(1) or m.group(2)).replace(',', '.'))
            if 35 <= v <= 52:                               # Neopanamax/Panamax draft range in feet
                drafts.append((v, outlet, a))
                hit = True
        for m in _TRANSITS_RX.finditer(t):
            v = int(m.group(1))
            if 15 <= v <= 45:
                transits.append((v, outlet, a))
                hit = True
        if any(w in low for w in _RESTRICT_WORDS):
            restrict_outlets.add(outlet)
            hit = True
        if any(w in low for w in _EASE_WORDS):
            ease_outlets.add(outlet)
            hit = True
        if hit:
            items.append({'title': t, 'url': a['url'], 'source': a['source'], 'published': a['published'],
                          'language': a['language']})

    def best(vals):
        if not vals:
            return None
        outs = {}
        for v, o, a in vals:
            outs.setdefault(v, set()).add(o)
        v = max(outs, key=lambda k: (len(outs[k]), k))
        return {'value': v, 'outlets': sorted(outs[v])[:5], 'corroborated': len(outs[v]) >= 2}

    d, tr = best(drafts), best(transits)
    if d or tr or restrict_outlets:
        lane = 'corroborated' if ((d and d['corroborated']) or (tr and tr['corroborated'])
                                  or len(restrict_outlets) >= 2) else 'single_source'
        parts = []
        if d:
            parts.append('a maximum draft of %s ft' % (('%.2f' % d['value']).rstrip('0').rstrip('.')))
        if tr:
            parts.append('about %d transits a day' % tr['value'])
        what = ' and '.join(parts) if parts else 'new restrictions'
        if len(restrict_outlets) >= len(ease_outlets):
            direction = 'tightening'
        else:
            direction = 'easing'
        reading = ('Reporting in the last two weeks cites %s (%s; %s). %s'
                   % (what, 'confirmed by 2+ outlets' if lane == 'corroborated' else 'one outlet so far',
                      'the direction reads as %s' % direction,
                      'Draft limits come first in a dry spell; transit cuts follow.'))
        state = 'restricting' if direction == 'tightening' else 'easing'
    elif arts:
        lane, state, direction = 'none', 'no_notice', None
        reading = 'No new draft or transit limits in the last two weeks of reporting.'
    else:
        lane, state, direction = 'unread', 'unread', None
        reading = 'Canal notices could not be read this scan -- unread, not calm.'
    return {'state': state, 'reading': reading, 'lane': lane, 'direction': direction,
            'draft_ft': d, 'daily_transits': tr, 'items': items[:8], 'articles_checked': len(arts)}


# ── 3. SHIPS (PortWatch, via shared Redis) ──────────────────────────────
def read_ships():
    tr = _redis_get(TRANSITS_KEY) or {}
    cps = tr.get('chokepoints') or {}
    pc, mg = cps.get('panama_canal'), cps.get('magellan')
    if not pc:
        return {'state': 'unread', 'reading': ('Ship counts for the canal are not in the store this scan '
                                               '(IMF PortWatch, read by the ME backend) -- unread, not calm.')}
    out = {'state': pc.get('band'), 'reading': pc.get('plain'), 'panama_canal': pc,
           'fetched_at': tr.get('fetched_at'), 'source': tr.get('source')}
    if mg:
        out['magellan'] = mg
        out['magellan_reading'] = mg.get('plain')
    return out


# ── TOGETHER ─────────────────────────────────────────────────────────────
_ORDER = {'normal': 0, 'high_for_season': 0, 'no_notice': 0, 'easing': 0,
          'falling': 1, 'low_for_season': 2, 'restricting': 2, 'reduced': 2,
          'drought_low': 3, 'heavily_reduced': 3, 'near_halted': 4}


def overall(water, notices, ships):
    w = _ORDER.get(water.get('state'), 0)
    n = _ORDER.get(notices.get('state'), 0) if notices.get('lane') == 'corroborated' else min(1, _ORDER.get(notices.get('state'), 0))
    s = _ORDER.get(ships.get('state'), 0)
    unread = [k for k, v in (('the lake level', water), ('canal notices', notices), ('ship counts', ships))
              if v.get('state') == 'unread']
    if s >= 3:
        state, head = 'disrupted', 'Ships are not getting through at normal rates.'
    elif s == 2 or (n >= 2 and notices.get('daily_transits')):
        state, head = 'restricted', 'The canal is restricting traffic: fewer ships a day get through.'
    elif n >= 2:
        state, head = 'restricted', ('The canal is limiting draft: ships carry less cargo per transit, '
                                     'while daily traffic still reads %s.' % ('normal' if s == 0 else 'unread' if ships.get('state') == 'unread' else 'lower'))
    elif w >= 2:
        state, head = 'early_warning', 'Water is the early warning: the lake is low for the season while ships still move.'
    elif w == 1:
        state, head = 'watch', 'The lake is falling; ships are moving normally for now.'
    else:
        state, head = 'normal', 'Water, limits and ship traffic all read normal.'
    if unread:
        head += ' (Unread this scan: %s.)' % ', '.join(unread)
    so_what = {
        'normal': ('A normal canal keeps US Gulf grain and LNG on the short route to Asia. The thing to watch is the lake: '
                   'it moves weeks before the ships do.'),
        'watch': ('A falling lake is the first step of the 2023 pattern. If it keeps falling, draft limits come next -- '
                  'ships carry less cargo per transit before any ship is turned away.'),
        'early_warning': ('The lake is low for the season. That is how 2023 began: draft cuts, then fewer daily slots, then '
                          'record auction prices and ships rerouting via Magellan. Freight costs move before trade numbers do.'),
        'restricted': ('The canal is rationing water. Expect higher shipping costs for US grain and LNG to Asia, more traffic '
                       'via the Strait of Magellan, and pressure on Panama\'s government -- the same water supplies drinking water '
                       'to half the country.'),
        'disrupted': ('Traffic is well below normal. That is a global shipping event: rerouting via Magellan or Suez, higher '
                      'freight and LNG prices in Asia, and a political crisis inside Panama over water.'),
    }[state]
    return state, head, so_what


def scan():
    t0 = time.time()
    water = read_gatun()
    notices = read_notices()
    ships = read_ships()
    state, head, so_what = overall(water, notices, ships)
    payload = {
        'success': True, 'version': __version__, 'scanned_at': datetime.now(timezone.utc).isoformat(),
        'state': state, 'headline': head, 'so_what': so_what,
        'water': water, 'notices': notices, 'ships': ships,
        'order_note': 'Water leads, draft limits follow, ship counts come last.',
        'scan_seconds': round(time.time() - t0, 1),
    }
    _redis_set(CACHE_KEY, payload)
    _mem.update(data=payload, at=time.time())
    print('[Panama Canal Watch] v%s: %s | water=%s notices=%s ships=%s (%.1fs)'
          % (__version__, state, water.get('state'), notices.get('state'), ships.get('state'), payload['scan_seconds']))
    return payload


def get_payload(force=False, allow_scan=True):
    if not force:
        if _mem['data'] and time.time() - _mem['at'] < 1800:
            return _mem['data']
        cached = _redis_get(CACHE_KEY)
        if cached:
            cached['cached'] = True
            _mem.update(data=cached, at=time.time())
            return cached
        if not allow_scan:
            return {'success': False, 'state': 'unread', 'headline': 'Canal watch has not run yet -- unread, not calm.'}
    if not _lock.acquire(blocking=False):
        return _redis_get(CACHE_KEY) or {'success': False, 'state': 'unread', 'scan_in_progress': True}
    try:
        return scan()
    finally:
        _lock.release()


def _bg_loop():
    time.sleep(200)
    while True:
        try:
            get_payload(force=True)
        except Exception as e:
            print('[Panama Canal Watch] background error: %s' % str(e)[:160])
        time.sleep(SCAN_INTERVAL_SECONDS)


def register_panama_canal_endpoints(app, force_gate=None, start_background=True):
    from flask import jsonify, request

    @app.route('/api/wha/panama/canal', methods=['GET'])
    def api_panama_canal():
        try:
            force = request.args.get('force', 'false').lower() == 'true'
            if force:
                force = force_gate(request.path) if force_gate else True
            return jsonify(get_payload(force=force))
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)[:200]}), 500

    if start_background:
        threading.Thread(target=_bg_loop, daemon=True, name='PanamaCanalWatchBG').start()
    print('[Panama Canal Watch] v%s routes: /api/wha/panama/canal' % __version__)
