"""
wha_migration_watch.py -- Asifah Analytics -- WHA backend -- SHARED MODULE
v1.0.0 -- 21 December 2026

MIGRATION TO AND FROM THE UNITED STATES, READ FROM OPEN DATA
Rachel, Dec 21 2026: "for Honduras, we need to consider migration -- to (or
from) the United States and its effects on the political landscape -- this
will also be an add for other central and south american countries, plus the
US spoke and wheel." So this is ONE module that any WHA tracker can plug in.

WHAT IT READS (free, no keys)
  * US southwest border encounters by citizenship, monthly since Oct 2018:
    US Customs and Border Protection data (public domain), as kept by the
    open "us-border-encounters" dataset on GitHub (datasets/us-border-
    encounters, refreshed monthly by a GitHub Action from CBP's own CSVs).
    One small CSV, fetched at most once a day, with an ETag so an unchanged
    file costs almost nothing. CBP breaks out El Salvador, Guatemala,
    Honduras and Mexico; every other country is "Other" (Bolivia included).
  * Dated reference facts per country (remittances, returnees, TPS) from
    official figures as reported, with the date and source named. These are
    re-verified on the page's 45-day cycle; they never set a level.

WHAT IT SAYS
  For each country CBP names: the latest month, the same month a year
  earlier, the last 3 months against the same 3 a year earlier, and a 24-month
  series. State: rising / steady / falling / unread. "Rising" needs BOTH a
  50%+ increase on the 3-month comparison AND at least 1,000 encounters a
  month, so a jump from 200 to 400 is not called a surge.

WHY IT MATTERS (the So What)
  For Honduras, Guatemala and El Salvador, migration is politics at both ends:
  remittances are a quarter or more of Honduras's economy; deportations and
  the end of TPS send people home to a weak labour market; and a rise at the
  US border is read in Washington before it is read anywhere else. For the US
  wheel, the same numbers show where pressure on the border is coming from.

HOW A TRACKER USES IT
  from wha_migration_watch import migration_actor, migration_read, migration_signal
  ACTORS['migration'] = migration_actor('honduras', 'Honduras', ...)
  CONFIG['extra_reads'] = {'migration': migration_read('honduras')}
  CONFIG['extra_signals'] = [migration_signal('honduras', 'migration')]

OUTPUT
  Redis  migration:watch:v1            all countries (TTL 8 days; refreshed daily)
  GET    /api/wha/migration            all countries
  GET    /api/wha/migration/<country>  one country

Nothing here calls Claude. Absence-honest: an unread source is "unread", never
"steady". Asifah does not make its own predictions: this reads what open data
and open sources report, to help inform geopolitical analysts.

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

import os
import io
import csv
import json
import time
import threading
from datetime import datetime, timezone

import requests

__version__ = '1.2.2'   # Jan 1 2027 (b): the migration line counts whole words, not stems | 1.2.1 Jan 1 2027: dated facts for Nicaragua | 1.2.0 Dec 22 2026: US job-market read next to the migration numbers (new jobless claims, 4-week average, and JOLTS layoffs, both via FRED, two calls a week, no new key) | 1.1.0 Dec 21 2026 (b): economy read for the US hub So What: US food prices (BLS CPI via FRED, key already on Render) and remittances as % of GDP (World Bank), refreshed weekly; dated farm-labour facts (USDA ERS)

UPSTASH_REDIS_URL = os.environ.get('UPSTASH_REDIS_URL') or os.environ.get('UPSTASH_REDIS_REST_URL')
UPSTASH_REDIS_TOKEN = os.environ.get('UPSTASH_REDIS_TOKEN') or os.environ.get('UPSTASH_REDIS_REST_TOKEN')

CACHE_KEY = 'migration:watch:v1'
TTL_SECONDS = 8 * 24 * 3600          # monthly data; a week of outage still shows the last good read
REFRESH_SECONDS = 24 * 3600          # at most one fetch a day, across all workers (checked against Redis)
LOOP_SECONDS = 6 * 3600              # each worker wakes every 6h and fetches only if the stored read is >20h old
MIN_AGE_TO_REFETCH = 20 * 3600

ENCOUNTERS_URL = os.environ.get(
    'MIGRATION_ENCOUNTERS_URL',
    'https://raw.githubusercontent.com/datasets/us-border-encounters/main/data/encounters.csv')
ENCOUNTERS_SOURCE_PAGE = 'https://github.com/datasets/us-border-encounters'
CBP_PAGE = 'https://www.cbp.gov/document/stats/southwest-land-border-encounters'
UA = 'AsifahAnalytics/1.0 (+https://www.asifahanalytics.com)'

# CBP's own citizenship labels in the file -> our country slugs.
CBP_NAMES = {'Honduras': 'honduras', 'Guatemala': 'guatemala', 'El Salvador': 'el_salvador', 'Mexico': 'mexico',
             'Other': 'other'}

RISING_RATIO = 1.5
FALLING_RATIO = 0.67
MIN_MONTHLY_FOR_RISING = 1000

# Dated reference facts. Each line names its source and date; the page shows them as context, never as a level.
# ── economy read (v1.1.0): what the migration numbers sit next to ────────
# Rachel, Dec 21 2026: compare the numbers against the economy in the US and
# in the home countries, e.g. agricultural labour vs food prices. Free data
# only, refreshed once a week (CPI is monthly, remittances yearly).
ECON_KEY = 'migration:econ:v1'
ECON_REFRESH_SECONDS = 7 * 24 * 3600
ECON_TTL_SECONDS = 30 * 24 * 3600
WB_REMIT_URL = 'https://api.worldbank.org/v2/country/%s/indicator/BX.TRF.PWKR.DT.GD.ZS'
REMIT_ISO = {'mexico': 'MEX', 'guatemala': 'GTM', 'honduras': 'HND', 'el_salvador': 'SLV'}
FOOD_SERIES = [('CPIAUCSL', 'All prices'), ('CUSR0000SAF11', 'Food at home'),
               ('CUSR0000SAF113', 'Fruits and vegetables')]
# v1.2.0, Rachel Dec 22 2026: free government layoff figures in place of a
# paid layoff database. Two FRED series, read with the weekly economy read.
#   IC4WSA  new jobless claims, 4-week moving average (weekly, US Dept of Labor)
#   JTSLDL  layoffs and discharges, total nonfarm, thousands (monthly, BLS JOLTS)
# Each is compared with the same point a year earlier.
LABOUR_SERIES = [
    {'series': 'IC4WSA', 'label': 'New jobless claims, 4-week average', 'unit': 'a week', 'scale': 1,
     'year_back': 52, 'period': 'week'},
    {'series': 'JTSLDL', 'label': 'Layoffs and discharges', 'unit': 'in the month', 'scale': 1000,
     'year_back': 12, 'period': 'month'},
]
LABOUR_RISING_PCT = 10.0     # 10%+ above a year earlier is called rising; 10%+ below is falling
FARM_LABOUR_FACTS = {
    'as_of': '2026-12-21',
    'lines': [
        ('In 2020-22 only 32% of crop farmworkers in manual jobs were US-born, and 42% held no work authorization.',
         'USDA Economic Research Service, from the National Agricultural Workers Survey (NAWS)'),
        ('H-2A guest-worker positions approved rose from about 48,000 in FY2005 to about 385,000 in FY2024.',
         'USDA Economic Research Service'),
    ],
}
_econ_lock = threading.Lock()
_econ_mem = {'data': None, 'at': 0.0}


def _fetch_food():
    try:
        from economic_indicators_us import _fred_compute_yoy
    except Exception:
        return None
    out = []
    for sid, label in FOOD_SERIES:
        try:
            o = _fred_compute_yoy(sid)
        except Exception:
            o = None
        out.append({'series': sid, 'label': label,
                    'yoy_pct': round(float(o['value']), 1) if o else None,
                    'month': (o or {}).get('date', '')[:7] or None})
    return out if any(r['yoy_pct'] is not None for r in out) else None


def _fetch_labour():
    """US job market: latest reading against the same point a year earlier. None if nothing read."""
    try:
        from economic_indicators_us import _fred_fetch
    except Exception:
        return None
    out = []
    for cfg in LABOUR_SERIES:
        try:
            obs = _fred_fetch(cfg['series'], observations=cfg['year_back'] + 1)
        except Exception:
            obs = None
        row = {'series': cfg['series'], 'label': cfg['label'], 'unit': cfg['unit'], 'period': cfg['period'],
               'latest': None, 'date': None, 'year_earlier': None, 'yoy_pct': None, 'state': 'unread'}
        if obs:
            latest = obs[0]
            row['latest'] = int(round(latest['value'] * cfg['scale']))
            row['date'] = latest['date']
            # FRED returns newest first; a year back is year_back steps down the list, if the list reaches it
            if len(obs) > cfg['year_back']:
                prev = obs[cfg['year_back']]
                row['year_earlier'] = int(round(prev['value'] * cfg['scale']))
                row['year_earlier_date'] = prev['date']
                if prev['value']:
                    pct = (latest['value'] - prev['value']) / prev['value'] * 100.0
                    row['yoy_pct'] = round(pct, 1)
                    row['state'] = ('rising' if pct >= LABOUR_RISING_PCT else
                                    'falling' if pct <= -LABOUR_RISING_PCT else 'steady')
            else:
                row['state'] = 'no year-earlier point'
        out.append(row)
    return out if any(r['latest'] is not None for r in out) else None


def _fetch_remittances():
    codes = ';'.join(REMIT_ISO.values())
    r = requests.get(WB_REMIT_URL % codes, params={'format': 'json', 'mrnev': 1}, timeout=20,
                     headers={'User-Agent': UA})
    r.raise_for_status()
    doc = r.json()
    rows = doc[1] if isinstance(doc, list) and len(doc) > 1 and isinstance(doc[1], list) else []
    by_iso = {}
    for row in rows:
        if row.get('value') is None:
            continue
        by_iso[row.get('countryiso3code')] = {'pct_gdp': round(float(row['value']), 1), 'year': row.get('date')}
    return {slug: by_iso.get(iso) for slug, iso in REMIT_ISO.items()} if by_iso else None


def get_economy(force=False):
    """Food prices and layoffs in the US, and remittance dependence at home. Weekly, shared by all workers via Redis."""
    if not force and _econ_mem['data'] and time.time() - _econ_mem['at'] < 3600:
        return _econ_mem['data']
    cached = _redis_get(ECON_KEY)
    # A read stored before v1.2.0 has no 'labour' key: refresh it once rather than wait out the week.
    if cached and not force and 'labour' in cached and \
            _age_seconds({'checked_at': cached.get('fetched_at')}) < ECON_REFRESH_SECONDS:
        _econ_mem.update(data=cached, at=time.time())
        return cached
    if not _econ_lock.acquire(blocking=False):
        return cached or {'success': False, 'note': 'Economy read in progress.'}
    try:
        food, remit, labour, errs = None, None, None, []
        try:
            food = _fetch_food()
        except Exception as e:
            errs.append('food: %s' % str(e)[:80])
        try:
            remit = _fetch_remittances()
        except Exception as e:
            errs.append('remittances: %s' % str(e)[:80])
        try:
            labour = _fetch_labour()
        except Exception as e:
            errs.append('labour: %s' % str(e)[:80])
        if cached:  # keep the last good part if one source fails
            food = food or cached.get('food')
            remit = remit or cached.get('remittances')
            labour = labour or cached.get('labour')
        payload = {
            'success': bool(food or remit or labour), 'fetched_at': datetime.now(timezone.utc).isoformat(),
            'food': food, 'remittances': remit, 'labour': labour, 'farm_labour': FARM_LABOUR_FACTS, 'errors': errs,
            'sources': {'food': 'US Bureau of Labor Statistics CPI, via FRED (St. Louis Fed)',
                        'labour': 'US Department of Labor weekly claims and BLS JOLTS layoffs, via FRED (St. Louis Fed)',
                        'remittances': 'World Bank, personal remittances received (% of GDP)'},
        }
        _redis_set(ECON_KEY, payload, ttl=ECON_TTL_SECONDS)
        _econ_mem.update(data=payload, at=time.time())
        print('[Migration Watch] economy read: food=%s remittances=%s labour=%s%s' % (
            bool(food), bool(remit), bool(labour), (' | ' + '; '.join(errs)) if errs else ''))
        return payload
    finally:
        _econ_lock.release()


# Re-verify on the 45-day cycle (next ~Feb 4 2027).
FACTS = {
    'honduras': {
        'as_of': '2026-12-21',
        'lines': [
            ('Remittances were US$12.3 billion in 2025 and US$8.9 billion in January-August 2026 (+12.3% on a year '
             'earlier); about 98% come from the United States.', 'Banco Central de Honduras, as reported by El Heraldo, Sep 2026'),
            ('43,519 Hondurans were returned in January-October 2026, up 33.7% on a year earlier; in October 4,116 of '
             '4,844 came from the United States.', 'IOM figures, as reported by EFE / Revista E&N, Nov 2026'),
            ('US Temporary Protected Status for Honduras ended on Sep 8 2025; a court challenge continues and the '
             'termination is treated as in force while the appeal runs.', 'Fragomen summary of NTPSA v. Noem, Feb 10 2026'),
        ],
    },
    'el_salvador': {
        'as_of': '2026-12-26',
        'lines': [
            ('Remittances were US$9,289.5 million in January-November 2026, up 2.9% on a year earlier. They were about 27% of '
             'GDP in 2025, and about 92% come from the United States.', 'Banco Central de Reserva de El Salvador, Dec 2026'),
            ('US Temporary Protected Status for El Salvador expired on Sep 9 2026. Protections continue while no decision is '
             'published.', 'US government notices and press reports, as read Dec 26 2026'),
        ],
    },
    'haiti': {
        'as_of': '2026-12-26',
        'lines': [
            ('The UN migration agency counted more than 283,000 forced returns to Haiti from all countries in 2026, about 98 of every 100 from the Dominican Republic.', 'IOM, Dec 1 2026'),
            ('US Temporary Protected Status for Haiti ended on Jul 27 2026.', 'US Department of Homeland Security notice, 2026'),
            ('US border data does not break Haitians out: CBP counts them under "Other".', 'CBP encounters data'),
        ],
    },
    'colombia': {
        'as_of': '2026-12-26',
        'lines': [
            ('About 2.84 million Venezuelans live in Colombia, more than in any other country.', 'La Opini\u00f3n (C\u00facuta), Sep 2026'),
            ('From January to November 2026, 36,200 people were driven from home in mass events inside Colombia.', 'OCHA, Dec 23 2026'),
            ('US border data does not break Colombians out: CBP counts them under "Other".', 'CBP encounters data'),
        ],
    },
    'nicaragua': {
        'as_of': '2027-01-01',
        'lines': [
            ('At least 838,363 people left Nicaragua from April 2018 to December 2024, about 13% of the population. This is an estimate by a rights group.', 'Colectivo Nicaragua Nunca M\u00e1s, as reported by Infobae, Jun 21 2026'),
            ('Costa Rica received 23,044 new asylum requests from Nicaraguans in 2025 and recognized 902 as refugees.', 'La Prensa (Nicaragua), Oct 22 2026'),
            ('Families abroad sent home about US$6.8 billion in 2026, or 34% of the economy. This is an estimate: the central bank stopped publishing the number in April 2025.', 'La Prensa (Nicaragua), Oct 9 2026'),
            ('US deportation flights carried 10,311 people to Nicaragua from January to November 2026, on 95 flights.', 'Confidencial, as reported by Centroam\u00e9rica360, Dec 19 2026'),
            ('About 1.14 million people of all nationalities entered Honduras from Nicaragua without papers in 2022 to 2025. In 2026 it was 7,266 by mid-September, after Nicaragua asked 128 nationalities for visas again in February.', 'La Prensa (Nicaragua), Sep 23 2026'),
            ('US border data does not break Nicaraguans out: CBP counts them under "Other".', 'CBP encounters data'),
        ],
    },
    'bolivia': {
        'as_of': '2026-12-21',
        'lines': [
            ('Spain, not the United States, is the largest source of remittances to Bolivia (about half of US$459.9 '
             'million in January-May 2026).', 'Banco Central de Bolivia figures, as reported Jul 2026'),
            ('US border data does not break Bolivians out: CBP counts them under "Other".', 'CBP encounters data'),
        ],
    },
}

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


# ── parse ────────────────────────────────────────────────────────────────
def parse_encounters(text):
    """CSV -> {slug: {'YYYY-MM': total}}. Sums every component, authority and demographic."""
    out = {}
    rdr = csv.DictReader(io.StringIO(text))
    for row in rdr:
        slug = CBP_NAMES.get((row.get('citizenship') or '').strip())
        month = (row.get('month') or '').strip()
        if not slug or len(month) != 7:
            continue
        try:
            n = int(float(row.get('encounters') or 0))
        except ValueError:
            continue
        out.setdefault(slug, {})
        out[slug][month] = out[slug].get(month, 0) + n
    return out


def _shift(month, years=0, months=0):
    y, m = int(month[:4]), int(month[5:7])
    idx = y * 12 + (m - 1) + years * 12 + months
    return '%04d-%02d' % (idx // 12, idx % 12 + 1)


def _fmt_month(month):
    try:
        return datetime.strptime(month, '%Y-%m').strftime('%b %Y')
    except ValueError:
        return month


def read_country(slug, series, latest_month):
    """One country's read from its monthly series. latest_month is the newest month in the whole file."""
    s = series or {}
    if not latest_month:
        return {'state': 'unread', 'reading': 'Border data not read this cycle -- unread, not steady.'}
    last3 = [_shift(latest_month, months=-i) for i in range(3)]
    prior3 = [_shift(m, years=-1) for m in last3]
    cur = sum(s.get(m, 0) for m in last3) / 3.0
    prev = sum(s.get(m, 0) for m in prior3) / 3.0
    latest = s.get(latest_month, 0)
    yr = s.get(_shift(latest_month, years=-1), 0)
    ratio = (cur / prev) if prev else None
    if ratio is not None and ratio >= RISING_RATIO and cur >= MIN_MONTHLY_FOR_RISING:
        state = 'rising'
    elif ratio is not None and ratio <= FALLING_RATIO:
        state = 'falling'
    else:
        state = 'steady'
    series24 = [{'month': _shift(latest_month, months=-i), 'encounters': s.get(_shift(latest_month, months=-i), 0)}
                for i in range(23, -1, -1)]
    pct = ('%+.0f%%' % ((ratio - 1) * 100)) if ratio is not None else 'n/a'
    peak_m = max(s, key=lambda k: s[k]) if s else None
    peak = {'month': peak_m, 'encounters': s.get(peak_m, 0)} if peak_m else None
    reading = ('%s: %s encounters at the US southwest border (%s a year earlier). Last 3 months average %s a month, '
               '%s on the same months a year earlier.' % (_fmt_month(latest_month), format(latest, ','), format(yr, ','),
                                                          format(int(round(cur)), ','), pct))
    if peak and peak['encounters'] > 3 * max(latest, 1):
        reading += ' The peak since Oct 2018 was %s in %s.' % (format(peak['encounters'], ','), _fmt_month(peak['month']))
    return {'state': state, 'latest_month': latest_month, 'latest': latest, 'year_earlier': yr,
            'avg_3m': int(round(cur)), 'avg_3m_year_earlier': int(round(prev)),
            'change_3m_pct': round((ratio - 1) * 100, 1) if ratio is not None else None,
            'reading': reading, 'series_24m': series24, 'peak_since_2018': peak}


def _fetch(prev_etag=None):
    headers = {'User-Agent': UA}
    if prev_etag:
        headers['If-None-Match'] = prev_etag
    r = requests.get(ENCOUNTERS_URL, headers=headers, timeout=30)
    if r.status_code == 304:
        return None, prev_etag, 304
    r.raise_for_status()
    return r.text, r.headers.get('ETag'), r.status_code


def scan(prev=None):
    t0 = time.time()
    prev = prev or {}
    try:
        text, etag, status = _fetch(prev.get('etag') if prev.get('success') else None)
    except Exception as e:
        print('[Migration Watch] fetch failed: %s' % str(e)[:160])
        if prev.get('success'):
            prev['last_error'] = str(e)[:200]
            prev['checked_at'] = datetime.now(timezone.utc).isoformat()
            _redis_set(CACHE_KEY, prev)
            return prev
        return {'success': False, 'state': 'unread', 'error': str(e)[:200],
                'checked_at': datetime.now(timezone.utc).isoformat()}
    if status == 304:
        prev['checked_at'] = datetime.now(timezone.utc).isoformat()
        prev['not_modified'] = True
        _redis_set(CACHE_KEY, prev)
        _mem.update(data=prev, at=time.time())
        print('[Migration Watch] border data unchanged (304)')
        return prev
    by = parse_encounters(text)
    months = sorted({m for s in by.values() for m in s})
    latest = months[-1] if months else None
    countries = {slug: read_country(slug, by.get(slug), latest) for slug in ('honduras', 'guatemala', 'el_salvador',
                                                                              'mexico', 'other')}
    total = {}
    for s in by.values():
        for m, n in s.items():
            total[m] = total.get(m, 0) + n
    countries['all'] = read_country('all', total, latest)
    now = datetime.now(timezone.utc).isoformat()
    payload = {
        'success': True, 'version': __version__, 'scanned_at': now, 'checked_at': now, 'etag': etag,
        'latest_month': latest, 'countries': countries, 'facts': FACTS,
        'source': {'name': 'US Customs and Border Protection, southwest land border encounters (via the open '
                           'us-border-encounters dataset)', 'url': ENCOUNTERS_SOURCE_PAGE, 'cbp_page': CBP_PAGE},
        'scope_note': ('Southwest land border only. CBP names El Salvador, Guatemala, Honduras and Mexico; every other '
                       'nationality is counted as "Other".'),
        'scan_seconds': round(time.time() - t0, 1),
    }
    _redis_set(CACHE_KEY, payload)
    _mem.update(data=payload, at=time.time())
    print('[Migration Watch] v%s: latest %s | honduras=%s (%.1fs)'
          % (__version__, latest, countries['honduras'].get('state'), payload['scan_seconds']))
    return payload


def _age_seconds(p):
    try:
        t = datetime.fromisoformat(str(p.get('checked_at') or p.get('scanned_at')))
        return (datetime.now(timezone.utc) - t).total_seconds()
    except Exception:
        return 1e9


def get_payload(force=False):
    if not force and _mem['data'] and time.time() - _mem['at'] < 1800:
        return _mem['data']
    cached = _redis_get(CACHE_KEY)
    if cached and not force and _age_seconds(cached) < REFRESH_SECONDS:
        cached['cached'] = True
        _mem.update(data=cached, at=time.time())
        return cached
    if not _lock.acquire(blocking=False):
        return cached or {'success': False, 'state': 'unread', 'scan_in_progress': True}
    try:
        return scan(prev=cached)
    finally:
        _lock.release()


def country_view(slug, payload=None):
    p = payload if payload is not None else get_payload()
    if not p or not p.get('success'):
        return {'success': False, 'country': slug, 'state': 'unread',
                'reading': 'Border data has not been read yet -- unread, not steady.', 'facts': FACTS.get(slug)}
    c = (p.get('countries') or {}).get(slug)
    out = {'success': True, 'country': slug, 'latest_month': p.get('latest_month'), 'source': p.get('source'),
           'scope_note': p.get('scope_note'), 'facts': FACTS.get(slug), 'checked_at': p.get('checked_at')}
    if c:
        out.update(c)
        out['cbp_named'] = True
    else:
        out.update({'state': 'not_broken_out', 'cbp_named': False,
                    'reading': 'CBP does not break this country out; it is counted under "Other".',
                    'other': (p.get('countries') or {}).get('other')})
    return out


# ── for rhetoric trackers ─────────────────────────────────────────────────
# The words that say people or their money move. The engine matches whole words, so a stem ('deport', 'migra') misses
# 'deportados' and 'migrantes'. Each form is spelled out. Jan 1 2027: every country that uses migration_actor reads this list.
MOVING = ['migracion', 'migraciones', 'migratorio', 'migratoria', 'migratorios', 'migratorias', 'migrante', 'migrantes', 'emigrar', 'emigracion', 'emigrantes', 'inmigracion', 'inmigrante', 'inmigrantes',
          'migration', 'migrant', 'migrants', 'immigration', 'immigrant', 'immigrants', 'deportado', 'deportada', 'deportados', 'deportadas', 'deportacion', 'deportaciones', 'deportar', 'deporta', 'deportan',
          'deport', 'deports', 'deported', 'deporting', 'deportation', 'deportations', 'deportee', 'deportees', 'repatriados', 'repatriacion', 'repatriated', 'retornado', 'retornados', 'returnee', 'returnees',
          'remesa', 'remesas', 'remittance', 'remittances', 'tps', 'estatus de proteccion temporal', 'temporary protected status', 'parole', 'parole humanitario', 'humanitarian parole', 'asilo', 'asylum', 'solicitantes de asilo', 'refugio',
          'refugiado', 'refugiados', 'refugee', 'refugees', 'caravana', 'caravan', 'frontera', 'border']


def migration_actor(slug, name, flag='🧳', demonyms=(), extra_keywords=(), baseline=5):
    """A standard migration actor for any WHA tracker: deportations, returnees, remittances, TPS, the border."""
    kw = ['migracion', 'migración', 'migrantes', 'migrants', 'migration', 'deportados', 'deportaciones', 'deportation',
          'deportations', 'deportees', 'retornados', 'returnees', 'remesas', 'remittances', 'tps',
          'estatus de proteccion temporal', 'temporary protected status', 'ice', 'caravana', 'caravan',
          'frontera sur', 'southern border', 'cbp', 'vuelos de deportacion', 'deportation flights', 'asilo', 'asylum']
    kw += list(demonyms) + list(extra_keywords)
    return {
        'name': 'Migration: the US, Remittances & Returns', 'flag': flag, 'icon': '🧳', 'vector': 'migration',
        'role': ('Migration to and from the United States: border crossings, deportations and returnees, TPS, and the '
                 'remittances that keep households and the economy going'),
        'baseline': baseline,
        'keywords': kw,
        'requires_any': MOVING,
        'tripwires': [
            ('mass_deportation_step', 3, ['deportaciones masivas', 'mass deportations', 'record de deportados',
                                          'récord de deportados', 'record deportations', 'deportation flights surge',
                                          'aumentan las deportaciones', 'deportations rise']),
            ('tps_decision', 2, ['tps para ' + name.lower(), 'tps ' + name.lower(), 'temporary protected status ' + name.lower(),
                                 'fin del tps', 'end of tps', 'tps termination', 'corte tps', 'court tps']),
            ('remittance_shock', 3, ['impuesto a las remesas', 'remittance tax', 'caen las remesas', 'remittances fall',
                                     'remittances drop', 'remesas caen', 'caida de remesas', 'caída de remesas']),
            ('caravan_departs', 2, ['sale caravana', 'caravana de migrantes sale', 'migrant caravan leaves',
                                    'migrant caravan departs', 'nueva caravana']),
            ('third_country_deal', 2, ['tercer pais seguro', 'tercer país seguro', 'safe third country',
                                       'acuerdo de deportados de terceros paises', 'third-country deportees']),
        ],
    }


MIGRATION_TRIPWIRE_PLAIN = {
    'mass_deportation_step': ('a rise in deportations', 'humanitarian'),
    'tps_decision': ('a decision on Temporary Protected Status', 'diplomatic'),
    'remittance_shock': ('a hit to remittances', 'economic'),
    'caravan_departs': ('a migrant caravan setting out', 'humanitarian'),
    'third_country_deal': ('a deal to take other countries\' deportees', 'diplomatic'),
}


def migration_read(slug):
    """extra_reads entry: reads the stored payload only (never fetches inside a tracker scan)."""
    def _read(redis_get):
        p = redis_get(CACHE_KEY) or {}
        return country_view(slug, p) if p.get('success') else {'state': 'unread'}
    return _read


def migration_signal(slug, extras_key='migration', actor='migration'):
    """extra_signals entry: a rising border count is a signal; steady or falling is context, not a signal."""
    def _sig(t, ctx):
        r = (ctx.get('extras') or {}).get(extras_key) or {}
        if r.get('state') != 'rising':
            return []
        return [t.sig('migration_data', 2, 'US border encounters rising', r.get('reading', ''), 'humanitarian',
                      'migration', actor=actor, kind='migration_data',
                      sources=[{'title': 'US CBP southwest border encounters (monthly)', 'url': ENCOUNTERS_SOURCE_PAGE,
                                'source': 'CBP'}])]
    return _sig


# ── endpoints ────────────────────────────────────────────────────────────
def _bg_loop():
    time.sleep(300)
    while True:
        try:
            get_payload()
        except Exception as e:
            print('[Migration Watch] background error: %s' % str(e)[:160])
        try:
            get_economy()
        except Exception as e:
            print('[Migration Watch] economy error: %s' % str(e)[:160])
        time.sleep(LOOP_SECONDS)


def register_migration_endpoints(app, force_gate=None, start_background=True):
    from flask import jsonify, request

    @app.route('/api/wha/migration', methods=['GET'])
    def api_wha_migration():
        try:
            force = request.args.get('force', 'false').lower() == 'true'
            if force:
                force = force_gate(request.path) if force_gate else True
            return jsonify(get_payload(force=force))
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)[:200]}), 500

    @app.route('/api/wha/migration/economy', methods=['GET'])
    def api_wha_migration_economy():
        try:
            return jsonify(get_economy())
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)[:200]}), 500

    @app.route('/api/wha/migration/<country>', methods=['GET'])
    def api_wha_migration_country(country):
        try:
            slug = str(country).lower().replace('-', '_')[:32]
            return jsonify(country_view(slug))
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)[:200]}), 500

    if start_background:
        threading.Thread(target=_bg_loop, daemon=True, name='MigrationWatchBG').start()
    print('[Migration Watch] v%s routes: /api/wha/migration[/<country>]' % __version__)
