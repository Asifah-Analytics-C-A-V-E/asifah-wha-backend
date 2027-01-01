"""
wha_hazard_watch.py -- Asifah Analytics -- WHA backend -- SHARED MODULE
v1.0.0 -- 21 December 2026

NATURAL HAZARDS AND RELIEF REPORTING FOR WHA STABILITY PAGES (SENSOR)

Doctrine: stability pages hold STATS and INFO; rhetoric pages analyze. This
module only reports sourced facts with dates: earthquakes inside a country's
bounding box, GDACS multi-hazard alerts that name the country, and (once an
appname is set) the latest ReliefWeb reports. It assigns no meaning.

Countries are rows in COUNTRIES below. Adding Guatemala, El Salvador or
Nicaragua later is one new row, not a new module. Venezuela keeps its own
older module (venezuela_humanitarian.py), which the Venezuela tracker reads.

SOURCES (all free, no key):
  1. USGS FDSN event query, bounding box, M4.5+, last 30 days
     https://earthquake.usgs.gov/fdsnws/event/1/
  2. GDACS RSS (floods, cyclones, quakes, droughts, wildfires, volcanoes),
     ONE fetch per cycle shared by every country
     https://www.gdacs.org/xml/rss.xml
  3. ReliefWeb API v2 -- ONLY if the RELIEFWEB_APPNAME env var is set.
     ReliefWeb switched off API v1 in 2026 (calls now get HTTP 410) and
     requires a requested appname. Without one this source is skipped and the
     card says so.

Displacement (refugees, asylum seekers, IDPs) is NOT fetched here: the
shared UNHCR scanner on the Middle East backend already reads it
(unhcr_feeds.py, /api/unhcr/<country>), and the pages read it there.

BANDWIDTH: one cycle every 12 hours. Before fetching, the cycle checks the
stored read; if it is younger than 11 hours (for example after a redeploy)
it skips. A Redis lock stops two workers fetching the same cycle.

REDIS
  wha:hazard:v1        (all countries, TTL 30h)
  lock:wha_hazard      (SET NX EX)

ENDPOINTS
  GET /api/wha/hazards              all countries
  GET /api/wha/hazards/<country>    one country

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

import html
import os
import re
import json
import time
import threading
from datetime import datetime, timezone, timedelta

import requests

__version__ = '1.0.6'   # Jan 1 2027: Nicaragua | 1.0.5 Dec 26 2026 (c): Brazil's map box also holds the Andes, so its card counts only earthquakes that USGS places in Brazil, and a saved read from an older version is read again | 1.0.4 Dec 26 2026 (b): Brazil | 1.0.3 Dec 26 2026: a saved read that lacks a country on the list counts as old, so a new country does not stay unread until the save expires | 1.0.2 Dec 21 2026 (c): the cycle lock now uses Upstash's path form (SET key 1 EX n NX); the query-string form never acquired, so no cycle ever ran. New lock key so nothing stale blocks it. | 1.0.1 Dec 21 2026 (b): a worker that finds the lock held retries in 20 minutes instead of 12 hours (a redeploy mid-cycle left the first read waiting half a day)

UPSTASH_REDIS_URL = os.environ.get('UPSTASH_REDIS_URL') or os.environ.get('UPSTASH_REDIS_REST_URL')
UPSTASH_REDIS_TOKEN = os.environ.get('UPSTASH_REDIS_TOKEN') or os.environ.get('UPSTASH_REDIS_REST_TOKEN')
RELIEFWEB_APPNAME = (os.environ.get('RELIEFWEB_APPNAME') or '').strip()

CACHE_KEY = 'wha:hazard:v1'
LOCK_KEY = 'lock:wha_hazard:v2'
CACHE_TTL = 30 * 3600
LOCK_TTL = 15 * 60
CYCLE_HOURS = 12
FRESH_HOURS = 11
BOOT_DELAY_SECONDS = 150

USGS_URL = 'https://earthquake.usgs.gov/fdsnws/event/1/query'
USGS_MIN_MAG = 4.5
USGS_WINDOW_DAYS = 30
GDACS_URL = 'https://www.gdacs.org/xml/rss.xml'
RELIEFWEB_URL = 'https://api.reliefweb.int/v2/reports'
UA = 'Mozilla/5.0 (compatible; AsifahAnalytics-HazardWatch/1.0; +https://www.asifahanalytics.com)'

# One row per country. bbox is generous so offshore epicentres that shake
# the country count. 'context' lines are dated, sourced facts for the card.
COUNTRIES = {
    'bolivia': {
        'name': 'Bolivia', 'iso3': 'bol',
        'bbox': {'minlatitude': -23.2, 'maxlatitude': -9.4,
                 'minlongitude': -69.9, 'maxlongitude': -57.2},
        'aliases': ['bolivia', 'la paz', 'santa cruz de la sierra', 'cochabamba', 'beni'],
        'seasons': [
            'Rainy season, with floods and landslides in the lowlands and Yungas: about November to March.',
            'Fire season in the eastern lowlands (Santa Cruz, Beni): about July to October.',
        ],
        'reliefweb_country_url': 'https://reliefweb.int/country/bol',
    },
    'haiti': {
        'name': 'Haiti', 'iso3': 'hti',
        'bbox': {'minlatitude': 17.3, 'maxlatitude': 20.6,
                 'minlongitude': -75.0, 'maxlongitude': -71.4},
        'aliases': ['haiti', 'port-au-prince', 'cap-haitien', 'les cayes', 'jeremie'],
        'seasons': [
            'Atlantic hurricane season: June 1 to November 30.',
            'Two rainy seasons, with floods in the camps for displaced people: about April to June and August to November.',
        ],
        'reliefweb_country_url': 'https://reliefweb.int/country/hti',
    },
    'el_salvador': {
        'name': 'El Salvador', 'iso3': 'slv',
        'bbox': {'minlatitude': 12.0, 'maxlatitude': 14.6,
                 'minlongitude': -90.4, 'maxlongitude': -87.5},
        'aliases': ['el salvador', 'san salvador', 'santa ana', 'san miguel'],
        'seasons': [
            'Rainy season, with floods and landslides: about May to October.',
            'Dry season, with drought in the Dry Corridor of the east: about November to April.',
        ],
        'reliefweb_country_url': 'https://reliefweb.int/country/slv',
    },
    'colombia': {
        'name': 'Colombia', 'iso3': 'col',
        'bbox': {'minlatitude': -4.3, 'maxlatitude': 13.0,
                 'minlongitude': -79.8, 'maxlongitude': -66.8},
        'aliases': ['colombia', 'bogota', 'bogot\u00e1', 'medellin', 'medell\u00edn', 'cali', 'choco', 'choc\u00f3', 'narino', 'nari\u00f1o'],
        'seasons': [
            'Two rainy seasons in the Andes, with floods and landslides: about March to May and September to December.',
            'Dry season, with forest fires in the east and the Caribbean lowlands: about December to March.',
        ],
        'reliefweb_country_url': 'https://reliefweb.int/country/col',
    },
    'brazil': {
        'name': 'Brazil', 'iso3': 'bra',
        'bbox': {'minlatitude': -33.8, 'maxlatitude': 5.3,
                 'minlongitude': -74.0, 'maxlongitude': -34.7},
        # The box round Brazil takes in parts of Peru, Bolivia, Chile and Argentina. The place name decides.
        'place_names': ['brazil'],
        'aliases': ['brazil', 'brasil', 'rio grande do sul', 'sao paulo', 's\u00e3o paulo', 'rio de janeiro', 'minas gerais'],
        'seasons': [
            'Rainy season in the south-east, with floods and landslides: about October to March.',
            'Dry season in the Amazon and the centre, with drought and fires: about June to October.',
        ],
        'reliefweb_country_url': 'https://reliefweb.int/country/bra',
    },
    'nicaragua': {
        'name': 'Nicaragua', 'iso3': 'nic',
        'bbox': {'minlatitude': 10.6, 'maxlatitude': 15.1,
                 'minlongitude': -88.2, 'maxlongitude': -82.5},
        'aliases': ['nicaragua', 'managua', 'bluefields', 'puerto cabezas', 'bilwi', 'le\u00f3n, nicaragua', 'masaya'],
        'seasons': [
            'Atlantic hurricane season: June 1 to November 30. The north-east coast is hit first.',
            'Dry season, with drought in the Dry Corridor of the north and west: about November to April.',
            'Volcanoes: Masaya, Telica, San Crist\u00f3bal and Momotombo can send ash over towns at any time of the year.',
        ],
        'reliefweb_country_url': 'https://reliefweb.int/country/nic',
    },
    'honduras': {
        'name': 'Honduras', 'iso3': 'hnd',
        'bbox': {'minlatitude': 12.5, 'maxlatitude': 18.2,
                 'minlongitude': -89.6, 'maxlongitude': -82.9},
        'aliases': ['honduras', 'tegucigalpa', 'san pedro sula', 'la ceiba', 'roatan', 'roat\u00e1n'],
        'seasons': [
            'Atlantic hurricane season: June 1 to November 30.',
            'Dry season, with drought in the Dry Corridor of the south and west: about November to April.',
        ],
        'reliefweb_country_url': 'https://reliefweb.int/country/hnd',
    },
}

_mem = {'data': None, 'at': 0.0}
_started = False


# -- Redis ---------------------------------------------------------------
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


def _redis_set(key, value, ttl=CACHE_TTL):
    if not (UPSTASH_REDIS_URL and UPSTASH_REDIS_TOKEN):
        return False
    try:
        r = requests.post(f'{UPSTASH_REDIS_URL}/setex/{key}/{int(ttl)}',
                          headers={'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}'},
                          data=json.dumps(value, default=str), timeout=8)
        return r.status_code == 200
    except Exception:
        return False


def _acquire_lock():
    if not (UPSTASH_REDIS_URL and UPSTASH_REDIS_TOKEN):
        return True
    try:
        r = requests.get(f'{UPSTASH_REDIS_URL}/set/{LOCK_KEY}/1/EX/{int(LOCK_TTL)}/NX',
                         headers={'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}'}, timeout=5)
        body = r.json()
        if body.get('error'):
            print('[Hazard Watch] lock error, running anyway: %s' % str(body.get('error'))[:120])
            return True
        return body.get('result') == 'OK'
    except Exception:
        return True


# -- sources -------------------------------------------------------------
def fetch_usgs(bbox, place_names=None):
    params = dict(bbox)
    params.update({
        'format': 'geojson', 'minmagnitude': USGS_MIN_MAG, 'orderby': 'time', 'limit': 300 if place_names else 40,
        'starttime': (datetime.now(timezone.utc) - timedelta(days=USGS_WINDOW_DAYS)).strftime('%Y-%m-%d'),
    })
    r = requests.get(USGS_URL, params=params, timeout=15, headers={'User-Agent': UA})
    if r.status_code != 200:
        raise RuntimeError('USGS HTTP %s' % r.status_code)
    return in_place(parse_usgs(r.json()), place_names)


def in_place(events, place_names):
    """Keep the events whose USGS place names the country. With no names, the map box decides."""
    if not place_names:
        return events
    return [e for e in events if any(n in (e.get('place') or '').lower() for n in place_names)]


def parse_usgs(doc):
    out = []
    for feat in (doc or {}).get('features') or []:
        p = feat.get('properties') or {}
        geo = (feat.get('geometry') or {}).get('coordinates') or [None, None, None]
        if p.get('mag') is None or p.get('time') is None:
            continue
        out.append({
            'when': datetime.fromtimestamp(p['time'] / 1000.0, tz=timezone.utc).isoformat(),
            'mag': round(float(p['mag']), 1),
            'place': (p.get('place') or '')[:120],
            'depth_km': round(float(geo[2]), 0) if len(geo) > 2 and geo[2] is not None else None,
            'pager': (p.get('alert') or '').lower(),
            'url': p.get('url') or '',
        })
    return out


def fetch_gdacs_text():
    r = requests.get(GDACS_URL, timeout=20, headers={'User-Agent': UA})
    if r.status_code != 200:
        raise RuntimeError('GDACS HTTP %s' % r.status_code)
    return r.text


def _tag(item, name):
    m = re.search(r'<%s[^>]*>(.*?)</%s>' % (name, name), item, re.DOTALL)
    if not m:
        return ''
    v = m.group(1).strip()
    v = re.sub(r'^<!\[CDATA\[(.*)\]\]>$', r'\1', v, flags=re.DOTALL)
    return html.unescape(re.sub(r'<[^>]+>', ' ', v)).strip()   # '&amp;' in a link broke the GDACS report page


def parse_gdacs(text, aliases):
    out = []
    for item in re.findall(r'<item>(.*?)</item>', text or '', re.DOTALL)[:200]:
        title = _tag(item, 'title')
        desc = _tag(item, 'description')
        country = _tag(item, 'gdacs:country')
        blob = ' '.join([title, desc, country]).lower()
        if not any(a in blob for a in aliases):
            continue
        level = _tag(item, 'gdacs:alertlevel').lower()
        out.append({
            'title': title[:200],
            'level': level if level in ('green', 'orange', 'red') else '',
            'type': _tag(item, 'gdacs:eventtype'),
            'when': _tag(item, 'pubDate'),
            'url': _tag(item, 'link'),
        })
    return out[:10]


def fetch_reliefweb(iso3):
    if not RELIEFWEB_APPNAME:
        return None
    body = {
        'limit': 6, 'sort': ['date.created:desc'],
        'filter': {'field': 'primary_country.iso3', 'value': iso3},
        'fields': {'include': ['title', 'date.created', 'url_alias', 'source.shortname']},
    }
    r = requests.post(RELIEFWEB_URL, params={'appname': RELIEFWEB_APPNAME}, json=body,
                      timeout=15, headers={'User-Agent': UA})
    if r.status_code != 200:
        raise RuntimeError('ReliefWeb HTTP %s' % r.status_code)
    out = []
    for it in (r.json() or {}).get('data') or []:
        f = it.get('fields') or {}
        src = f.get('source') or []
        alias = f.get('url_alias') or ''
        out.append({
            'title': (f.get('title') or '')[:200],
            'when': (f.get('date') or {}).get('created', ''),
            'source': (src[0].get('shortname') if src and isinstance(src[0], dict) else 'ReliefWeb'),
            'url': alias if alias.startswith('http') else ('https://reliefweb.int' + alias if alias else ''),
        })
    return out


# -- cycle ---------------------------------------------------------------
def quake_summary(events):
    if not events:
        return {'count': 0, 'peak_mag': None, 'peak_when': None, 'peak_place': None, 'shallow_count': 0}
    peak = max(events, key=lambda e: e['mag'])
    return {'count': len(events), 'peak_mag': peak['mag'], 'peak_when': peak['when'],
            'peak_place': peak['place'], 'shallow_count': sum(1 for e in events
                                                              if e.get('depth_km') is not None and e['depth_km'] < 70)}


def run_cycle():
    started = time.time()
    errors = []
    gdacs_text = None
    try:
        gdacs_text = fetch_gdacs_text()
    except Exception as e:
        errors.append('gdacs: %s' % str(e)[:80])
    countries = {}
    for slug, cfg in COUNTRIES.items():
        row = {'name': cfg['name'], 'seasons': cfg['seasons'],
               'reliefweb_country_url': cfg['reliefweb_country_url']}
        try:
            ev = fetch_usgs(cfg['bbox'], cfg.get('place_names'))
            row['quakes'] = ev[:8]
            row['quake_summary'] = quake_summary(ev)
        except Exception as e:
            row['quakes'] = None
            errors.append('%s usgs: %s' % (slug, str(e)[:80]))
        row['gdacs'] = parse_gdacs(gdacs_text, cfg['aliases']) if gdacs_text is not None else None
        try:
            row['reliefweb'] = fetch_reliefweb(cfg['iso3'])
        except Exception as e:
            row['reliefweb'] = None
            errors.append('%s reliefweb: %s' % (slug, str(e)[:80]))
        row['reliefweb_status'] = ('on' if RELIEFWEB_APPNAME else
                                   'off: needs a ReliefWeb appname (RELIEFWEB_APPNAME)')
        countries[slug] = row
        time.sleep(0.5)
    payload = {
        'version': __version__,
        'fetched_at': datetime.now(timezone.utc).isoformat(),
        'seconds': round(time.time() - started, 2),
        'window': 'Earthquakes M%.1f+ in the last %d days; GDACS alerts in its current feed' % (USGS_MIN_MAG, USGS_WINDOW_DAYS),
        'countries': countries,
        'errors': errors,
        'sources': {'usgs': 'https://earthquake.usgs.gov/', 'gdacs': 'https://www.gdacs.org/',
                    'reliefweb': 'https://reliefweb.int/'},
    }
    _redis_set(CACHE_KEY, payload)
    _mem.update(data=payload, at=time.time())
    print('[Hazard Watch] cycle done in %ss: %s%s' % (
        payload['seconds'],
        ', '.join('%s %s quakes/%s alerts' % (k, (v.get('quake_summary') or {}).get('count', '?'),
                                              len(v.get('gdacs') or [])) for k, v in countries.items()),
        (' | errors: ' + '; '.join(errors)) if errors else ''))
    return payload


def _age_hours(payload):
    try:
        t = datetime.fromisoformat(payload['fetched_at'])
        return (datetime.now(timezone.utc) - t).total_seconds() / 3600.0
    except Exception:
        return 999.0


def get_payload():
    if _mem['data'] and time.time() - _mem['at'] < 600:
        return _mem['data']
    stored = _redis_get(CACHE_KEY)
    if stored:
        _mem.update(data=stored, at=time.time())
        return stored
    return {'version': __version__, 'countries': {}, 'note': 'First read not in yet; it runs a few minutes after a deploy.'}


RETRY_SECONDS = 20 * 60


def has_every_country(payload):
    """False when the saved read is older than a country on the list, so a new country is read at once."""
    return set(COUNTRIES) <= set((payload or {}).get('countries') or {})


def _bg_loop():
    time.sleep(BOOT_DELAY_SECONDS)
    while True:
        have_fresh = False
        try:
            stored = _redis_get(CACHE_KEY)
            if stored and _age_hours(stored) < FRESH_HOURS and has_every_country(stored) and stored.get('version') == __version__:
                _mem.update(data=stored, at=time.time())
                have_fresh = True
            elif _acquire_lock():
                have_fresh = bool(run_cycle())
            else:
                print('[Hazard Watch] another worker holds this cycle; checking again in 20 min')
        except Exception as e:
            print('[Hazard Watch] cycle error: %s' % str(e)[:160])
        time.sleep(CYCLE_HOURS * 3600 if have_fresh else RETRY_SECONDS)


def register_hazard_endpoints(app, start_background=True):
    global _started
    from flask import jsonify

    @app.route('/api/wha/hazards', methods=['GET'])
    def api_wha_hazards():
        return jsonify(get_payload())

    @app.route('/api/wha/hazards/<country>', methods=['GET'])
    def api_wha_hazards_country(country):
        slug = str(country).lower().replace('-', '_')[:32]
        p = get_payload()
        row = (p.get('countries') or {}).get(slug)
        if slug not in COUNTRIES:
            return jsonify({'country': slug, 'available': False, 'note': 'Not a hazard-watch country.'}), 404
        return jsonify({'country': slug, 'available': bool(row), 'version': p.get('version'),
                        'fetched_at': p.get('fetched_at'), 'window': p.get('window'),
                        'sources': p.get('sources'), 'data': row,
                        'note': None if row else p.get('note')})

    if start_background and not _started:
        _started = True
        threading.Thread(target=_bg_loop, daemon=True, name='HazardWatchBG').start()
    print('[Hazard Watch] v%s routes: /api/wha/hazards[/<country>] (ReliefWeb %s)' % (
        __version__, 'on' if RELIEFWEB_APPNAME else 'off'))
