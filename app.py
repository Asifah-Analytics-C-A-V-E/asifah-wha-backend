"""
Asifah Analytics -- Western Hemisphere Backend v1.6.0
Nov 3 2026 (v1.6.0): Argentina, Paraguay and Canada added to the scanned set;
  /api/notams wired to Airspace Watch (the landing page called a route that
  never existed -> 404); military read fixed (ME writes 'military_tracker_cache'
  with actors under 'actor_summaries' -- WHA read 'military_cache'/'actors', so
  every military pressure boost silently read 'normal'); travel advisories
  scraped by a background thread instead of on the page-load path, with a
  per-country /debug route that says WHY a country is missing.
Asifah Analytics -- Western Hemisphere Backend v1.3.0
March 2026 (v1.2.0: May 2026 -- Chile + Peru added)
v1.3.0: Sep 27 2026 -- the last backend routed through the shared GDELT and
Brave gateways, and its RSS wired to feed_health. Until today WHA fired
unpaced GDELT requests from the same IP every other repo was carefully
pacing, and spent Brave quota that appeared in no budget.

Flask backend for the Western Hemisphere (SOUTHCOM) regional dashboard.
Covers: Venezuela, Cuba, Haiti, Panama, Colombia, Mexico, Brazil, United States

ARCHITECTURE:
  - Upstash Redis (REST via requests) -- persistent cache across Render cold starts
  - /tmp file fallback when Redis unavailable
  - Background refresh: checks every 30 min, rescans a country only when its
    stored 7-day read is 12h old (Redis lock per country, so 2 workers never
    double-scan and a deploy never rescans all 15)
  - force=true query param bypasses cache for manual OSINT scans (one per
    country per window per 15 min)
  - Military tracker module integrated (same as ME backend)

ENDPOINTS:
  /health                              -- service health check
  /api/wha/threat/<country>?days=N     -- stored read for that window (never scans)
  /api/wha/threat/<country>?force=true&days=N -- rescan that window (OSINT button)
      7-day reads live in wha:threat:<c>; 1/2/30-day in wha:threat:<c>:<N>d
  /api/wha/stability/<country>         -- stability summary card data
  /api/military-posture                -- military tracker (all theatres)
  /api/military-posture/<target>       -- military posture for specific target

COUNTRIES:
  venezuela, cuba, haiti, panama, colombia, mexico, brazil, us, chile, peru

CONFLICT % BASE SCORES (higher = worse):
  haiti      85  -- gangs hold about half the capital; foreign forces in the fight
  el_salvador 24 -- low homicide on police figures, emergency powers, army fighting in Haiti
  nicaragua  42  -- one-family rule, an open succession, US pressure, no war at home
  venezuela  70  -- post-Maduro transition, armed factions, US involvement
  cuba       45  -- declining regime, blackouts, protest suppression
  peru       42  -- presidential instability, mining-region violence, VRAEM
  colombia   40  -- seven armed groups, about 29,000 members on the army count; drones; state functioning
  mexico     38  -- cartel military ops, state not collapsed
  brazil     20  -- regional power, low kinetic risk
  panama     18  -- functioning state, Canal sovereignty pressure
  chile      15  -- stable democracy, mining strikes, Mapuche conflict
  us         12  -- scaffold only, full scoring Phase 2

COPYRIGHT 2025-2026 Asifah Analytics. All rights reserved.
Not for operational use.
"""

# If a compiled library ever crashes the process, print which line of ours was
# running, on every thread, to the log. Costs nothing until then.
import faulthandler
faulthandler.enable()

# Keep memory level between scans (Africa ran out of its 512 MB on Dec 26 2026).
# Must run before the other imports. See memory_care.py; MEMORY_CARE=0 turns it off.
try:
    import memory_care
    memory_care.start()
except Exception as _mc_e:
    print(f"[Memory] memory_care unavailable: {_mc_e}")

# ========================================
# IMPORTS
# ========================================
import os
import json
import time
import threading
import requests
from datetime import datetime, timezone
from pathlib import Path
# Dec 26 2026: watch Google News searches so a failed search can't lower a level.
# Installed before any tracker loads (search_health.py, scan_health.py v1.1.0).
try:
    import search_health
    search_health.install()
except Exception as _sh_err:
    print('[Search Health] not installed: %s' % _sh_err)
# Dec 30 2026: a large Redis value that has not changed is not downloaded again
# (redis_saver.py). REDIS_SAVER=0 turns it off.
try:
    import redis_saver
    redis_saver.install()
except Exception as _rs_err:
    print('[Redis saver] not installed: %s' % _rs_err)

from flask import Flask, request, jsonify
from flask_cors import CORS

# Cuba Rhetoric Tracker (v1.0.0 April 2026)
try:
    from rhetoric_tracker_cuba import (
        register_cuba_rhetoric_endpoints,
        start_background_refresh as start_cuba_rhetoric_refresh,
    )
    CUBA_RHETORIC_AVAILABLE = True
    print('[WHA Backend] Cuba rhetoric tracker module loaded')
except ImportError as e:
    CUBA_RHETORIC_AVAILABLE = False
    print(f'[WHA Backend] WARNING: Cuba rhetoric tracker unavailable ({e})')

# ── v1.0: WHA Regional BLUF Engine ──
# Synthesizes top_signals[] across all live WHA trackers (Cuba today;
# Venezuela / Haiti / Mexico / Panama etc. slot in via TRACKER_KEYS).
# Required for Global Pressure Index downstream consumption.
try:
    from wha_regional_bluf import register_wha_bluf_routes
    WHA_BLUF_AVAILABLE = True
    print('[WHA Backend] Regional BLUF engine loaded')
except ImportError as e:
    WHA_BLUF_AVAILABLE = False
    print(f'[WHA Backend] WARNING: WHA regional BLUF unavailable ({e})')

# Peru Rhetoric Tracker (v1.0.0 May 2026) — first Peru tracker shipped.
# 8 actors / 4-vector composite (Domestic / Resource / US / China alignment).
# Reads commodity supply-risk fingerprints via WHA-local commodity proxy.
try:
    from rhetoric_tracker_peru import register_peru_rhetoric_endpoints
    PERU_RHETORIC_AVAILABLE = True
    print('[WHA Backend] Peru rhetoric tracker module loaded')
except ImportError as e:
    PERU_RHETORIC_AVAILABLE = False
    print(f'[WHA Backend] WARNING: Peru rhetoric tracker unavailable ({e})')

# Chile Rhetoric Tracker (v1.0.0 May 2026) — second Peru-pattern tracker.
# 7 actors / 4-vector composite (Domestic / Resource / US / China alignment).
# Cautious China posture (no Chancay-equivalent); copper #1 + lithium #2 globally.
# Reads commodity supply-risk fingerprints via WHA-local commodity proxy.
try:
    from rhetoric_tracker_chile import register_chile_rhetoric_endpoints
    CHILE_RHETORIC_AVAILABLE = True
    print('[WHA Backend] Chile rhetoric tracker module loaded')
except ImportError as e:
    CHILE_RHETORIC_AVAILABLE = False
    print(f'[WHA Backend] WARNING: Chile rhetoric tracker unavailable ({e})')

# US Rhetoric Tracker (v1.0.0 May 2026) — 9 actors / 3 layers (Executive / Legislative / Institutional).
# Calibration: volatility/coherence-based, NOT aggression. Reads cross-theater fingerprints
# from ALL other trackers (23 theaters). Writes fingerprint:us:current that every other
# tracker reads back. DHS/ICE actor weighted highest (1.1) — civil unrest leading indicator.
try:
    from rhetoric_tracker_us import (
        register_us_rhetoric_endpoints,
        start_background_refresh as start_us_rhetoric_refresh,
    )
    US_RHETORIC_AVAILABLE = True
    print('[WHA Backend] US rhetoric tracker module loaded')
except ImportError as e:
    US_RHETORIC_AVAILABLE = False
    print(f'[WHA Backend] WARNING: US rhetoric tracker unavailable ({e})')

# Venezuela Rhetoric Tracker (v1.0.0 May 21 2026) — first contract-native build.
# 16 actors / 6 vectors. Post-Maduro-arrest reality (Jan 3 2026): Delcy Rodríguez
# is interim president, US-VZ détente acts as L5 kinetic suppressor (ceasefire-aware
# gate). Reads cross-theater fingerprints from US/CU/IR/RU/CN. Wires commodity
# pressure for oil/gold/wheat coupling signals. 12hr refresh cadence.
try:
    from rhetoric_tracker_venezuela import (
        register_venezuela_rhetoric_endpoints,
        start_background_refresh as start_venezuela_rhetoric_refresh,
    )
    VENEZUELA_RHETORIC_AVAILABLE = True
    print('[WHA Backend] Venezuela rhetoric tracker module loaded')
except ImportError as e:
    VENEZUELA_RHETORIC_AVAILABLE = False
    print(f'[WHA Backend] WARNING: Venezuela rhetoric tracker unavailable ({e})')

# Venezuela humanitarian / disaster SENSOR (Jul 2026) -- USGS bounding-box
# seismic record + GDACS + ReliefWeb. Publishes humanitarian:venezuela:latest;
# the rhetoric tracker reads it for the L5 gate + disaster-strain composite.
try:
    from venezuela_humanitarian import register_venezuela_humanitarian_endpoints
    VENEZUELA_HUMANITARIAN_AVAILABLE = True
    print('[WHA Backend] Venezuela humanitarian sensor module loaded')
except ImportError as e:
    VENEZUELA_HUMANITARIAN_AVAILABLE = False
    print(f'[WHA Backend] WARNING: Venezuela humanitarian sensor unavailable ({e})')

# Jawboning proxy — forwards detection requests to ME backend's /api/jawboning/detect.
# Used by rhetoric_tracker_us.py (and future Cuba/Mexico/Venezuela trackers) to fire
# jawboning signatures from the shared ME-hosted catalog (jawboning_signatures.py +
# jawboning_detector.py). Phase 5b (May 15, 2026): GREENFIELD wire-in for Trump
# signatures — no inline implementation existed in rhetoric_tracker_us.py, so this
# proxy fires write_fingerprints=True from day one (no strangler-fig dual-track).
# Auth retrofit pending — see SECURITY TODO in jawboning_detector.py.
try:
    from jawboning_proxy_wha import register_jawboning_proxy
    JAWBONING_PROXY_AVAILABLE = True
    print('[WHA Backend] ✅ Jawboning proxy module loaded')
except Exception as e:
    import traceback
    JAWBONING_PROXY_AVAILABLE = False
    print(f'[WHA Backend] ⚠️ Jawboning proxy not available — {type(e).__name__}: {e}')
    traceback.print_exc()

# Economic Indicators US (v1.0.0 May 2026) — FRED + Yahoo Finance, 18 indicators.
# Stability-framed economic data (S&P, gas, CPI YoY, unemployment, mortgage 30yr +13).
# Powers the Economic Stability dimension on us-stability.html.
try:
    from economic_indicators_us import register_economic_indicators_endpoints
    ECON_INDICATORS_US_AVAILABLE = True
    print('[WHA Backend] US economic indicators module loaded')
except ImportError as e:
    ECON_INDICATORS_US_AVAILABLE = False
    print(f'[WHA Backend] WARNING: US economic indicators unavailable ({e})')

# US Government Composition (v1.0.0 May 2026) — election-aware composition.
# 3-layer cascading fallback: Live Congress.gov API → Cached Redis → Static fallback.
# Auto-recalibrates structural friction baseline when Congress changes hands.
try:
    from us_government_composition import register_government_composition_endpoints
    US_GOV_COMP_AVAILABLE = True
    print('[WHA Backend] US government composition module loaded')
except ImportError as e:
    US_GOV_COMP_AVAILABLE = False
    print(f'[WHA Backend] WARNING: US government composition unavailable ({e})')

# US Stability Index (v1.0.0 May 2026) — 6-dimension apolitical scoring engine.
# Reads from economic_indicators_us + us_government_composition + military fingerprint.
# Writes stability:us:fingerprint + stability:us:summary for GPI consumption.
try:
    from us_stability import (
        register_us_stability_endpoints,
        start_periodic_scanner as start_us_stability_scanner,
        start_nyse_scheduler,
    )
    US_STABILITY_AVAILABLE = True
    print('[WHA Backend] US stability index module loaded')
except ImportError as e:
    US_STABILITY_AVAILABLE = False
    print(f'[WHA Backend] WARNING: US stability index unavailable ({e})')

# WHA Commodity Proxy (v1.0.0 May 2026) — caches ME-backend commodity data
# in WHA-local Redis so stability pages + rhetoric trackers don't reach
# across to ME on every read. New in this version: passthrough for the
# /api/commodity-fingerprint/* endpoints (cross-tracker contract).
try:
    from commodity_proxy_wha import register_wha_commodity_proxy
    WHA_COMMODITY_PROXY_AVAILABLE = True
    print('[WHA Backend] WHA commodity proxy module loaded')
except ImportError as e:
    WHA_COMMODITY_PROXY_AVAILABLE = False
    print(f'[WHA Backend] WARNING: WHA commodity proxy unavailable ({e})')

# Mexico Financial Pulse (v1.0.0 Jun 2026) -- IPC / USD-MXN / WTI via Yahoo.
# Powers the Financial Pulse card on mexico-stability.html.
try:
    from mexico_stability import register_mexico_stability_endpoints
    MEXICO_STABILITY_AVAILABLE = True
    print('[WHA Backend] Mexico stability module loaded')
except ImportError as e:
    MEXICO_STABILITY_AVAILABLE = False
    print(f'[WHA Backend] WARNING: Mexico stability module unavailable ({e})')

# ========================================
# FLASK APP INIT
# ========================================
app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})

# ========================================
# CONFIGURATION
# ========================================

VERSION = '1.11.0'   # Jan 1 2027: Nicaragua -- landing card, rhetoric tracker with the succession watch and the words of Managua and Washington, hazard and migration rows | 1.10.0 Dec 26 2026 (c): Brazil -- rhetoric tracker, its own English and Portuguese news searches, hazard row, landing card brought up to date | 1.9.0 Dec 26 2026 (b): Colombia -- rhetoric tracker, hazard and migration rows, landing card brought up to date | 1.8.0 Dec 26 2026: El Salvador landing card; Haiti and El Salvador rhetoric trackers; Haiti's searches and text brought up to date | 1.7.7 Dec 24 2026 (c): adult and spam posts dropped before scoring | 1.7.6 Dec 24 2026 (b): public headline lists show news outlets only (saved reads too) | 1.7.5 Dec 24 2026: threat reads carry 'articles', the plain article list the stability pages print (no extra requests, never scored) | 1.7.4 Dec 23 2026: landing cards -- refresh twice a day per country (skip-if-fresh + Redis lock, no rescan per deploy), page views never scan a stale read, force gate per window, 24h/48h/30d scans stored apart from the 7-day read | 1.7.3 Dec 21 2026 (c): shared hazard watch (USGS quakes, GDACS alerts, ReliefWeb v2 when an appname is set) for the Bolivia and Honduras stability pages | 1.7.2 Dec 21 2026 (b): Honduras rhetoric tracker + shared migration watch | 1.7.1 Dec 21 2026: Bolivia rhetoric tracker (shared engine) | 1.7.0 Dec 6 2026 (b): Honduras + Bolivia landing cards (threat scan, travel advisory, military pressure) | 1.6.9 Dec 6 2026: Panama -- rhetoric tracker (shared engine) + canal watch (Gatun Lake, draft limits, PortWatch ship counts) | 1.6.8 Nov 6 2026: card scores kept 36h, page loads never scan, no made-up % for unscanned cards, /api/wha/cache-status | 1.6.7 Nov 4 2026 (late night): polar gateways | 1.6.6 Canada + Paraguay rhetoric trackers | 1.6.5 Nov 4 2026 (eve): Mexico + Argentina rhetoric trackers (shared engine) | 1.6.4 Nov 4 2026 (late): Hizballah LatAm module | 1.6.3 Nov 4 2026: regional sweep drops stale items (>10d) and counts real outlets behind Google News (evidence_gate) | 1.6.2 Nov 3 2026: WHA market quotes (6 pulses) | advisories from the State Dept JSON feed (matches ME) | Argentina/Paraguay/Canada, NOTAM route, military key, advisories | Nov 1 2026: Flight Watch (first flight sensor) | Oct 3 2026 -- one derived User-Agent (was hardcoded 1.0)

# v1.3.1 (Oct 3 2026) -- the UA now derives from VERSION above.
# WHA was already the cleanest backend on the platform: two call sites, both
# honest, both in the standard "compatible;" form. The only fault was that
# they announced version 1.0 while VERSION said 1.3.0 -- three releases of
# drift in a string nobody reads until a publisher asks who we are.
#
# Travel advisories (v1.6.1) now read the State Dept JSON feed exactly as the
# ME backend does. They used to scrape travel.state.gov HTML pages, which is
# where an honest bot identifier gets refused -- the likely reason WHA cards
# never showed a level while ME's always did.
ASIFAH_USER_AGENT = f"Mozilla/5.0 (compatible; AsifahAnalytics-WHA/{VERSION}; +https://asifahanalytics.com)"

# ── v1.4.0 (Nov 1 2026) public ?force gate ─────────────────────────────
# ?force=true on a public endpoint ran a live scan for anyone on the internet.
# Now: one forced rescan per endpoint path per 15 minutes (Upstash SET NX EX).
# Inside the window the request gets the cache. No Redis -> allowed (fail-open).
def _public_force_allowed(key):
    _url = os.environ.get('UPSTASH_REDIS_URL')
    _tok = os.environ.get('UPSTASH_REDIS_TOKEN')
    if not (_url and _tok):
        return True
    try:
        _r = requests.get(f"{_url}/set/force_gate:wha:{key.strip('/').replace('/', ':')}/1/NX/EX/900",
                          headers={'Authorization': f'Bearer {_tok}'}, timeout=4)
        return _r.json().get('result') == 'OK'
    except Exception:
        return True


def upstash_lock(key, ttl_seconds):
    """Dec 23 2026 -- SET key 1 NX EX ttl. True if this process got the lock,
    or if Redis is unreachable (work is never blocked by a missing cache)."""
    _url = os.environ.get('UPSTASH_REDIS_URL')
    _tok = os.environ.get('UPSTASH_REDIS_TOKEN')
    if not (_url and _tok):
        return True
    try:
        _r = requests.post(_url, headers={'Authorization': f'Bearer {_tok}',
                                          'Content-Type': 'application/json'},
                           json=['SET', key, '1', 'NX', 'EX', str(int(ttl_seconds))], timeout=5)
        return _r.json().get('result') == 'OK'
    except Exception:
        return True


UPSTASH_REDIS_URL   = os.environ.get('UPSTASH_REDIS_URL')
UPSTASH_REDIS_TOKEN = os.environ.get('UPSTASH_REDIS_TOKEN')
NEWSAPI_KEY         = os.environ.get('NEWSAPI_KEY')
GDELT_BASE_URL      = 'https://api.gdeltproject.org/api/v2/doc/doc'
BRAVE_API_KEY       = os.environ.get('BRAVE_API_KEY')  # v2.1: free tier 2,000 queries/month
BRAVE_NEWS_URL      = 'https://api.search.brave.com/res/v1/news/search'

CACHE_TTL_HOURS     = 12
CACHE_FILE_DIR      = '/tmp'

# Supported countries
WHA_COUNTRIES = [
    'venezuela', 'cuba', 'haiti', 'panama',
    'colombia', 'mexico', 'brazil', 'us',
    'chile', 'peru',  # v1.2.0 (May 2026) -- copper convergence anchors
    'argentina', 'paraguay', 'canada',  # v1.6.0 (Nov 2026) -- China/BRI, Tri-Border, US-Canada rupture
    'el_salvador',                      # v1.8.0 (Dec 26 2026) -- Bukele, the vote, the army in Haiti
    'nicaragua',                        # v1.11.0 (Jan 1 2027) -- the succession, US pressure, migration
    'honduras', 'bolivia',              # v1.7.0 (Dec 2026) -- Taiwan/China review + gangs; lithium, fuel and dollars
]

# ========================================
# MILITARY TRACKER — proxied from ME backend
# ========================================
ME_BACKEND = 'https://asifah-backend.onrender.com'
MILITARY_AVAILABLE = True
print('[WHA Backend] Military tracker proxied from ME backend')

# ========================================
# PRESSURE INDEX — Military vectors (v1.0.0 April 2026)
# ========================================
# Global/Country Pressure Index integrates military posture as one vector.
# In WHA context, "military posture" rarely means imminent war.
# Two distinct pressure vectors:
#
#   EXTERNAL PRESSURE — US/adversary force projection TOWARD the country
#     (e.g. SOUTHCOM surge on Venezuela, Chinese fleet near Panama)
#     Dampened vs ME/Asia — external pressure is constant background
#
#   INTERNAL MILITARIZATION — state-vs-cartel/gang ops
#     (e.g. Mexico cartel war, Colombia ELN ops, Venezuela colectivos)
#     Signals genuine domestic instability — weighted more heavily
#
# Haiti intentionally omitted — no functional state military to track.

WHA_EXTERNAL_PRESSURE_BOOST = {
    'normal':   0,
    'elevated': 3,
    'high':     6,
    'surge':    10,
}

WHA_INTERNAL_MIL_BOOST = {
    'normal':   0,
    'elevated': 4,
    'high':     8,
    'surge':    12,
}

WHA_PRESSURE_SOURCES = {
    'venezuela': {'external': 'us',     'internal': 'venezuela'},
    'cuba':      {'external': 'us',     'internal': None},      # FAR too stable to track as signal
    'mexico':    {'external': 'us',     'internal': 'mexico'},
    'colombia':  {'external': None,     'internal': 'colombia'},  # partnership not pressure
    'panama':    {'external': 'us',     'internal': None},      # Canal posture
    'brazil':    {'external': None,     'internal': 'brazil'},
    # v1.2.0: Chile + Peru (copper convergence anchors)
    'chile':     {'external': None,     'internal': None},      # stable democracy; no military pressure vector yet
    'peru':      {'external': None,     'internal': 'peru'},    # mining-region militarization, VRAEM ops
    # v1.6.0: the ME military tracker has no actors for these yet -> boosts read 0 (honest, not quiet)
    'argentina': {'external': None,     'internal': None},
    'paraguay':  {'external': None,     'internal': None},
    'canada':    {'external': None,     'internal': None},
    # v1.7.0: ME military tracker 3.19.2 adds both actors (internal pressure: security forces on the streets)
    'honduras':  {'external': None,     'internal': 'honduras'},  # Soto Cano is partnership, not pressure
    'bolivia':   {'external': None,     'internal': 'bolivia'},   # 2024 failed coup; army in fuel/protest crises
    # v1.8.0: El Salvador's army is busy abroad (Haiti), which is not pressure on or inside El Salvador.
    'el_salvador': {'external': None,   'internal': None},
    # v1.11.0: US forces near Nicaragua are pressure, as with Cuba. Its own army is not in the streets.
    'nicaragua': {'external': 'us',     'internal': None},
    # haiti: handled separately via gang-control signals (future work)
}

# NOTE: _wha_read_actor_level() and _wha_pressure_boost() are defined
# LATER in this file, after _redis_get() is defined. They can't live here
# because they depend on _redis_get().

# ========================================
# UPSTASH REDIS HELPERS
# (REST pattern -- mirrors ME/Asia backends)
# ========================================

def _redis_get(key):
    if not UPSTASH_REDIS_URL or not UPSTASH_REDIS_TOKEN:
        return None
    try:
        resp = requests.get(
            f'{UPSTASH_REDIS_URL}/get/{key}',
            headers={'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}'},
            timeout=5
        )
        data = resp.json()
        if data.get('result'):
            return json.loads(data['result'])
    except Exception as e:
        print(f'[WHA Redis] GET error for {key}: {e}')
    return None


def _redis_set(key, value, ttl_seconds=None):
    if not UPSTASH_REDIS_URL or not UPSTASH_REDIS_TOKEN:
        return False
    if ttl_seconds is None:
        ttl_seconds = CACHE_TTL_HOURS * 3600
    try:
        payload = json.dumps(value, default=str)
        resp = requests.post(
            f'{UPSTASH_REDIS_URL}/set/{key}',
            headers={
                'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}',
                'Content-Type': 'application/json'
            },
            data=payload,
            params={'EX': ttl_seconds},
            timeout=5
        )
        return resp.json().get('result') == 'OK'
    except Exception as e:
        print(f'[WHA Redis] SET error for {key}: {e}')
    return False


# ========================================
# PRESSURE INDEX HELPERS (v1.0.0 April 2026)
# (Defined here because they depend on _redis_get above.
#  Consumed by scan_country() to boost conflict_probability.)
# ========================================

def _wha_read_actor_level(actor_id):
    """Read a single actor's alert_level from the ME military tracker's cache.

    v1.6.0 FIX: ME writes 'military_tracker_cache' (military_tracker.py
    MILITARY_REDIS_KEY) with per-actor data under 'actor_summaries'. This
    function read 'military_cache' / 'actors' -- a key nobody writes -- so every
    WHA military boost has read 'normal' since April. The partial match was
    also unsafe: 'us' is a substring of 'russia', so it is now prefix-only."""
    if not actor_id:
        return 'normal'
    try:
        data = _redis_get('military_tracker_cache') or _redis_get('military_cache')
        if not data:
            return 'normal'
        actors = data.get('actor_summaries') or data.get('actors') or {}
        actor = actors.get(actor_id, {})
        if not actor:
            # Prefix match only (e.g. 'us' -> 'us_southcom'), never substring
            for k, v in actors.items():
                if k.startswith(actor_id + '_'):
                    actor = v
                    break
        return actor.get('alert_level', 'normal')
    except Exception as e:
        print(f'[WHA Pressure] Read error for {actor_id}: {str(e)[:80]}')
        return 'normal'


def _wha_pressure_boost(country_id):
    """
    Compute military-pressure boost for a WHA country.
    Returns (total_boost_int, details_dict).
    """
    sources = WHA_PRESSURE_SOURCES.get(country_id)
    if not sources:
        return 0, {
            'external_level': 'n/a',
            'internal_level': 'n/a',
            'external_boost': 0,
            'internal_boost': 0,
            'total_pressure_boost': 0,
        }

    ext_actor = sources.get('external')
    int_actor = sources.get('internal')

    ext_level = _wha_read_actor_level(ext_actor) if ext_actor else 'normal'
    int_level = _wha_read_actor_level(int_actor) if int_actor else 'normal'

    ext_boost = WHA_EXTERNAL_PRESSURE_BOOST.get(ext_level, 0)
    int_boost = WHA_INTERNAL_MIL_BOOST.get(int_level, 0)
    total = ext_boost + int_boost

    if total > 0:
        print(f'[WHA Pressure] {country_id}: external {ext_level}(+{ext_boost}) + '
              f'internal {int_level}(+{int_boost}) = +{total}')

    return total, {
        'external_level': ext_level,
        'external_boost': ext_boost,
        'external_source': ext_actor,
        'internal_level': int_level,
        'internal_boost': int_boost,
        'internal_source': int_actor,
        'total_pressure_boost': total,
    }


# ========================================
# FILE CACHE FALLBACK
# ========================================

def _file_cache_path(key):
    safe_key = key.replace(':', '_')
    return Path(CACHE_FILE_DIR) / f'wha_{safe_key}.json'


def _file_get(key):
    try:
        p = _file_cache_path(key)
        if p.exists():
            with open(p, 'r') as f:
                return json.load(f)
    except Exception as e:
        print(f'[WHA FileCache] GET error for {key}: {e}')
    return None


def _file_set(key, value):
    try:
        p = _file_cache_path(key)
        with open(p, 'w') as f:
            json.dump(value, f, default=str)
    except Exception as e:
        print(f'[WHA FileCache] SET error for {key}: {e}')


def cache_get(key):
    result = _redis_get(key)
    if result:
        print(f'[WHA Cache] Redis hit: {key}')
        return result
    result = _file_get(key)
    if result:
        print(f'[WHA Cache] File hit: {key}')
    return result


def cache_set(key, value):
    value['cached_at'] = datetime.now(timezone.utc).isoformat()
    # v1.6.8: card scores keep 3 cycles (36h). They expired at 12h -- the same
    # length as the refresh cycle -- so every score vanished before its rescan.
    ttl = CACHE_TTL_HOURS * 3600 * 3 if str(key).startswith('wha:threat:') else None
    ok = _redis_set(key, value, ttl_seconds=ttl)
    if ok:
        print(f'[WHA Cache] Redis write: {key}')
    _file_set(key, value)


def is_cache_fresh(cached_data, max_hours=None):
    if not cached_data or 'cached_at' not in cached_data:
        return False
    if max_hours is None:
        max_hours = CACHE_TTL_HOURS
    try:
        cached_at = datetime.fromisoformat(cached_data['cached_at'])
        age = datetime.now(timezone.utc) - cached_at
        return age.total_seconds() < (max_hours * 3600)
    except Exception:
        return False


# ========================================
# COUNTRY CONFIGURATIONS
# ========================================

import pressure_index  # Dec 23 2026: shared Pressure Index rules
from headline_sources import is_social_item, news_only  # Dec 24 2026: public lists show news outlets only

# The lists of a threat read that a page can print.
PUBLIC_LISTS = ('articles', 'top_signals', 'pressure_only_signals')

# Extra words that mark an English article as about a country (capitals,
# demonyms, leaders). The country name and id are always included.
_PI_EXTRA_TERMS = {
    'venezuela': ('venezuelan', 'caracas', 'maduro', 'machado'),
    'cuba': ('cuban', 'havana', 'diaz-canel', 'guantanamo'),
    'haiti': ('haitian', 'port-au-prince', 'viv ansanm'),
    'el_salvador': ('salvadoran', 'san salvador', 'bukele'),
    'nicaragua': ('nicaraguan', 'managua', 'daniel ortega', 'rosario murillo'),
    'panama': ('panamanian', 'panama canal', 'mulino'),
    'colombia': ('colombian', 'bogota', 'de la espriella', 'farc', 'eln', 'clan del golfo', 'catatumbo'),
    'mexico': ('mexican', 'mexico city', 'sheinbaum', 'cartel', 'sinaloa', 'cjng'),
    'brazil': ('brazilian', 'brasilia', 'lula', 'bolsonaro', 'sao paulo', 'rio de janeiro', 'brasil', 'brasileiro', 'brasileira', 'brasileiros',
               'brasileiras', 'itamaraty', 'pcc', 'comando vermelho', 'embraer'),
    'us': ('u.s.', 'united states', 'american', 'washington', 'white house', 'pentagon',
           'trump', 'congress'),
    'chile': ('chilean', 'santiago', 'boric', 'kast'),
    'peru': ('peruvian', 'lima'),
    'argentina': ('argentine', 'argentinian', 'buenos aires', 'milei'),
    'paraguay': ('paraguayan', 'asuncion', 'pena'),
    'honduras': ('honduran', 'tegucigalpa', 'san pedro sula'),
    'bolivia': ('bolivian', 'la paz', 'santa cruz', 'sucre'),
    'canada': ('canadian', 'ottawa', 'carney', 'toronto', 'quebec', 'alberta'),
}
_pi_rx_cache = {}


def _pi_country_rx(country_id, config):
    if country_id not in _pi_rx_cache:
        terms = [config.get('name', ''), str(country_id).replace('_', ' ')]
        terms.extend(_PI_EXTRA_TERMS.get(country_id, ()))
        if country_id == 'us':   # 'us' alone matches the pronoun
            terms = [t for t in terms if t != 'us']
        _pi_rx_cache[country_id] = pressure_index.terms_regex(terms)
    return _pi_rx_cache[country_id]


COUNTRY_CONFIG = {
    'venezuela': {
        'name': 'Venezuela',
        'flag': '🇻🇪',
        'base_conflict_pct': 70,
        'context': 'Post-Maduro transition state. Armed factions competing for power. US DEA/military involvement. Narco-military nexus.',
        'labels': {
            'low':    'Stable Transition',
            'medium': 'Transition Stress',
            'high':   'Conflict Risk',
            'surge':  'Active Crisis'
        },
        'gdelt_queries_en': [
            'venezuela military transition maduro',
            'venezuela armed factions power struggle',
            'venezuela colectivos armed violence',
            'venezuela DEA operation military',
            'venezuela US military sanctions',
            'tren de aragua venezuela violence',
            'venezuela cuba military cooperation',
            'venezuela crisis instability',
            'venezuela opposition military',
            'venezuela protest crackdown',
        ],
        'gdelt_queries_es': [
            'venezuela crisis militar transicion',
            'venezuela colectivos armados violencia',
            'venezuela fuerzas armadas faccion',
            'venezuela maduro capturado detenido',
            'venezuela tren de aragua crimen',
        ],
        'newsapi_queries': [
            'Venezuela military transition instability',
            'Venezuela armed groups violence crisis',
            'Venezuela US DEA military operation',
            'Venezuela Maduro regime collapse',
        ],
        'rss_feeds': [
            'https://news.google.com/rss/search?q=venezuela+military+OR+maduro+transition+OR+crisis&hl=en&gl=US&ceid=US:en',
            'https://news.google.com/rss/search?q=venezuela+armed+groups+OR+colectivos+OR+tren+de+aragua&hl=en&gl=US&ceid=US:en',
        ],
        'keywords_escalation': [
            'civil war', 'armed conflict', 'military coup', 'power struggle',
            'colectivos attack', 'armed factions', 'us military venezuela',
            'dea operation venezuela', 'regime collapse', 'government collapse',
            'maduro arrested', 'maduro captured', 'venezuela war',
            # Transition chaos (v1.1.0 — post-Maduro)
            'maduro extradited', 'maduro detention', 'maduro trial',
            'venezuela transition', 'venezuela new government',
            'venezuela unrest', 'venezuela crisis', 'venezuela violence',
            'colectivos', 'pro-maduro militia', 'venezuela militia',
            'venezuela political prisoners', 'venezuela opposition',
            'venezuela sanctions', 'venezuela oil embargo',
            'venezuela humanitarian', 'venezuela food shortage',
            'nicolas maduro', 'chavismo', 'psuv',
        ],
        'keywords_stability': [
            'venezuela peace', 'venezuela ceasefire', 'venezuela agreement',
            'venezuela election', 'venezuela transition government',
            'venezuela negotiations', 'venezuela humanitarian aid',
        ],
        'score_modifiers': {
            'transition_chaos': -15,
            'us_military_presence': -8,
            'armed_faction_activity': -12,
            'narco_military': -10,
            'international_support': +5,
            'ceasefire_agreement': +10,
        }
    },

    'cuba': {
        'name': 'Cuba',
        'flag': '🇨🇺',
        'base_conflict_pct': 45,
        'context': 'Declining regime stability. Chronic blackouts fueling unrest. Russian/Chinese military interest. Protest suppression ongoing.',
        'labels': {
            'low':    'Stable',
            'medium': 'Stressed',
            'high':   'Unstable',
            'surge':  'Crisis'
        },
        'gdelt_queries_en': [
            'cuba protests military crackdown',
            'cuba regime stability crisis',
            'russia cuba military base',
            'china cuba spy intelligence',
            'cuba economic collapse blackout',
            'cuba armed forces stability',
            'cuba dissidents arrested military',
            'cuba mass exodus instability',
        ],
        'gdelt_queries_es': [
            'cuba protestas represion militar',
            'cuba crisis economica apagon',
            'cuba militares estabilidad',
            'cuba detenidos presos politicos',
        ],
        'newsapi_queries': [
            'Cuba protests crackdown instability',
            'Cuba Russia military base Caribbean',
            'Cuba economic crisis blackouts unrest',
            'Cuba regime stability armed forces',
        ],
        'rss_feeds': [
            'https://news.google.com/rss/search?q=cuba+protests+military+OR+crackdown+OR+instability&hl=en&gl=US&ceid=US:en',
            'https://news.google.com/rss/search?q=cuba+russia+military+OR+china+cuba+spy+base&hl=en&gl=US&ceid=US:en',
        ],
        'keywords_escalation': [
            'cuba protests', 'cuba crackdown', 'cuba uprising', 'cuba unrest',
            'blackout protests', 'food shortage protests', 'cuba arrested',
            'russia cuba military', 'china cuba base', 'cuba economic collapse',
            'cuba mass exodus', 'july 11', 'cuba dissidents',
        ],
        'keywords_stability': [
            'cuba stability', 'cuba government control', 'cuba military loyal',
            'cuba economy recovering', 'cuba aid',
        ],
        'score_modifiers': {
            'protest_activity': -12,
            'foreign_military_presence': -8,
            'economic_collapse': -10,
            'blackout_unrest': -8,
            'regime_crackdown': -5,
            'government_stability': +8,
        }
    },

    'haiti': {
        'name': 'Haiti',
        'flag': '🇭🇹',
        'base_conflict_pct': 85,
        'context': ('Gangs of the Viv Ansanm alliance hold about half of Port-au-Prince. A UN-backed Gang Suppression Force and about '
                    '2,000 Salvadoran soldiers fight them beside the Haitian police. Prime Minister Fils-Aime governs with no '
                    'parliament and no president. The vote is set for July 18, 2027.'),
        'labels': {
            'low':    'Reduced Violence',
            'medium': 'Active Gang War',
            'high':   'Crisis',
            'surge':  'Catastrophic'
        },
        'gdelt_queries_en': [
            'haiti gang violence Viv Ansanm',
            'haiti gang suppression force',
            'haiti salvadoran troops',
            'haiti port-au-prince gang control',
            'haiti G9 gang attack police',
            'haiti government collapse security',
            'haiti election prime minister',
            'haiti gang weapons territory',
            'haiti hostage kidnapping',
            'haiti police overwhelmed gang',
            'haiti cite soleil violence',
        ],
        'gdelt_queries_es': [
            'haiti pandillas armadas violencia',
            'haiti tropas salvadorenas',
            'haiti crisis gobierno pandillas',
        ],
        'newsapi_queries': [
            'Haiti gang violence Gang Suppression Force',
            'Haiti Salvadoran troops',
            'Haiti Viv Ansanm gang control',
            'Haiti government collapse instability',
        ],
        'rss_feeds': [
            'https://news.google.com/rss/search?q=haiti+gang+OR+troops+OR+election+OR+displaced&hl=en&gl=US&ceid=US:en',
            'https://news.google.com/rss/search?q=haiti+viv+ansanm+OR+g9+gang+OR+port-au-prince+security&hl=en&gl=US&ceid=US:en',
        ],
        'keywords_escalation': [
            'gang attack', 'gang violence', 'gang control', 'gang seize',
            'gang massacre', 'viv ansanm', 'g9 gang', 'salvadoran soldiers killed', 'offensive',
            'police overwhelmed', 'police retreat', 'government collapse',
            'port-au-prince attack', 'cite soleil', 'hostage', 'kidnapping',
            'haiti crisis', 'armed gang', 'gang territory',
        ],
        'keywords_stability': [
            'security mission progress', 'gang surrender', 'gang dismantled',
            'gang suppression force arrives', 'haiti police restored', 'gang arrested',
            'security restored', 'haiti ceasefire',
        ],
        'score_modifiers': {
            'gang_territorial_control': -20,
            'police_collapse': -15,
            'government_absence': -12,
            'mass_atrocity': -15,
            'security_mission_active': +8,
            'gang_retreat': +10,
            'international_support': +5,
        }
    },

    'panama': {
        'name': 'Panama',
        'flag': '🇵🇦',
        'base_conflict_pct': 18,
        # Dec 6 2026: context brought up to date (BRI exit, ports annulled, MOU, El Nino)
        'context': ('Out of the Belt and Road (Feb 2025); Hutchison port concessions at both ends of the canal annulled '
                    '(Jan 2026), China warning of a "heavy price"; US troops rotate under a 2025 MOU (no permanent bases). '
                    'El Nino has the canal tightening draft limits as Gatun Lake falls.'),
        'labels': {
            'low':    'Stable',
            'medium': 'Elevated Tension',
            'high':   'Political Crisis',
            'surge':  'Security Crisis'
        },
        'gdelt_queries_en': [
            'panama canal sovereignty military',
            'china panama canal port control',
            'trump panama canal pressure',
            'panama darien gap military security',
            'panama narco trafficking security',
            'panama political instability',
            'panama canal disruption threat',
            'panama canal draft restriction gatun',
            'hutchison panama ports arbitration',
            'cobre panama mine restart protest',
            'us panama military relations',
        ],
        'gdelt_queries_es': [
            'panama canal soberania militar',
            'china canal panama control',
            'panama darien migracion seguridad',
            'panama narcotrafico militar',
        ],
        'newsapi_queries': [
            'Panama Canal sovereignty China military',
            'Trump Panama Canal pressure',
            'Panama Darien Gap security military',
            'Panama narco trafficking instability',
        ],
        'rss_feeds': [
            'https://news.google.com/rss/search?q=panama+canal+military+OR+china+panama+OR+sovereignty&hl=en&gl=US&ceid=US:en',
        ],
        'keywords_escalation': [
            'canal sovereignty crisis', 'china canal control', 'canal closure',
            'canal disruption', 'trump panama', 'us panama tension',
            'panama protest canal', 'darien crisis', 'narco panama attack',
            'canal military threat', 'canal seized',
        ],
        'keywords_stability': [
            'canal operating normally', 'panama stability', 'panama economy',
            'canal traffic normal', 'panama us relations stable',
        ],
        'score_modifiers': {
            'canal_sovereignty_pressure': -8,
            'chinese_influence': -6,
            'narco_activity': -5,
            'darien_crisis': -4,
            'us_military_support': +6,
            'canal_normal_ops': +5,
        }
    },

    'colombia': {
        'name': 'Colombia',
        'flag': '🇨🇴',
        'base_conflict_pct': 40,
        'context': ('Colombia fights seven organized armed groups with about 29,000 members on the army count. Two of the biggest are the Clan del '
                    'Golfo and the ELN. President De la Espriella took office on August 7, 2026, and ended peace talks. The groups now attack with '
                    'cheap drones. US soldiers train Colombian troops. The Venezuela border is where the ELN hides, trades and moves.'),
        'labels': {
            'low':    'Managed Conflict',
            'medium': 'Elevated Violence',
            'high':   'Conflict Surge',
            'surge':  'Crisis'
        },
        # v1.9.0 (Dec 26 2026): the new government, the drone war and both borders. Same number of searches as before.
        'gdelt_queries_en': [
            'colombia ELN attack',
            'colombia FARC dissident attack',
            'colombia drone attack soldiers',
            'colombia US troops training strikes',
            'colombia venezuela border ELN',
            'colombia clan del golfo',
            'colombia de la espriella security',
            'colombia displaced catatumbo cauca',
        ],
        'gdelt_queries_es': [
            'colombia eln ataque',
            'colombia disidencias farc ataque',
            'colombia ataque drones ejercito',
            'colombia frontera venezuela eln',
            'colombia clan del golfo',
        ],
        'newsapi_queries': [
            'Colombia ELN attack',
            'Colombia drone attack soldiers',
            'Colombia De la Espriella United States',
            'Colombia Venezuela border violence',
        ],
        'rss_feeds': [
            'https://news.google.com/rss/search?q=colombia+ELN+OR+FARC+OR+drone+OR+guerrilla+attack&hl=en&gl=US&ceid=US:en',
            'https://news.google.com/rss/search?q=colombia+eln+OR+disidencias+OR+%22clan+del+golfo%22+ataque&hl=es-419&gl=CO&ceid=CO:es-419',
            'https://news.google.com/rss/search?q=site:eltiempo.com+OR+site:elespectador.com+OR+site:elcolombiano.com+orden+publico&hl=es-419&gl=CO&ceid=CO:es-419',
        ],
        'keywords_escalation': [
            'eln attack', 'farc dissident', 'guerrilla attack', 'colombia bomb',
            'colombia ambush', 'colombian soldiers killed', 'soldiers killed in colombia', 'pipeline attack',
            'colombia drone attack', 'drone attack in colombia', 'ataque con drones', 'ataque con dron',
            'soldados muertos', 'soldados asesinados', 'policias asesinados', 'carro bomba', 'colombia car bomb',
            'clan del golfo attack', 'ataque del eln', 'colombia massacre', 'masacre en', 'paro armado', 'armed strike',
            'desplazamiento masivo', 'us strike in colombia', 'us strikes in colombia',
        ],
        'keywords_stability': [
            'colombia ceasefire', 'colombia peace talks', 'colombia negotiations',
            'eln ceasefire', 'cese al fuego', 'colombia security improvement', 'guerrilla surrender', 'desmovilizacion',
        ],
        'score_modifiers': {
            'eln_attack': -10,
            'farc_dissident_attack': -10,
            'us_military_support': +6,
            'ceasefire_active': +8,
            'peace_talks_progress': +6,
            'venezuela_border_tension': -5,
        }
    },

    'mexico': {
        'name': 'Mexico',
        'flag': '🇲🇽',
        'base_conflict_pct': 38,
        'context': 'Cartel military operations ongoing. Inward-facing conflict. CJNG and Sinaloa Cartel conducting military-style operations. US border pressure and cartel terrorist designation.',
        'labels': {
            'low':    'Baseline Violence',
            'medium': 'Elevated Cartel Activity',
            'high':   'Cartel Surge',
            'surge':  'Crisis'
        },
        'gdelt_queries_en': [
            'mexico cartel military operation',
            'CJNG sinaloa cartel attack',
            'mexico army cartel confrontation',
            'mexico cartel drone attack',
            'us mexico border military',
            'mexico cartel terrorist designation',
            'mexico fentanyl military operation',
            'mexico cartel massacre civilians',
            'mexico state capture cartel',
            'mexico police cartel corruption',
        ],
        'gdelt_queries_es': [
            'mexico cartel operacion militar',
            'cjng jalisco cartel ataque',
            'mexico ejercito cartel enfrentamiento',
            'narco drones mexico',
            'mexico guardia nacional cartel',
            'mexico masacre cartel civiles',
        ],
        'newsapi_queries': [
            'Mexico cartel military operation violence',
            'CJNG Sinaloa cartel attack military',
            'Mexico army cartel confrontation',
            'Mexico US border military deployment',
        ],
        'rss_feeds': [
            'https://news.google.com/rss/search?q=mexico+cartel+military+OR+cjng+attack+OR+army+cartel&hl=en&gl=US&ceid=US:en',
            'https://news.google.com/rss/search?q=mexico+cartel+massacre+OR+drone+attack+OR+state+capture&hl=en&gl=US&ceid=US:en',
        ],
        'keywords_escalation': [
            'cartel attack', 'cartel ambush', 'cartel massacre', 'cartel drone',
            'cjng attack', 'sinaloa attack', 'narco roadblock', 'cartel convoy',
            'mexico army casualties', 'cartel territory', 'state capture',
            'police cartel', 'mayor cartel', 'governor cartel',
            'mexico massacre', 'mass grave mexico',
        ],
        'keywords_stability': [
            'cartel arrested', 'cartel leader captured', 'cartel dismantled',
            'mexico security operation success', 'cartel surrender',
        ],
        'score_modifiers': {
            'cartel_military_ops': -12,
            'drone_attack': -8,
            'state_capture': -10,
            'us_military_pressure': -3,
            'cartel_leader_captured': +8,
            'security_operation_success': +5,
        }
    },

    'brazil': {
        'name': 'Brazil',
        'flag': '🇧🇷',
        'base_conflict_pct': 20,
        'context': ('Brazil sells most to China and argues most with the United States. US tariffs reach 37.5% on some Brazilian goods, and a hearing on '
                    'sugar and aircraft opens on January 14, 2027. China buys more than a quarter of Brazil\'s exports. Washington calls the PCC and '
                    'Comando Vermelho gangs terrorist groups. President Lula starts a new term on January 5, 2027.'),
        'labels': {
            'low':    'Stable',
            'medium': 'Elevated',
            'high':   'Stressed',
            'surge':  'Crisis'
        },
        # v1.10.0 (Dec 26 2026): Brazil's own news. The old searches were all about the army and the Amazon, so the
        # card led with a fire and a pop concert. Four Portuguese searches take the place of four Spanish ones.
        'gdelt_queries_en': [
            'brazil us tariffs',
            'brazil china trade',
            'brazil rare earths minerals',
            'brazil lula trump',
            'brazil PCC comando vermelho',
            'brazil police operation gang',
            'brazil supreme court bolsonaro',
            'brazil military government plot',
        ],
        'gdelt_queries_pt': [
            'brasil eua tarifas',
            'brasil china',
            'pcc comando vermelho ataque',
            'stf bolsonaro golpe',
        ],
        'newsapi_queries': [
            'Brazil US tariffs Lula Trump',
            'Brazil China trade minerals',
            'Brazil PCC Comando Vermelho',
            'Brazil Supreme Court Bolsonaro',
        ],
        'rss_feeds': [
            'https://news.google.com/rss/search?q=brazil+tariffs+OR+china+OR+PCC+OR+%22supreme+court%22+OR+army&hl=en&gl=US&ceid=US:en',
            'https://news.google.com/rss/search?q=brasil+tarifas+EUA+OR+china+OR+%22terras+raras%22&hl=pt-BR&gl=BR&ceid=BR:pt-419',
            'https://news.google.com/rss/search?q=PCC+OR+%22Comando+Vermelho%22+ataque+OR+opera%C3%A7%C3%A3o&hl=pt-BR&gl=BR&ceid=BR:pt-419',
        ],
        'keywords_escalation': [
            'brazil coup', 'military coup brazil', 'golpe militar', 'brazil political crisis',
            'us strike in brazil', 'us strikes in brazil', 'us military action in brazil', 'ataque dos eua ao brasil',
            'pcc attack', 'ataque do pcc', 'ataque do comando vermelho', 'ataque da facção', 'buses burned', 'ônibus incendiados',
            'police officers killed in brazil', 'policiais mortos', 'chacina', 'plot to attack', 'plano de ataque', 'planejar ataques',
            'new us tariff on brazil', 'new tariffs on brazil', 'nova tarifa dos eua', 'novo tarifaço',
            'brazil retaliates', 'brasil retalia', 'brazil border military conflict',
        ],
        'keywords_stability': [
            'end diplomatic standoff', 'restore ambassadors', 'approves us ambassador', 'approval for us ambassador', 'encerra crise diplomática',
            'brazil trade deal', 'acordo comercial', 'tariffs lifted', 'lifts tariffs', 'retira tarifas', 'tariff relief for brazil',
        ],
        'score_modifiers': {
            'coup_attempt': -20,
            'political_crisis': -10,
            'organized_crime_surge': -8,
            'democratic_stability': +8,
            'military_loyalty': +6,
            'economy_stable': +5,
        }
    },

    'us': {
        'name': 'United States',
        'flag': '🇺🇸',
        'base_conflict_pct': 12,
        'context': 'SCAFFOLD -- Phase 2 full scoring. Tracks: economic indicators (S&P, gas, CPI), political cohesion, democratic institutions, military posture, social stability. Active combat operations in Iran (March 2026).',
        'labels': {
            'low':    'Resilient',
            'medium': 'Stressed',
            'high':   'Fractured',
            'surge':  'Constitutional Crisis'
        },
        'gdelt_queries_en': [
            'united states political instability',
            'us democratic institutions crisis',
            'us military operations iran',
            'us domestic unrest protests',
            'us economic crisis recession',
            'us constitutional crisis',
            'no kings protest united states',
            'anti trump protest rally',
            'mass protest washington dc',
            'nationwide protest demonstration',
            'us political protest crackdown',
            'trump executive order protest',
            'federal workers protest',
            'us tariffs economic impact',
            'us recession fears market',
        ],
        'gdelt_queries_es': [],
        'newsapi_queries': [
            'United States political instability crisis',
            'US democratic institutions stress',
            'US domestic unrest military',
        ],
        'rss_feeds': [
            'https://news.google.com/rss/search?q=united+states+political+crisis+OR+instability+OR+constitutional+crisis&hl=en&gl=US&ceid=US:en',
        ],
        'keywords_escalation': [
            # Protests / demonstrations (v1.1.0 — No Kings, anti-administration)
            'no kings protest', 'no kings rally', 'anti-trump protest',
            'protest washington', 'protest united states', 'mass protest',
            'nationwide protest', 'demonstration washington dc',
            'protest crackdown', 'protest arrested', 'protest violence',
            'rally washington', 'march washington', 'civil disobedience',
            # Political instability
            'constitutional crisis', 'democratic backsliding', 'political violence',
            'us civil unrest', 'institutional collapse', 'us martial law',
            'us government shutdown extended', 'debt default',
            'executive overreach', 'congress standoff', 'political crisis',
            'impeachment', 'federal standoff', 'state federal conflict',
            # Economic stress signals
            'market crash', 'recession fears', 'economic crisis united states',
            'tariff crisis', 'trade war escalation', 'federal layoffs',
        ],
        'keywords_stability': [
            'us economic recovery', 'bipartisan', 'democratic norms',
            'institutions holding', 'us stability',
        ],
        'score_modifiers': {
            'active_war_operations': -5,
            'political_crisis': -8,
            'economic_stress': -5,
            'institutional_stability': +8,
            'military_cohesion': +5,
        }
    },

    # ════════════════════════════════════════════════════════════
    # CHILE (NEW v1.2.0) -- Copper convergence anchor
    # ════════════════════════════════════════════════════════════
    # World's #1 copper producer (~24% global supply). Stable democracy
    # with strong institutions. Primary instability vectors:
    #   - Mapuche territorial conflict in Araucania
    #   - Codelco / mining sector strikes (copper supply shock signal)
    #   - Constitutional reform aftermath (2022/2023 dual rejections)
    #   - Lithium Triangle / Argentina-Bolivia border politics
    'chile': {
        'name': 'Chile',
        'flag': '🇨🇱',
        'base_conflict_pct': 15,
        'context': 'Stable democracy with social mobilization vectors. World #1 copper producer (~24% global). Mapuche conflict in Araucania, periodic mining strikes (Codelco/Escondida), Lithium Triangle politics. Lower kinetic risk than other WHA states.',
        'labels': {
            'low':    'Stable',
            'medium': 'Social Tension',
            'high':   'Crisis',
            'surge':  'Active Crisis'
        },
        'gdelt_queries_en': [
            'chile mapuche conflict araucania',
            'chile copper strike codelco',
            'chile mining protest',
            'chile boric protest',
            'chile constitutional crisis',
            'chile lithium argentina bolivia',
            'chile escondida bhp strike',
            'chile carabineros violence',
            'chile state of emergency',
        ],
        'gdelt_queries_es': [
            'chile mapuche araucania conflicto',
            'chile codelco huelga cobre',
            'chile mineria protesta',
            'chile estado emergencia',
            'chile boric crisis',
            'chile carabineros violencia',
            'chile escondida huelga',
        ],
        'newsapi_queries': [
            'Chile copper mining strike',
            'Chile Mapuche Araucania conflict',
            'Chile constitutional reform crisis',
            'Chile Codelco production disruption',
        ],
        'rss_feeds': [
            'https://news.google.com/rss/search?q=chile+copper+OR+codelco+OR+mining+strike&hl=en&gl=US&ceid=US:en',
            'https://news.google.com/rss/search?q=chile+mapuche+OR+araucania+OR+state+of+emergency&hl=en&gl=US&ceid=US:en',
            # Dec 19, 2026: r/chile and r/copper RSS removed -- Reddit ended
            # RSS on Nov 13, 2026 (see reddit_status.py).
        ],
        'keywords_escalation': [
            # Mapuche conflict
            'mapuche attack', 'araucania violence', 'mapuche arson',
            'cam attack', 'weichan auka mapu', 'chile state emergency',
            'araucania state emergency', 'mapuche armed',
            # Mining disruption
            'codelco strike', 'escondida strike', 'chuquicamata strike',
            'chile copper strike', 'chile mining shutdown', 'mining production halt',
            'antofagasta strike', 'collahuasi strike',
            # Political crisis
            'chile constitutional crisis', 'boric impeachment', 'boric crisis',
            'chile protest crackdown', 'chile mass protest', 'chile riots',
            # Lithium Triangle tensions
            'chile bolivia border', 'chile argentina lithium dispute',
            'chile lithium nationalization',
            # Spanish (regional press)
            'chile huelga cobre', 'chile araucania ataque', 'chile estallido social',
        ],
        'keywords_stability': [
            'chile stability', 'chile elections normal', 'chile economy',
            'codelco production normal', 'chile peace mapuche',
            'chile peaceful protest', 'chile dialogue agreement',
            'chile constitutional process complete', 'chile mining agreement',
        ],
        'score_modifiers': {
            'mapuche_attack':        -8,
            'mining_strike_active':  -6,
            'copper_supply_shock':   -10,  # has global market implications
            'state_of_emergency':    -10,
            'constitutional_crisis': -8,
            'mass_protest':          -5,
            'mining_agreement':      +6,
            'political_stability':   +6,
            'lithium_deal':          +4,
        }
    },

    # ════════════════════════════════════════════════════════════
    # PERU (NEW v1.2.0) -- Copper #2 + presidential instability
    # ════════════════════════════════════════════════════════════
    # World's #2 copper producer (~10% global supply). Multiple presidents
    # in 5 years; Boluarte legitimacy crisis ongoing. Las Bambas mine is
    # the canonical disruption site. VRAEM (Apurimac/Ene/Mantaro valley)
    # has Shining Path remnants + cocaine cultivation.
    'peru': {
        'name': 'Peru',
        'flag': '🇵🇪',
        'base_conflict_pct': 42,
        'context': 'Presidential instability (5 presidents in 5 years). Boluarte legitimacy crisis. Mining-region violence centered on Las Bambas / Apurimac. VRAEM cocaine + Shining Path remnants. Castillo aftermath ongoing. World #2 copper producer.',
        'labels': {
            'low':    'Managed Instability',
            'medium': 'Political Stress',
            'high':   'Crisis',
            'surge':  'State Crisis'
        },
        'gdelt_queries_en': [
            'peru boluarte crisis impeachment',
            'peru las bambas mining blockade',
            'peru mining protest violence',
            'peru shining path vraem',
            'peru castillo trial',
            'peru congress impeachment',
            'peru protest crackdown',
            'peru copper production halt',
            'peru antamina cuajone strike',
            'peru cocaine vraem military',
        ],
        'gdelt_queries_es': [
            'peru boluarte crisis vacancia',
            'peru las bambas mineria bloqueo',
            'peru mineria protesta violencia',
            'peru sendero luminoso vraem',
            'peru castillo juicio',
            'peru protesta represion',
            'peru cobre produccion',
        ],
        'newsapi_queries': [
            'Peru Boluarte political crisis',
            'Peru Las Bambas mining blockade',
            'Peru Castillo trial congress',
            'Peru VRAEM Shining Path military operation',
        ],
        'rss_feeds': [
            'https://news.google.com/rss/search?q=peru+boluarte+OR+impeachment+OR+crisis&hl=en&gl=US&ceid=US:en',
            'https://news.google.com/rss/search?q=peru+las+bambas+OR+copper+strike+OR+mining+blockade&hl=en&gl=US&ceid=US:en',
            'https://news.google.com/rss/search?q=peru+vraem+OR+shining+path+OR+sendero&hl=en&gl=US&ceid=US:en',
            # Dec 19, 2026: r/peru and r/copper RSS removed -- Reddit ended
            # RSS on Nov 13, 2026 (see reddit_status.py).
        ],
        'keywords_escalation': [
            # Mining disruption (commodity-critical)
            'las bambas blockade', 'las bambas closed', 'las bambas halt',
            'peru copper blockade', 'peru mining blockade', 'antamina strike',
            'cuajone strike', 'peru copper production halt',
            'mining region violence', 'peru mining protest violence',
            # Political instability
            'boluarte impeachment', 'boluarte vacancia', 'boluarte crisis',
            'peru congress crisis', 'peru president impeached',
            'peru constitutional crisis', 'peru political prisoners',
            'castillo trial', 'castillo conviction',
            # Insurgent / criminal violence
            'shining path attack', 'sendero luminoso ataque', 'vraem attack',
            'peru cocaine raid', 'peru police killed', 'peru military killed',
            # Mass mobilization
            'peru mass protest', 'peru protest crackdown', 'peru protest deaths',
            'peru state of emergency', 'peru estado emergencia',
        ],
        'keywords_stability': [
            'peru election normal', 'peru economic stability', 'peru mining agreement',
            'las bambas operating', 'peru constitutional process',
            'peru dialogue agreement', 'peru ceasefire mining',
        ],
        'score_modifiers': {
            'las_bambas_disruption':  -10,  # canonical commodity supply-shock signal
            'mining_blockade':        -8,
            'boluarte_impeachment':   -10,
            'mass_protest_deaths':    -12,
            'shining_path_attack':    -8,
            'state_of_emergency':     -8,
            'mining_agreement':       +6,
            'political_stabilization': +6,
        }
    },

    # ── v1.6.0 (Nov 3 2026) ──────────────────────────────────────────────
    'argentina': {
        'name': 'Argentina',
        'flag': '🇦🇷',
        'base_conflict_pct': 22,
        'context': ('Milei government between two patrons: a US$20bn US Treasury swap line and a US$19bn China '
                    'swap renewed for five years (Aug 2026). China\'s Neuquén deep-space station, lithium, Patagonian '
                    'fishing fleets. Tri-Border Area (Puerto Iguazú). 1992 embassy and 1994 AMIA bombings.'),
        'labels': {'low': 'Stable', 'medium': 'Stressed', 'high': 'Unstable', 'surge': 'Crisis'},
        'gdelt_queries_en': [
            'argentina milei protest strike',
            'argentina china swap investment',
            'argentina china space station neuquen',
            'argentina peso inflation crisis',
            'argentina hezbollah amia tri-border',
            'argentina lithium china',
            'argentina falklands malvinas',
            'argentina us treasury swap',
        ],
        'gdelt_queries_es': [
            'argentina milei paro protesta',
            'argentina china swap inversion',
            'argentina estacion espacial china neuquen',
            'argentina hezbollah amia triple frontera',
            'argentina crisis economica peso',
        ],
        'newsapi_queries': [
            'Argentina Milei economy protest',
            'Argentina China influence swap lithium',
            'Argentina United States Treasury swap',
            'Argentina AMIA Hezbollah Iran',
        ],
        'rss_feeds': [
            'https://news.google.com/rss/search?q=argentina+milei+OR+china+argentina+OR+argentina+economy&hl=en&gl=US&ceid=US:en',
            'https://news.google.com/rss/search?q=argentina+china+OR+milei+protesta+OR+triple+frontera&hl=es-419&gl=AR&ceid=AR:es-419',
        ],
        'keywords_escalation': [
            'general strike argentina', 'paro general', 'argentina protests', 'argentina riot',
            'argentina state of siege', 'peso collapse', 'argentina default', 'capital controls argentina',
            'cepo', 'argentina hyperinflation', 'chinese military argentina', 'neuquen station',
            'chinese fishing fleet argentina', 'hezbollah argentina', 'amia', 'triple frontera',
            'tri-border area', 'falklands tension', 'malvinas', 'argentina impeachment',
            'milei corruption', 'argentina crackdown',
        ],
        'keywords_stability': [
            'argentina imf agreement', 'argentina inflation falls', 'argentina reform passed',
            'argentina investment', 'argentina recovery', 'argentina bond rally',
        ],
        'score_modifiers': {},
    },

    'paraguay': {
        'name': 'Paraguay',
        'flag': '🇵🇾',
        'base_conflict_pct': 20,
        'context': ('Peña government; one of the last states recognising Taiwan, so a target of Beijing\'s courtship. '
                    'Ciudad del Este anchors the Tri-Border Area with Brazil and Argentina -- smuggling, money laundering, '
                    'and long-reported Hizballah-linked finance. Organised crime (PCC) on the Brazil border.'),
        'labels': {'low': 'Stable', 'medium': 'Stressed', 'high': 'Unstable', 'surge': 'Crisis'},
        'gdelt_queries_en': [
            'paraguay tri-border area hezbollah',
            'ciudad del este money laundering',
            'paraguay taiwan china recognition',
            'paraguay pcc organized crime',
            'paraguay pena government',
            'paraguay drug trafficking cocaine',
        ],
        'gdelt_queries_es': [
            'paraguay triple frontera hezbollah',
            'ciudad del este lavado de dinero',
            'paraguay taiwan china',
            'paraguay pcc crimen organizado',
            'paraguay narcotrafico',
        ],
        'newsapi_queries': [
            'Paraguay Tri-Border Area Hezbollah',
            'Paraguay Taiwan China recognition',
            'Paraguay organized crime PCC cocaine',
        ],
        'rss_feeds': [
            'https://news.google.com/rss/search?q=paraguay+OR+%22ciudad+del+este%22+OR+%22tri-border+area%22&hl=en&gl=US&ceid=US:en',
            'https://news.google.com/rss/search?q=paraguay+OR+%22ciudad+del+este%22+OR+%22triple+frontera%22&hl=es-419&gl=PY&ceid=PY:es-419',
        ],
        'keywords_escalation': [
            'hezbollah paraguay', 'hezbollah ciudad del este', 'tri-border area', 'triple frontera',
            'terror financing paraguay', 'ofac paraguay', 'money laundering paraguay', 'lavado de dinero',
            'pcc paraguay', 'cartel paraguay', 'cocaine seizure paraguay', 'paraguay prison riot',
            'paraguay protests', 'paraguay impeachment', 'juicio politico', 'paraguay drops taiwan',
            'paraguay recognizes china', 'assassination paraguay', 'sicario',
        ],
        'keywords_stability': [
            'paraguay taiwan reaffirm', 'paraguay us cooperation', 'paraguay investment',
            'paraguay extradition', 'paraguay arrests traffickers',
        ],
        'score_modifiers': {},
    },

    # ── v1.8.0 (Dec 26 2026): EL SALVADOR ──────────────────────────────
    'el_salvador': {
        'name': 'El Salvador',
        'flag': '🇸🇻',
        'base_conflict_pct': 24,
        'context': ('President Bukele asks for a third term on February 28, 2027. Homicides are down about 97% since 2019 on police '
                    'figures, under emergency powers renewed every 30 days since March 2022 and more than 90,000 arrests. '
                    'About 2,000 of his soldiers fight gangs in Haiti. Money sent home from the United States is about 27% '
                    'of the economy.'),
        'labels': {'low': 'Stable', 'medium': 'Stressed', 'high': 'Unstable', 'surge': 'Crisis'},
        'gdelt_queries_en': [
            'el salvador bukele',
            'el salvador election 2027',
            'salvadoran troops haiti',
            'el salvador state of exception',
            'el salvador cecot prison',
            'el salvador deportation remittances',
        ],
        'gdelt_queries_es': [
            'bukele elecciones',
            'soldados salvadorenos haiti',
            'el salvador regimen de excepcion',
            'el salvador fmi deuda',
        ],
        'newsapi_queries': [
            'El Salvador Bukele',
            'El Salvador Haiti troops',
        ],
        'rss_feeds': [
            'https://news.google.com/rss/search?q=%22el+salvador%22+OR+bukele+OR+salvadoran&hl=en&gl=US&ceid=US:en',
            'https://news.google.com/rss/search?q=%22el+salvador%22+OR+bukele&hl=es-419&gl=US&ceid=US:es-419',
            'https://news.google.com/rss/search?q=site:elsalvador.com+OR+site:laprensagrafica.com+OR+site:elfaro.net&hl=es-419&gl=US&ceid=US:es-419',
        ],
        'keywords_escalation': [
            'salvadoran soldiers killed', 'soldados salvadorenos muertos', 'salvadoran troops', 'el salvador massacre', 'masacre el salvador',
            'el salvador protests', 'protestas el salvador', 'el salvador state of exception extended', 'regimen de excepcion',
            'el salvador opposition arrested', 'opositor detenido', 'el salvador election fraud', 'fraude electoral',
            'el salvador prison deaths', 'muertes en prision', 'us sanctions el salvador', 'tps el salvador ends',
            'el salvador journalist arrested', 'periodista detenido', 'el salvador default',
        ],
        'keywords_stability': [
            'el salvador imf approves', 'el salvador investment', 'el salvador credit rating upgrade',
            'technicians freed', 'tecnicos liberados', 'el salvador homicides fall',
        ],
        'score_modifiers': {},
    },

    # ── v1.11.0 (Jan 1 2027): NICARAGUA ────────────────────────────────
    'nicaragua': {
        'name': 'Nicaragua',
        'flag': '🇳🇮',
        'base_conflict_pct': 42,
        'context': ('Daniel Ortega, 81, was last seen in public on November 9, 2026. The law names his wife and co-president, Rosario '
                    'Murillo, and the army decides whether that holds. Washington keeps an emergency, tariffs and sanctions on the '
                    'country, and it struck Managua\'s friend Cuba on December 28, 2026. At least 838,363 people have left since 2018.'),
        'labels': {'low': 'Stable', 'medium': 'Stressed', 'high': 'Unstable', 'surge': 'Crisis'},
        'gdelt_queries_en': [
            'nicaragua ortega murillo',
            'nicaragua army succession',
            'nicaragua united states sanctions',
            'nicaragua political prisoners',
            'nicaragua costa rica exiles',
            'nicaragua china russia',
        ],
        'gdelt_queries_es': [
            'nicaragua ortega murillo',
            'nicaragua ejercito sucesion',
            'nicaragua estados unidos sanciones',
            'nicaragua presos politicos',
        ],
        'newsapi_queries': [
            'Nicaragua Ortega Murillo',
            'Nicaragua Trump',
        ],
        'rss_feeds': [
            'https://news.google.com/rss/search?q=nicaragua+OR+managua&hl=en&gl=US&ceid=US:en',
            'https://news.google.com/rss/search?q=nicaragua+OR+managua&hl=es-419&gl=US&ceid=US:es-419',
            'https://news.google.com/rss/search?q=site:confidencial.digital+OR+site:laprensani.com+OR+site:divergentes.com&hl=es-419&gl=US&ceid=US:es-419',
        ],
        'keywords_escalation': [
            'strike on nicaragua', 'strikes on nicaragua', 'ataque a nicaragua', 'ataque contra nicaragua', 'military action against nicaragua', 'accion militar contra nicaragua',
            'nicaragua coup', 'golpe de estado en nicaragua', 'nicaragua mutiny', 'ejercito de nicaragua desconoce', 'generals arrested', 'generales detenidos',
            'nicaragua protests', 'protestas en nicaragua', 'nicaragua crackdown', 'represion en nicaragua', 'ortega dies', 'muere daniel ortega',
            'nicaragua sanctions', 'sanciones a nicaragua', 'nicaragua closes border', 'nicaragua cierra frontera', 'political prisoner dies', 'muere preso politico',
            'russian warships nicaragua', 'buques rusos nicaragua', 'exile shot', 'asesinan exiliado',
        ],
        'keywords_stability': [
            'nicaragua frees prisoners', 'nicaragua libera presos', 'nicaragua talks with', 'dialogo en nicaragua', 'sanctions lifted', 'levanta sanciones',
            'nicaragua elections announced', 'nicaragua restores relations', 'restablece relaciones',
        ],
        'score_modifiers': {},
    },

    # ── v1.7.0 (Dec 6 2026): HONDURAS ──────────────────────────────────
    'honduras': {
        'name': 'Honduras',
        'flag': '🇭🇳',
        'base_conflict_pct': 30,
        'context': ('Asfura government (since Jan 27 2026) reviewing the China agreements signed after Honduras dropped '
                    'Taiwan in 2023 -- no recognition decision yet. Gang violence (MS-13, Barrio 18) under the anti-gang '
                    'state of exception begun in 2022; cocaine routes through La Mosquitia; Soto Cano hosts the main US air '
                    'hub in Central America. Remittances and US trade drive the economy.'),
        'labels': {'low': 'Stable', 'medium': 'Stressed', 'high': 'Unstable', 'surge': 'Crisis'},
        'gdelt_queries_en': [
            'honduras asfura government',
            'honduras taiwan china recognition',
            'honduras gang violence ms-13',
            'honduras state of exception',
            'honduras drug trafficking cocaine',
            'honduras migration deportation',
        ],
        'gdelt_queries_es': [
            'honduras asfura gobierno',
            'honduras taiwan china relaciones',
            'honduras maras pandillas violencia',
            'honduras estado de excepcion',
            'honduras narcotrafico',
        ],
        'newsapi_queries': [
            'Honduras Asfura Taiwan China',
            'Honduras gang violence state of exception',
        ],
        'rss_feeds': [
            'https://news.google.com/rss/search?q=honduras+OR+tegucigalpa+OR+%22san+pedro+sula%22&hl=en&gl=US&ceid=US:en',
            'https://news.google.com/rss/search?q=honduras+OR+tegucigalpa+OR+%22san+pedro+sula%22&hl=es-419&gl=HN&ceid=HN:es-419',
            'https://news.google.com/rss/search?q=site:elheraldo.hn+OR+site:laprensa.hn+OR+site:proceso.hn&hl=es-419&gl=HN&ceid=HN:es-419',
        ],
        'keywords_escalation': [
            'honduras massacre', 'masacre honduras', 'honduras prison riot', 'motin carcel honduras',
            'honduras state of exception extended', 'estado de excepcion', 'ms-13 honduras', 'barrio 18',
            'honduras protests', 'protestas honduras', 'honduras political crisis', 'crisis politica honduras',
            'honduras drops china', 'honduras restores taiwan', 'restablece relaciones con taiwan',
            'honduras cocaine seizure', 'narcoavioneta', 'honduras extradition', 'honduras deportations',
            'honduras coup', 'golpe de estado honduras', 'honduras curfew', 'toque de queda honduras',
        ],
        'keywords_stability': [
            'honduras investment', 'honduras us cooperation', 'honduras homicide rate falls',
            'honduras arrests gang leaders', 'honduras imf agreement',
        ],
        'score_modifiers': {},
    },

    # ── v1.7.0 (Dec 6 2026): BOLIVIA ───────────────────────────────────
    'bolivia': {
        'name': 'Bolivia',
        'flag': '🇧🇴',
        'base_conflict_pct': 28,
        'context': ('Paz government (since Nov 8 2025) facing the dollar shortage, fuel queues and protests over subsidy '
                    'cuts; reviewing the unapproved lithium contracts with China\'s CATL consortium and Russia\'s Uranium One '
                    'while courting US and Western investors. The June 2024 failed coup and Evo Morales\'s Chapare base are '
                    'the political fault lines.'),
        'labels': {'low': 'Stable', 'medium': 'Stressed', 'high': 'Unstable', 'surge': 'Crisis'},
        'gdelt_queries_en': [
            'bolivia paz government',
            'bolivia lithium contracts china russia',
            'bolivia fuel shortage protests',
            'bolivia dollar shortage inflation',
            'bolivia evo morales chapare',
            'bolivia blockades',
        ],
        'gdelt_queries_es': [
            'bolivia rodrigo paz gobierno',
            'bolivia litio contratos',
            'bolivia escasez combustible protestas',
            'bolivia bloqueos',
            'bolivia evo morales',
        ],
        'newsapi_queries': [
            'Bolivia Paz lithium fuel',
            'Bolivia protests blockades Morales',
        ],
        'rss_feeds': [
            'https://news.google.com/rss/search?q=bolivia+OR+%22la+paz%22+bolivia+OR+%22santa+cruz%22+bolivia&hl=en&gl=US&ceid=US:en',
            'https://news.google.com/rss/search?q=bolivia+OR+%22rodrigo+paz%22+OR+bloqueos&hl=es-419&gl=BO&ceid=BO:es-419',
            'https://news.google.com/rss/search?q=site:eldeber.com.bo+OR+site:lostiempos.com+OR+site:erbol.com.bo&hl=es-419&gl=BO&ceid=BO:es-419',
        ],
        'keywords_escalation': [
            'bolivia blockades', 'bloqueos', 'bolivia general strike', 'paro general', 'cob huelga',
            'bolivia fuel shortage', 'escasez de combustible', 'filas de combustible', 'bolivia dollar shortage',
            'escasez de dolares', 'bolivia default', 'bolivia protests', 'protestas bolivia', 'bolivia coup',
            'golpe de estado', 'bolivia state of emergency', 'estado de excepcion', 'evo morales arrest',
            'orden de aprehension morales', 'chapare clashes', 'enfrentamientos chapare', 'bolivia lithium contract cancelled',
            'bolivia deaths protests', 'muertos en bloqueos',
        ],
        'keywords_stability': [
            'bolivia imf agreement', 'bolivia fuel supply restored', 'bolivia investment', 'bolivia us relations',
            'bolivia lithium law', 'bolivia bond sale',
        ],
        'score_modifiers': {},
    },

    'canada': {
        'name': 'Canada',
        'flag': '🇨🇦',
        'base_conflict_pct': 10,
        'context': ('Carney government in an open trade rupture with Washington: 50% US tariffs on some Canadian goods '
                    'since Aug 22 2026, Canadian counter-tariffs since Sep 8, auto/steel threat for Jan 1 2027 and a USMCA '
                    'review. Alberta voted 74.95% to remain in Canada on Oct 19 2026; Quebec sovereigntism and Arctic '
                    'sovereignty are the other unity files.'),
        'labels': {'low': 'Stable', 'medium': 'Stressed', 'high': 'Strained', 'surge': 'Rupture'},
        'gdelt_queries_en': [
            'canada us tariffs trade war carney',
            'canada usmca cusma review',
            'alberta separatism independence',
            'quebec sovereignty referendum parti quebecois',
            'canada arctic sovereignty',
            'canada 51st state trump',
            'canada china relations',
        ],
        'gdelt_queries_es': [],
        'newsapi_queries': [
            'Canada US tariffs Carney Trump',
            'Alberta separatism referendum',
            'Quebec sovereignty Parti Quebecois',
            'Canada Arctic sovereignty',
        ],
        'rss_feeds': [
            'https://news.google.com/rss/search?q=canada+tariffs+OR+carney+trump+OR+usmca&hl=en&gl=CA&ceid=CA:en',
            'https://news.google.com/rss/search?q=alberta+separatism+OR+quebec+sovereignty+OR+canada+arctic&hl=en&gl=CA&ceid=CA:en',
        ],
        'keywords_escalation': [
            'tariff', 'trade war', 'retaliatory tariffs', 'counter-tariffs', '51st state',
            'annexation', 'usmca withdrawal', 'cusma', 'alberta independence', 'alberta separatism',
            'quebec referendum', 'quebec sovereignty', 'parti quebecois', 'arctic sovereignty',
            'border closure canada', 'boycott american', 'canada recession', 'canada layoffs',
        ],
        'keywords_stability': [
            'canada us trade deal', 'tariffs lifted', 'tariff exemption', 'usmca renewed',
            'alberta remain', 'canada unity', 'carney trump agreement',
        ],
        'score_modifiers': {},
    },
}


# ========================================
# SHARED GATEWAYS + FEED HEALTH  (v1.3.0, Sep 27 2026)
# ========================================
# WHA was the LAST backend calling GDELT and Brave directly. Every other
# repo has been serialised, paced and budgeted since July/September; this
# one kept firing unpaced GDELT requests from the same datacenter IP the
# gateway was carefully protecting, and spending Brave quota that appeared
# in no budget. Optional imports: a missing file changes nothing except
# what /health honestly reports.
# v1.6.3: shared evidence rules for the regional sweep (stale filter + real outlet names)
try:
    from evidence_gate import drop_stale as _drop_stale, outlet_of as _outlet_of, parse_date as _parse_date
except ImportError:
    _drop_stale = None
    _outlet_of = None
    _parse_date = None
    print('[WHA] evidence_gate not available -- sweep keeps stale items and aggregator source names')

try:
    from gdelt_gateway import gdelt_fetch as _gw_gdelt, gdelt_fetch_probed as _gw_gdelt_probed
    _GDELT_GATEWAY = True
    print('[WHA GDELT] Shared GDELT gateway loaded (paced + circuit-broken)')
except ImportError:
    _gw_gdelt = None
    _GDELT_GATEWAY = False
    print('[WHA GDELT] gdelt_gateway not available -- direct, unpaced calls')

try:
    from brave_gateway import brave_fetch as _gw_brave, brave_stats as _gw_brave_stats
    _BRAVE_GATEWAY = True
    print('[WHA Brave] Shared Brave gateway loaded (daily budget enforced)')
except ImportError:
    _gw_brave = None
    _gw_brave_stats = None
    _BRAVE_GATEWAY = False
    print('[WHA Brave] brave_gateway not available -- NO shared budget')

try:
    from feed_health import record_fetch as _feed_record, feed_report as _feed_report
    _FEED_HEALTH = True
except ImportError:
    _feed_record = None
    _feed_report = None
    _FEED_HEALTH = False
    print('[WHA RSS] feed_health not available -- feed deaths will stay silent')


def _rss_record(feed_url, label, items=0, http_status=None, error=None, t0=None):
    """One line per fetch outcome. Never raises."""
    if not _feed_record:
        return
    try:
        _feed_record('wha', feed_url, items=items, label=label,
                     http_status=http_status, error=error,
                     duration_ms=((time.time() - t0) * 1000) if t0 else None)
    except Exception as _e:
        print(f'[WHA RSS] feed_health record failed: {str(_e)[:80]}')


def get_feed_health_report():
    """Feed-by-feed status for /health. 'needs_attention' is the list to read."""
    if not _feed_report:
        return {'state': 'could_not_assess',
                'reason': 'feed_health module not installed'}
    return _feed_report('wha')


# ========================================
# GDELT FETCH
# ========================================

# v2.1: When GDELT is unhealthy, short-circuit further calls in this scan
# to avoid burning 30+ seconds waiting for timeouts on every query.
_gdelt_circuit_broken = False

def fetch_gdelt(query, days=7, language='eng', max_records=50):
    global _gdelt_circuit_broken
    # v1.3.0 -- through the shared gateway when present. The gateway has its
    # own breaker, budget, pacing and Upstash cache, all shared with every
    # other caller in the platform; the per-scan flag below stays as the
    # fallback for a deploy without the module.
    if _GDELT_GATEWAY and _gw_gdelt:
        raw, _probe = _gw_gdelt_probed(query, language=language, timespan=f'{days}d',
                                       maxrecords=max_records, label=f'wha/{language}')
        raw = raw or []
        if not _probe.get('sensed'):
            print(f"[WHA GDELT] not asked ({_probe.get('reason')}): {query[:40]}")
        return [{
            'title':     a.get('title', '') or '',
            'url':       a.get('url', '') or '',
            # This file's dialect: source is a plain string domain.
            'source':    (a.get('source') if isinstance(a.get('source'), str)
                          else (a.get('source') or {}).get('name')) or 'GDELT',
            'published': a.get('published', '') or '',
            'content':   a.get('title', '') or '',
            'feed_type': 'gdelt',
        } for a in raw]

    if _gdelt_circuit_broken:
        return []  # short-circuit — give up on GDELT for the rest of this scan

    try:
        params = {
            'query': query,
            'mode': 'artlist',
            'maxrecords': max_records,
            'timespan': f'{days}d',
            'format': 'json',
            'sourcelang': language
        }
        # v2.1: Tightened timeout — GDELT either responds in 8s or it's unhealthy
        resp = requests.get(GDELT_BASE_URL, params=params, timeout=(5, 8))
        if resp.status_code == 429:
            print('[WHA GDELT] 429 rate limit -- breaking circuit')
            _gdelt_circuit_broken = True
            return []
        if resp.status_code != 200:
            return []
        data = resp.json()
        articles = data.get('articles', [])
        return [{
            'title': a.get('title', ''),
            'url': a.get('url', ''),
            'source': a.get('domain', 'GDELT'),
            'published': a.get('seendate', ''),
            'content': a.get('title', ''),
            'feed_type': 'gdelt'
        } for a in articles]
    except requests.exceptions.Timeout:
        print('[WHA GDELT] Timeout (>8s) -- breaking circuit for this scan')
        _gdelt_circuit_broken = True
        return []
    except Exception as e:
        print(f'[WHA GDELT] Error: {str(e)[:80]}')
        return []


def _reset_gdelt_circuit():
    """Call at start of each scan_country() to give GDELT a fresh chance."""
    global _gdelt_circuit_broken
    _gdelt_circuit_broken = False


# ========================================
# BRAVE SEARCH NEWS FETCH (v2.2 — multi-language fallback)
# ========================================
# Free tier: 2,000 queries/month, 1 req/sec.
# Triggered when both GDELT and NewsAPI fail.
# Sign up: https://brave.com/search/api/
# Set BRAVE_API_KEY on Render.
#
# v2.2 (Apr 25 2026): Added search_lang and country params for ES/PT/RU/etc.
# Critical for Cuba (Spanish dissident media), Brazil (PT), Mexico (ES), and
# any future theater where English-only search misses regional source coverage.

# Brave's supported language codes (subset relevant to Asifah):
#   en (English), es (Spanish), pt (Portuguese), fr (French), de (German),
#   ru (Russian), zh-hans (Chinese Simplified), ar (Arabic), fa (Persian),
#   ja (Japanese), ko (Korean), tr (Turkish), it (Italian)
#
# Brave's country codes (ISO-style 2-letter):
#   us, mx, cu (limited), ve, co, br, ar, cl, es, fr, de, ru, cn, sa, ir, il

def fetch_brave_news(query, count=20, freshness='pw', search_lang='en', country='us'):
    """
    Fetch news articles from Brave Search.

    Args:
      query: search query string
      count: max results (default 20, capped at 50 by Brave)
      freshness: 'pd' = past day, 'pw' = past week, 'pm' = past month
      search_lang: language for query parsing ('en', 'es', 'pt', etc.)
      country: country code for source bias ('us', 'mx', 've', etc.)

    Returns list of article dicts in the WHA backend schema.
    """
    if not BRAVE_API_KEY:
        return []
    # v1.3.0 -- through the shared gateway when present: one daily budget
    # across every repo, spend attributed to 'wha/brave', and a 402 stands
    # the whole platform down at once.
    if _BRAVE_GATEWAY and _gw_brave:
        raw = _gw_brave(query, count=count, freshness=freshness,
                        search_lang=search_lang, country=country,
                        label='wha/brave') or []
        out = []
        for r in raw:
            src = r.get('source')
            if isinstance(src, dict):
                src = src.get('name') or 'Brave'
            out.append({
                'title':       r.get('title', '') or '',
                'url':         r.get('url', '') or '',
                'source':      src or 'Brave',
                'published':   r.get('published', '') or r.get('publishedAt', '') or '',
                'content':     (r.get('description') or r.get('title') or ''),
                'description': r.get('description', '') or '',
                'feed_type':   'brave',
                'language':    search_lang,
            })
        return out
    try:
        headers = {
            'Accept': 'application/json',
            'X-Subscription-Token': BRAVE_API_KEY,
        }
        params = {
            'q': query,
            'count': count,
            'freshness': freshness,
            'spellcheck': '0',
            'search_lang': search_lang,
            'country': country,
            'ui_lang': search_lang,
        }
        resp = requests.get(BRAVE_NEWS_URL, headers=headers, params=params, timeout=(5, 10))
        if resp.status_code == 429:
            print(f'[WHA Brave] 429 rate limit -- skipping: {query[:40]}')
            return []
        if resp.status_code != 200:
            print(f'[WHA Brave] HTTP {resp.status_code} -- skipping')
            return []
        data = resp.json()
        results = data.get('results', [])
        articles = []
        for r in results:
            articles.append({
                'title': r.get('title', ''),
                'url': r.get('url', ''),
                'source': (r.get('meta_url') or {}).get('hostname', 'Brave'),
                'published': r.get('age', ''),
                'content': r.get('description', '') or r.get('title', ''),
                'description': r.get('description', ''),
                'feed_type': 'brave',
                'language': search_lang,  # tag the language for downstream filtering
            })
        return articles
    except Exception as e:
        print(f'[WHA Brave] Error: {str(e)[:80]}')
        return []


# ========================================
# NEWSAPI FETCH
# ========================================

# ── NewsAPI via the shared newsapi_gateway (Oct 18 2026) ──────────────
# A FALLBACK, not a feed: real requests only when GDELT is blind (or have=
# says this scan is thin); 24h cache; one 100/day key budgeted across all
# five backends. [] is never "no news" -- the reason is in the log and at
# GET /api/newsapi/health. Key: NEWSAPI_GATEWAY_KEY (NEWSAPI_KEY retired).
try:
    from newsapi_gateway import newsapi_fetch as _napi_fetch, register_newsapi_routes
    register_newsapi_routes(app)
except ImportError:
    _napi_fetch = None
    print("[WHA NewsAPI] newsapi_gateway missing -- NewsAPI off (no direct fallback, by design)")

# Article Reader (Dec 19 2026, trafilatura). Registers /api/feeds/replacements
# (feed addresses that dead/failing outlets publish today -- suggestions only)
# and /api/feeds/article-reader (status).
try:
    from article_reader import register_feed_finder_routes
    register_feed_finder_routes(app, 'wha')
except Exception as e:
    print(f"[App] Article Reader routes failed to register: {e}")

def fetch_newsapi(query, days=7, label=None, have=None):
    """NewsAPI through the gateway, in this file's dialect."""
    if _napi_fetch is None:
        return []
    return [{
        'title': a.get('title', ''),
        'url': a.get('url', ''),
        'source': (a.get('source') or {}).get('name', 'NewsAPI'),
        'published': a.get('publishedAt', ''),
        'content': (a.get('description') or '') + ' ' + (a.get('title') or ''),
        'feed_type': 'newsapi'
    } for a in _napi_fetch(query, days=days, page_size=30, label=label, have=have,
                           prefix='wha')]

# ========================================
# RSS FETCH
# ========================================

def fetch_rss(feed_url, max_items=15):
    import xml.etree.ElementTree as ET
    _t0 = time.time()
    _label = feed_url.split('/')[2] if '//' in feed_url else feed_url[:40]
    try:
        headers = {'User-Agent': ASIFAH_USER_AGENT}
        resp = requests.get(feed_url, headers=headers, timeout=(5, 15))
        if resp.status_code != 200:
            # v1.3.0 -- was a bare `return []`: a feed could 403 on every
            # scan forever and never appear anywhere.
            print(f'[WHA RSS] {_label}: HTTP {resp.status_code}')
            _rss_record(feed_url, _label, http_status=resp.status_code, t0=_t0)
            return []
        root = ET.fromstring(resp.content)
        items = root.findall('.//item')
        articles = []
        for item in items[:max_items]:
            title_el = item.find('title')
            link_el  = item.find('link')
            desc_el  = item.find('description')
            if title_el is None:
                continue
            articles.append({
                'title': title_el.text or '',
                'url': link_el.text if link_el is not None else '',
                'source': feed_url.split('/')[2],
                'published': '',
                # Dec 24 2026: the feed's own date, for the page article list
                # only (see _article_list). 'published' stays blank on purpose:
                # filling it would change the stale filter and the scoring.
                'feed_date': (item.findtext('pubDate') or '').strip(),
                'content': (desc_el.text or '') if desc_el is not None else '',
                'feed_type': 'rss'
            })
        _rss_record(feed_url, _label, items=len(articles), http_status=200, t0=_t0)
        return articles
    except Exception as e:
        print(f'[WHA RSS] Error {feed_url[:50]}: {str(e)[:60]}')
        _rss_record(feed_url, _label, error=e, t0=_t0)
        return []


SOCIAL_SOURCE_HINTS = ('reddit', 'r/', 'bluesky', 'bsky', 'telegram', 'social', 'mirror', 'lemmy')

REGIONAL_PRESSURE_TERMS = {
    'kinetic': {
        'weight': 2.0,
        'phrases': [
            'armed clash', 'shootout', 'ambush', 'massacre', 'airstrike',
            'drone strike', 'explosion', 'grenade', 'cartel attack',
            'gang offensive', 'border attack', 'state of siege',
            'enfrentamiento armado', 'ataque armado', 'masacre', 'emboscada',
            'explosion', 'ataque con drones', 'tiroteo',
            'confronto armado', 'ataque armado', 'massacre',
        ],
    },
    'governance': {
        'weight': 1.4,
        'phrases': [
            'state of emergency', 'martial law', 'curfew', 'constitutional crisis',
            'election annulled', 'military deployment', 'security forces deployed',
            'opposition leader arrested', 'protest crackdown',
            'estado de emergencia', 'toque de queda', 'crisis constitucional',
            'represion', 'lider opositor detenido', 'despliegue militar',
            'crise constitucional',
        ],
    },
    'economic': {
        'weight': 0.9,
        'phrases': [
            'fuel shortage', 'blackout', 'power outage', 'currency collapse',
            'port closure', 'canal disruption', 'food shortage',
            'mining blockade', 'oil production halted', 'sanctions',
            'apagones', 'escasez de combustible', 'escasez de alimentos',
            'bloqueo minero', 'sanciones', 'colapso de la moneda',
            'apagao', 'falta de combustivel', 'sancoes',
        ],
    },
}


def _regional_source_name(article):
    # v1.6.3: the real outlet behind an aggregator. Google News items all
    # carried source 'news.google.com', so 30 articles from 20 papers counted
    # as ONE source (the Argentina read showed "1 outlet").
    if _outlet_of is not None:
        try:
            return _outlet_of(article)
        except Exception:
            pass
    source = article.get('source', 'Unknown')
    if isinstance(source, dict):
        return source.get('name', 'Unknown')
    return str(source or 'Unknown')


def _is_social_source(source_name):
    source_lower = (source_name or '').lower()
    return any(hint in source_lower for hint in SOCIAL_SOURCE_HINTS)


def _regional_pressure_bonus(text):
    text_lower = (text or '').lower()
    labels = []
    bonus = 0.0
    for label, config in REGIONAL_PRESSURE_TERMS.items():
        if any(phrase.lower() in text_lower for phrase in config['phrases']):
            labels.append(label)
            bonus += config['weight']
    return min(bonus, 3.5), labels


def _article_recency_weight(article, days):
    raw_date = article.get('published') or article.get('publishedAt') or ''
    try:
        if raw_date:
            parsed = datetime.fromisoformat(str(raw_date).replace('Z', '+00:00'))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            age_hours = (datetime.now(timezone.utc) - parsed).total_seconds() / 3600
            return max(0.35, 1.0 - min(age_hours / max(days * 24, 1), 1.0) * 0.65)
    except Exception:
        pass
    return 0.65


# ========================================
# OSINT SCAN -- per country
# ========================================

try:
    import social_search   # Dec 22, 2026: Bluesky keyword search + Lemmy
    SOCIAL_SEARCH_AVAILABLE = True
except Exception as _e:   # never let a new source stop the backend booting
    social_search = None
    SOCIAL_SEARCH_AVAILABLE = False
    print(f"[Social Search] module unavailable: {_e}")


# Dec 22, 2026 -- keywords for Bluesky keyword search + Lemmy, per country.
# Country name plus capital (or a distinctive second term). Kept short on
# purpose: social_search searches only the first three.
SOCIAL_KEYWORDS = {
    'venezuela': ['Venezuela', 'Caracas', 'Maduro'],
    'cuba':      ['Cuba', 'Havana', 'Cuban'],
    'haiti':     ['Haiti', 'Port-au-Prince', 'Haitian'],
    'panama':    ['Panama', 'Panama Canal', 'Panamanian'],
    'colombia':  ['Colombia', 'Bogota', 'Colombian'],
    'mexico':    ['Mexico', 'Mexican', 'cartel'],
    'brazil':    ['Brazil', 'Brasilia', 'Brazilian'],
    'us':        ['United States', 'White House', 'Pentagon'],
    'chile':     ['Chile', 'Chilean', 'Santiago'],
    'peru':      ['Peru', 'Peruvian', 'Lima'],
    'argentina': ['Argentina', 'Buenos Aires', 'Milei'],
    'paraguay':  ['Paraguay', 'Asuncion', 'Paraguayan'],
    'honduras':  ['Honduras', 'Tegucigalpa', 'Honduran'],
    'el_salvador': ['El Salvador', 'Bukele', 'Salvadoran'],
    'nicaragua': ['Nicaragua', 'Managua', 'Nicaraguan'],
    'bolivia':   ['Bolivia', 'La Paz', 'Bolivian'],
    'canada':    ['Canada', 'Ottawa', 'Canadian'],
}


def social_keywords_for(country_id, config):
    """Explicit list first, then the country's own name."""
    return (config.get('social_keywords') or SOCIAL_KEYWORDS.get(country_id)
            or [config.get('name', country_id)])


# Dec 24 2026 -- the article list the stability pages print.
# The Brazil, Colombia and Haiti pages asked this backend for a list of articles
# that it never sent, so they always looked empty although the scan had read
# dozens. Chile, Peru, Paraguay and Mexico printed only the escalation hits, so
# a quiet week looked like a broken feed. This is a plain "what we read" list:
# it is built from articles the scan already has (no extra requests) and it
# plays no part in any score.
ARTICLE_LIST_NEWS = 25
ARTICLE_LIST_PER_OUTLET = 4
ARTICLE_LIST_MAX_AGE_DAYS = 10


def _article_list_date(article):
    if _parse_date is None:
        return None
    for key in ('published', 'publishedAt', 'feed_date'):
        parsed = _parse_date(article.get(key))
        if parsed:
            return parsed
    return None


def _article_list(articles, country_id, config, days=7):
    """News outlets only (no social posts), newest first, each story once, at
    most ARTICLE_LIST_PER_OUTLET from one outlet. Undated items go last and
    items with a readable date outside the window are left out."""
    def own_press(a):
        # A Google News search is not the country's own press: its items must
        # name the country, or "armed forces operation" anywhere would show.
        return a.get('feed_type') == 'rss' and 'news.google.com' not in str(a.get('url') or '')

    named, _, _ = pressure_index.relevant_articles(
        articles, _pi_country_rx(country_id, config), keep=own_press)
    now = datetime.now(timezone.utc)
    max_age = max(ARTICLE_LIST_MAX_AGE_DAYS, int(days)) * 86400
    rows = []
    for a in named:
        title = ' '.join(str(a.get('title') or '').split())
        url = str(a.get('url') or '').strip()
        if not title or not url.startswith(('http://', 'https://')):
            continue
        when = _article_list_date(a)
        if when and (now - when).total_seconds() > max_age:
            continue
        rows.append((when, title, url, a))
    # Stable sort: dated newest first, then undated in feed order.
    rows.sort(key=lambda r: (r[0] is None, -(r[0].timestamp() if r[0] else 0)))

    news, seen, per_outlet = [], set(), {}
    for when, title, url, a in rows:
        outlet = _regional_source_name(a)
        feed_type = str(a.get('feed_type') or a.get('source_type') or '')
        if is_social_item(a):
            continue
        story = title.lower()
        if 'news.google.com' in url:
            story = story.rsplit(' - ', 1)[0]   # drop Google's " - Outlet" suffix
        story = story[:90]
        if story in seen or len(news) >= ARTICLE_LIST_NEWS or per_outlet.get(outlet, 0) >= ARTICLE_LIST_PER_OUTLET:
            continue
        seen.add(story)
        per_outlet[outlet] = per_outlet.get(outlet, 0) + 1
        news.append({
            'title': title[:200],
            'url': url,
            'source': outlet,
            'published': when.isoformat() if when else '',
            'feed_type': feed_type,
        })
    return news


def scan_country(country_id, days=7):
    config = COUNTRY_CONFIG.get(country_id)
    if not config:
        return None

    print(f'[WHA Scan] Scanning {country_id} ({days}d)...')
    all_articles = []

    # v2.1: Reset GDELT circuit at start — give it a fresh chance per country
    _reset_gdelt_circuit()

    # GDELT English
    gdelt_count = 0
    for query in config['gdelt_queries_en']:
        articles = fetch_gdelt(query, days=days, language='eng')
        all_articles.extend(articles)
        gdelt_count += len(articles)
        time.sleep(0.5)

    # GDELT Spanish
    for query in config.get('gdelt_queries_es', []):
        articles = fetch_gdelt(query, days=days, language='spa')
        all_articles.extend(articles)
        gdelt_count += len(articles)
        time.sleep(0.5)

    # GDELT Portuguese (v1.10.0: Brazil)
    for query in config.get('gdelt_queries_pt', []):
        articles = fetch_gdelt(query, days=days, language='por')
        all_articles.extend(articles)
        gdelt_count += len(articles)
        time.sleep(0.5)

    # NewsAPI
    newsapi_count = 0
    for query in config['newsapi_queries']:
        articles = fetch_newsapi(query, days=days)
        all_articles.extend(articles)
        newsapi_count += len(articles)
        time.sleep(0.3)

    # RSS feeds (moved ahead of Brave, Dec 18 2026: RSS counts toward the fallback test)
    rss_count = 0
    for feed_url in config['rss_feeds']:
        articles = fetch_rss(feed_url)
        all_articles.extend(articles)
        rss_count += len(articles)
        time.sleep(0.5)

    # v2.2: Brave Search fallback — fires only when GDELT+NewsAPI+RSS are ALL thin
    brave_count = 0
    if (gdelt_count + newsapi_count + rss_count) < 10 and BRAVE_API_KEY:
        print(f'[WHA Scan] {country_id}: GDELT+NewsAPI+RSS returned {gdelt_count + newsapi_count + rss_count} -- triggering Brave fallback')
        # English queries: reuse first 2 newsapi queries (already country-tuned)
        for query in config['newsapi_queries'][:2]:
            articles = fetch_brave_news(query, count=20, freshness='pw',
                                         search_lang='en', country='us')
            all_articles.extend(articles)
            brave_count += len(articles)
            time.sleep(1.1)  # Brave free tier: 1 req/sec strict
        # Spanish queries: reuse first 2 gdelt_queries_es (already in target language)
        # Critical for Cuba/Mexico/Venezuela/Colombia — captures regional dissident
        # and state media that don't show up in English search.
        spanish_queries = config.get('gdelt_queries_es', [])[:2]
        for query in spanish_queries:
            # Bias country to country_id for regional source weighting; fall back to 'us' if unsupported.
            # v1.2.0 fix: map full WHA country_id names to Brave 2-letter codes.
            brave_country_map = {
                'mexico':    'mx',
                'venezuela': 'ALL',   # Brave has no 've' -> HTTP 422
                'colombia':  'ALL',   # no 'co'
                'chile':     'cl',
                'peru':      'ALL',   # no 'pe'
                'brazil':    'br',
                'cuba':      'us',  # Brave's CU coverage is too limited; US bias surfaces miami/dissident press
            }
            brave_country = brave_country_map.get(country_id, 'us')
            articles = fetch_brave_news(query, count=15, freshness='pw',
                                         search_lang='es', country=brave_country)
            all_articles.extend(articles)
            brave_count += len(articles)
            time.sleep(1.1)
        # Portuguese queries for Brazil (when applicable)
        if country_id == 'brazil':
            for query in config.get('gdelt_queries_pt', [])[:2]:  # v1.10.0: Portuguese words for the Portuguese search
                articles = fetch_brave_news(query, count=15, freshness='pw',
                                             search_lang='pt', country='br')
                all_articles.extend(articles)
                brave_count += len(articles)
                time.sleep(1.1)


    # ── Social search: Bluesky keyword search + Lemmy (Dec 22, 2026) ──
    # The open replacement for Reddit, same module as the Middle East backend.
    social_count = 0
    if SOCIAL_SEARCH_AVAILABLE:
        try:
            ss_articles = social_search.search_commentary(
                country_id, social_keywords_for(country_id, config), days)
            all_articles.extend(ss_articles)
            social_count = len(ss_articles)
        except Exception as e:
            print(f'[WHA Scan] {country_id}: social search FAILED: {str(e)[:100]}')

    print(f'[WHA Scan] {country_id} sources: '
          f'GDELT={gdelt_count} · NewsAPI={newsapi_count} · '
          f'Brave={brave_count} · RSS={rss_count}')

    # Deduplicate by URL
    seen_urls = set()
    unique_articles = []
    for a in all_articles:
        url = a.get('url', '')
        if url and url not in seen_urls:
            seen_urls.add(url)
            unique_articles.append(a)

    # v1.6.3: drop stale items (>10 days, readable dates only). The Argentina
    # sweep was scoring the July AMIA anniversary coverage in November.
    stale_dropped = 0
    if _drop_stale is not None:
        try:
            unique_articles, stale_dropped = _drop_stale(unique_articles)
        except Exception as _e:
            print(f'[WHA Scan] stale filter skipped: {str(_e)[:80]}')

    print(f'[WHA Scan] {country_id}: {len(unique_articles)} unique articles ({stale_dropped} stale dropped)')

    # Dec 23 2026 (shared Pressure Index): only articles about this country.
    # The country's own press feeds (feed_type 'rss') count by origin; wide
    # lanes (GDELT, NewsAPI, Brave, social) must name the country in English.
    _offered = len(unique_articles)
    unique_articles, _off_topic, _repeats = pressure_index.relevant_articles(
        unique_articles, _pi_country_rx(country_id, config),
        keep=lambda a: a.get('feed_type') == 'rss')
    print(f'[WHA Scan] {country_id} Pressure Index: {len(unique_articles)} of {_offered} articles counted '
          f'({_off_topic} off-topic, {_repeats} repeats)')

    # ---- Scoring ----
    base = config['base_conflict_pct']
    score_delta = 0.0
    signals_found = []
    escalation_hits = []
    stability_hits  = []
    pressure_hits = []

    for article in unique_articles:
        text = (
            (article.get('title') or '') + ' ' +
            (article.get('content') or '')
        ).lower()
        source_name = _regional_source_name(article)
        source_weight = 0.55 if _is_social_source(source_name) else 1.0
        recency_weight = _article_recency_weight(article, days)
        pressure_bonus, pressure_labels = _regional_pressure_bonus(text)

        # Escalation keywords
        for kw in config['keywords_escalation']:
            if kw.lower() in text:
                contribution = (1.5 + pressure_bonus) * source_weight * recency_weight
                escalation_hits.append({
                    'keyword': kw,
                    'title': article.get('title', '')[:120],
                    'url': article.get('url', ''),
                    'source': source_name,
                    'published': article.get('published', ''),
                    'feed_type': article.get('feed_type', ''),
                    'pressure_signals': pressure_labels,
                    'contribution': round(contribution, 2),
                })
                score_delta += contribution
                break
        else:
            if pressure_bonus:
                contribution = pressure_bonus * 0.65 * source_weight * recency_weight
                pressure_hits.append({
                    'title': article.get('title', '')[:120],
                    'url': article.get('url', ''),
                    'source': source_name,
                    'published': article.get('published', ''),
                    'pressure_signals': pressure_labels,
                    'contribution': round(contribution, 2),
                })
                score_delta += contribution

        # Stability keywords
        for kw in config['keywords_stability']:
            if kw.lower() in text:
                contribution = -0.9 * recency_weight
                stability_hits.append({
                    'keyword': kw,
                    'title': article.get('title', '')[:120],
                    'url': article.get('url', ''),
                    'source': source_name,
                    'contribution': round(contribution, 2),
                })
                score_delta += contribution
                break

    unique_sources = len(set(_regional_source_name(a) for a in unique_articles))
    social_signal_count = sum(
        1 for hit in escalation_hits + pressure_hits
        if _is_social_source(hit.get('source', ''))
    )
    non_social_signal_count = len(escalation_hits + pressure_hits) - social_signal_count
    source_diversity_bonus = min(3.5, max(0, unique_sources - 4) * 0.25)
    social_corroboration_bonus = (
        min(2.5, social_signal_count * 0.25)
        if social_signal_count and non_social_signal_count >= 2 else 0.0
    )
    raw_points = float(base) + score_delta + source_diversity_bonus + social_corroboration_bonus

    # ---- Pressure Index: military vector boost ----
    # Dec 23 2026 (shared Pressure Index): the boost joins the raw points and
    # the total bends toward 95 (it used to stack on top, up to 99).
    pressure_boost, pressure_details = _wha_pressure_boost(country_id)
    score = float(pressure_index.finalize(raw_points, {'military': pressure_boost}))
    if pressure_boost > 0:
        print(f'[WHA Scan] {country_id} pressure boost: raw {raw_points:.1f} + {pressure_boost} -> {score:.0f}')

    # Conflict level label
    if score >= 75:
        level = 'surge'
        level_label = config['labels']['surge']
    elif score >= 55:
        level = 'high'
        level_label = config['labels']['high']
    elif score >= 35:
        level = 'medium'
        level_label = config['labels']['medium']
    else:
        level = 'low'
        level_label = config['labels']['low']

    # Article list for the stability pages (display only, never scored)
    try:
        article_list = _article_list(unique_articles, country_id, config, days)
    except Exception as e:   # a list must never cost the country its scan
        print(f'[WHA Scan] {country_id} article list skipped: {type(e).__name__}: {str(e)[:100]}')
        article_list = []
    print(f'[WHA Scan] {country_id} article list: {len(article_list)} for the page')

    # Top signals for frontend
    top_signals = sorted(escalation_hits, key=lambda x: x.get('published', ''), reverse=True)[:10]

    return {
        'success': True,
        'country': country_id,
        'country_name': config['name'],
        'flag': config['flag'],
        'conflict_probability': score,
        'level': level,
        'level_label': level_label,
        'context': config['context'],
        'articles_scanned': len(unique_articles),
        'escalation_signals': len(escalation_hits),
        'stability_signals': len(stability_hits),
        'pressure_signals': len(pressure_hits),
        'pressure_index': pressure_details,
        'scoring_breakdown': {
            'base_conflict_pct': base,
            'article_signal_delta': round(score_delta, 2),
            'source_diversity_bonus': round(source_diversity_bonus, 2),
            'social_corroboration_bonus': round(social_corroboration_bonus, 2),
            'unique_sources': unique_sources,
            'social_signal_count': social_signal_count,
            'non_social_signal_count': non_social_signal_count,
        },
        'top_signals': top_signals,
        'articles': article_list,
        'pressure_only_signals': sorted(
            pressure_hits, key=lambda x: x.get('published', ''), reverse=True
        )[:8],
        'days_analyzed': days,
        'days': days,
        'last_updated': datetime.now(timezone.utc).isoformat(),
        'cached': False,
        'version': VERSION
    }


# ========================================
# BACKGROUND REFRESH
# ========================================

_scan_locks = {c: threading.Lock() for c in WHA_COUNTRIES}
_scan_running = {c: False for c in WHA_COUNTRIES}
_SCAN_LAST = {}   # v1.6.8: country -> last background result (this instance)

REFRESH_CHECK_SECONDS = 30 * 60          # how often the loop looks for due countries
REFRESH_DUE_SECONDS   = CACHE_TTL_HOURS * 3600   # 12h: a stored 7-day read older than this is due
SCAN_LOCK_SECONDS     = 15 * 60          # one country's scan, across workers/instances


def _threat_key(country_id, days=7):
    """Dec 23 2026 -- the 7-day read (the one every card shows) keeps its old key;
    the 1/2/30-day buttons store under their own key so a visitor's 24h scan can
    no longer replace the stored 7-day read."""
    return f'wha:threat:{country_id}' if int(days) == 7 else f'wha:threat:{country_id}:{int(days)}d'


def _stored_scan_age(country_id, days=7):
    """(seconds since the stored read was saved, stored read) -- (None, x) if none."""
    cached = cache_get(_threat_key(country_id, days))
    if not isinstance(cached, dict) or not cached.get('cached_at'):
        return None, cached
    try:
        at = datetime.fromisoformat(str(cached['cached_at']).replace('Z', '+00:00'))
        if at.tzinfo is None:
            at = at.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - at).total_seconds(), cached
    except Exception:
        return None, cached


def _background_scan_country(country_id, days=7):
    """7-day background scan. Dec 23 2026: takes a Redis lock per country first,
    so two gunicorn workers (or an old and a new instance during a deploy) never
    scan the same country at the same time."""
    if _scan_running.get(country_id):
        print(f'[WHA Background] {country_id} scan already running, skipping')
        return
    if not upstash_lock(f'refresh_lock:wha:threat:{country_id}', SCAN_LOCK_SECONDS):
        print(f'[WHA Background] {country_id} locked by another worker, skipping')
        return
    with _scan_locks[country_id]:
        _scan_running[country_id] = True
    try:
        result = scan_country(country_id, days=days)
        if result:
            cache_set(_threat_key(country_id, days), result)
            print(f'[WHA Background] {country_id} cached OK')
        _SCAN_LAST[country_id] = {'at': datetime.now(timezone.utc).isoformat(),
                                  'ok': bool(result), 'note': '' if result else 'scan returned nothing'}
    except Exception as e:
        _SCAN_LAST[country_id] = {'at': datetime.now(timezone.utc).isoformat(),
                                  'ok': False, 'note': f'{type(e).__name__}: {str(e)[:160]}'}
        print(f'[WHA Background] {country_id} error: {e}')
    finally:
        with _scan_locks[country_id]:
            _scan_running[country_id] = False


def _refresh_pass():
    """One pass: scan each country whose stored 7-day read is missing or 12h+ old.
    Returns (scanned, still_fresh) lists."""
    scanned, fresh = [], []
    for country_id in WHA_COUNTRIES:
        try:
            age, _stored = _stored_scan_age(country_id, 7)
            if age is not None and age < REFRESH_DUE_SECONDS:
                fresh.append(country_id)
                continue
            print(f"[WHA Background] {country_id} due (stored read "
                  f"{'missing' if age is None else f'{age/3600:.1f}h old'})")
            _background_scan_country(country_id, 7)   # takes the lock itself
            scanned.append(country_id)
            time.sleep(5)  # spacing for GDELT / Brave rate limits
        except Exception as e:
            print(f'[WHA Background] {country_id} refresh error: {e}')
    return scanned, fresh


def _start_background_refresh():
    """Dec 23 2026 -- twice a day PER COUNTRY, not once per deploy.
    Before: every boot waited 90s and rescanned all 15 countries, then slept 12h,
    in each gunicorn worker. Now the loop wakes every 30 minutes and scans only
    the countries whose stored 7-day read is 12h old (or missing)."""
    def _loop():
        print('[WHA Background] Boot delay 90s before first check...')
        time.sleep(90)
        while True:
            try:
                scanned, fresh = _refresh_pass()
                if scanned:
                    print(f'[WHA Background] scanned {len(scanned)} due: {", ".join(scanned)}; '
                          f'{len(fresh)} still fresh')
            except Exception as e:
                print(f'[WHA Background] Loop error: {e}')
            time.sleep(REFRESH_CHECK_SECONDS)

    t = threading.Thread(target=_loop, daemon=True)
    t.start()
    print('[WHA Background] Refresh thread started (checks every 30 min, rescans reads 12h+ old)')


# ========================================
# FLASK ENDPOINTS
# ========================================

# Register WHA Commodity Proxy FIRST (before Peru tracker registers — Peru's
# scan loop will call /api/wha/commodity-fingerprint/peru on first run, and
# we want the proxy endpoint to exist before that happens).
if WHA_COMMODITY_PROXY_AVAILABLE:
    register_wha_commodity_proxy(app)

# Register Jawboning Proxy endpoints (POST /api/wha/jawboning/detect,
# GET /api/wha/jawboning/debug).
# WIRED Jul 26 2026. jawboning_proxy_wha was imported and JAWBONING_PROXY_AVAILABLE
# was set, but register_jawboning_proxy(app) was never called -- so neither route
# existed. NOTE the nuance: WHA trackers call detect_jawboning_via_proxy() as a
# DIRECT function import, so detection itself did not depend on this. What was
# missing is the DIAGNOSTIC: detect_jawboning_via_proxy() returns {} on any ME
# failure, and callers treat {} as "no signatures fired" -- so a broken ME
# round-trip looks identical to a clean scan that found nothing. /debug is the
# only way to tell those apart.
if JAWBONING_PROXY_AVAILABLE:
    register_jawboning_proxy(app)

# Register Cuba rhetoric tracker endpoints
# (/api/rhetoric/cuba, /summary, /history)
if CUBA_RHETORIC_AVAILABLE:
    register_cuba_rhetoric_endpoints(app)

# Register Peru rhetoric tracker endpoints
# (/api/rhetoric/peru, /api/rhetoric/peru/debug)
if PERU_RHETORIC_AVAILABLE:
    register_peru_rhetoric_endpoints(app)

# Register Chile rhetoric tracker endpoints
# (/api/rhetoric/chile, /api/rhetoric/chile/debug)
if CHILE_RHETORIC_AVAILABLE:
    register_chile_rhetoric_endpoints(app)

# Register US Rhetoric tracker endpoints
# (/api/rhetoric/us, /api/rhetoric/us/debug)
# 9 actors across 3 layers; cross-theater fingerprint reads from all 23 theaters.
if US_RHETORIC_AVAILABLE:
    register_us_rhetoric_endpoints(app)

# Register Venezuela Rhetoric tracker endpoints
# (/api/rhetoric/venezuela, /summary, /history, /refresh)
# 16 actors / 6 vectors. Contract-native L5 gate with ceasefire-aware kinetic axis
# (US-VZ détente suppresses kinetic L5 when active). Reads commodity pressure.
if VENEZUELA_RHETORIC_AVAILABLE:
    register_venezuela_rhetoric_endpoints(app)

# Venezuela humanitarian sensor (/api/venezuela/humanitarian, /health).
# Registration also starts its own 12h background refresh thread.
if VENEZUELA_HUMANITARIAN_AVAILABLE:
    register_venezuela_humanitarian_endpoints(app)

# Venezuela financial pulse (IBC / USD-VES / Brent -- Jul 2026)
try:
    from venezuela_financial_pulse import register_venezuela_financial_pulse_endpoints
    register_venezuela_financial_pulse_endpoints(app)
    print('[WHA Backend] Venezuela financial pulse loaded')
except Exception as _e:
    print(f'[WHA Backend] WARNING: venezuela_financial_pulse unavailable ({_e})')

# Butterfly Proxy (May 16, 2026) — fetches cross-theater signal bundle
# from ME backend's /api/butterfly/read/<consumer> endpoint. Caches 1h
# locally. US tracker calls this; future Cuba/Mexico/Venezuela trackers
# will too.
try:
    from butterfly_proxy_wha import register_butterfly_proxy
    register_butterfly_proxy(app)
    print('[WHA Backend] ✅ Butterfly proxy endpoints registered')
except Exception as e:
    import traceback
    print(f'[WHA Backend] ⚠️ Butterfly proxy unavailable — {type(e).__name__}: {e}')
    traceback.print_exc()

# Register US Economic Indicators endpoints
# (/api/economic-indicators-us, /api/economic-indicators-us/debug)
if ECON_INDICATORS_US_AVAILABLE:
    register_economic_indicators_endpoints(app)

# Register US Government Composition endpoints
# (/api/us-government, /api/us-government/debug)
if US_GOV_COMP_AVAILABLE:
    register_government_composition_endpoints(app)

# Register US Stability Index endpoints
# (/api/us-stability, /api/us-stability/history,
#  /api/us-stability/dimension/<id>, /api/us-stability/debug)
# Reads economic indicators, government composition, military fingerprint.
# Writes stability:us:fingerprint + stability:us:summary for GPI.
if US_STABILITY_AVAILABLE:
    register_us_stability_endpoints(app)

# The Federal Reserve line for the US page (Dec 28 2026). Information only: no level, no score.
try:
    from central_bank_lines import register_central_bank_lines
    register_central_bank_lines(app, ['united_states'])
except Exception as e:
    print(f'[WHA Backend] WARNING: Central bank line unavailable ({e})')

# Register Mexico Financial Pulse endpoints
# (/api/mexico/stability, /api/mexico/stability/debug)
if MEXICO_STABILITY_AVAILABLE:
    register_mexico_stability_endpoints(app)

# Register WHA Regional BLUF endpoints
# (/api/rhetoric/wha/bluf, /api/rhetoric/wha/bluf/debug)
# Reads from rhetoric:cuba:latest, rhetoric:peru:latest, rhetoric:chile:latest, and future tracker caches.
# Synthesizes top_signals[] for downstream Global Pressure Index consumption.
if WHA_BLUF_AVAILABLE:
    register_wha_bluf_routes(app)

# Nov 3 2026 -- Market Watch: six Western Hemisphere financial pulses
# (/api/wha/market/<argentina|brazil|chile|colombia|peru|canada>, /debug/wha-market)
try:
    from wha_market_quotes import register_wha_market_endpoints
    register_wha_market_endpoints(app, force_gate=_public_force_allowed)
except Exception as _wmq_err:
    print(f'[WHA Backend] WARNING: WHA market quotes unavailable ({_wmq_err})')

# v1.6.4 (Nov 4 2026): Hizballah Latin America shared module -- Tri-Border Area
# (Paraguay / Argentina / Brazil) + Venezuela's Margarita node. Free sources only.
try:
    from hizballah_latam import register_hizballah_latam_endpoints
    register_hizballah_latam_endpoints(app, force_gate=_public_force_allowed)
except Exception as _hl_err:
    print(f'[WHA Backend] WARNING: Hizballah LatAm module unavailable ({_hl_err})')

# v1.6.5 (Nov 4 2026): Mexico + Argentina rhetoric trackers on the shared engine
# (wha_rhetoric_engine.py). /api/rhetoric/mexico and /api/rhetoric/argentina (+/debug).
# ?refresh=true is gated to one forced scan per 15 minutes.
try:
    from rhetoric_tracker_mexico import register_mexico_rhetoric_endpoints
    register_mexico_rhetoric_endpoints(app, force_gate=_public_force_allowed)
except Exception as _mxr_err:
    print(f'[WHA Backend] WARNING: Mexico rhetoric tracker unavailable ({_mxr_err})')
try:
    from rhetoric_tracker_argentina import register_argentina_rhetoric_endpoints
    register_argentina_rhetoric_endpoints(app, force_gate=_public_force_allowed)
except Exception as _arr_err:
    print(f'[WHA Backend] WARNING: Argentina rhetoric tracker unavailable ({_arr_err})')
# v1.6.6 (Nov 4 2026): Canada + Paraguay rhetoric trackers (shared engine).
try:
    from rhetoric_tracker_canada import register_canada_rhetoric_endpoints
    register_canada_rhetoric_endpoints(app, force_gate=_public_force_allowed)
except Exception as _car_err:
    print(f'[WHA Backend] WARNING: Canada rhetoric tracker unavailable ({_car_err})')
try:
    from rhetoric_tracker_paraguay import register_paraguay_rhetoric_endpoints
    register_paraguay_rhetoric_endpoints(app, force_gate=_public_force_allowed)
except Exception as _pyr_err:
    print(f'[WHA Backend] WARNING: Paraguay rhetoric tracker unavailable ({_pyr_err})')
# v1.6.7 (Nov 4 2026): polar gateways (Arctic = Suez backup; Antarctic = Panama backup).
# /api/wha/polar-gateways[/<arctic|antarctic>]; feeds the WHA BLUF via gateway:* keys.
try:
    from polar_gateways import register_polar_gateway_endpoints
    register_polar_gateway_endpoints(app, force_gate=_public_force_allowed)
except Exception as _pg_err:
    print(f'[WHA Backend] WARNING: polar gateways unavailable ({_pg_err})')
# v1.6.9 (Dec 6 2026): Panama. The canal watch reads the ACP's Gatun Lake data, draft/transit
# notices and the PortWatch ship counts the ME backend stores; the rhetoric tracker runs on the
# shared engine. /api/wha/panama/canal and /api/rhetoric/panama (+/debug).
try:
    from panama_canal_watch import register_panama_canal_endpoints
    register_panama_canal_endpoints(app, force_gate=_public_force_allowed)
except Exception as _pcw_err:
    print(f'[WHA Backend] WARNING: Panama canal watch unavailable ({_pcw_err})')
try:
    from rhetoric_tracker_panama import register_panama_rhetoric_endpoints
    register_panama_rhetoric_endpoints(app, force_gate=_public_force_allowed)
except Exception as _par_err:
    print(f'[WHA Backend] WARNING: Panama rhetoric tracker unavailable ({_par_err})')
# v1.7.1 (Dec 21 2026): Bolivia rhetoric tracker on the shared engine, with China, Russia and US
# spokes (lithium contracts, Rosatom, the US reset). /api/rhetoric/bolivia (+/debug). One scan
# every 12 hours, like Panama.
try:
    from rhetoric_tracker_bolivia import register_bolivia_rhetoric_endpoints
    register_bolivia_rhetoric_endpoints(app, force_gate=_public_force_allowed)
except Exception as _bor_err:
    print(f'[WHA Backend] WARNING: Bolivia rhetoric tracker unavailable ({_bor_err})')
# v1.7.2 (Dec 21 2026): the shared migration watch (US border encounters by citizenship, read at most
# once a day from the open CBP-based dataset; /api/wha/migration[/<country>]) and the Honduras
# rhetoric tracker, the first tracker to plug it in. One Honduras scan every 12 hours.
try:
    from wha_migration_watch import register_migration_endpoints
    register_migration_endpoints(app, force_gate=_public_force_allowed)
except Exception as _mig_err:
    print(f'[WHA Backend] WARNING: migration watch unavailable ({_mig_err})')
try:
    from rhetoric_tracker_honduras import register_honduras_rhetoric_endpoints
    register_honduras_rhetoric_endpoints(app, force_gate=_public_force_allowed)
except Exception as _hnr_err:
    print(f'[WHA Backend] WARNING: Honduras rhetoric tracker unavailable ({_hnr_err})')
# v1.8.0 (Dec 26 2026): Haiti and El Salvador on the shared engine. Haiti rests at L4 (haiti_hold.py).
# One scan each every 12 hours, the first about 10 and 11 minutes after a start.
try:
    from rhetoric_tracker_haiti import register_haiti_rhetoric_endpoints
    register_haiti_rhetoric_endpoints(app, force_gate=_public_force_allowed)
except Exception as _htr_err:
    print(f'[WHA Backend] WARNING: Haiti rhetoric tracker unavailable ({_htr_err})')
try:
    from rhetoric_tracker_el_salvador import register_el_salvador_rhetoric_endpoints
    register_el_salvador_rhetoric_endpoints(app, force_gate=_public_force_allowed)
except Exception as _svr_err:
    print(f'[WHA Backend] WARNING: El Salvador rhetoric tracker unavailable ({_svr_err})')
# v1.9.0 (Dec 26 2026): Colombia on the shared engine. It rests at L3 while the war goes on (colombia_hold.py).
# One scan every 12 hours, the first about 12 minutes after a start.
try:
    from rhetoric_tracker_colombia import register_colombia_rhetoric_endpoints
    register_colombia_rhetoric_endpoints(app, force_gate=_public_force_allowed)
except Exception as _cor_err:
    print(f'[WHA Backend] WARNING: Colombia rhetoric tracker unavailable ({_cor_err})')
# v1.10.0 (Dec 26 2026): Brazil on the shared engine. It rests at L2 while the extra US tariffs are in force
# (brazil_hold.py). One scan every 12 hours, the first about 14 minutes after a start.
try:
    from rhetoric_tracker_brazil import register_brazil_rhetoric_endpoints
    register_brazil_rhetoric_endpoints(app, force_gate=_public_force_allowed)
except Exception as _brr_err:
    print(f'[WHA Backend] WARNING: Brazil rhetoric tracker unavailable ({_brr_err})')
# v1.11.0 (Jan 1 2027): Nicaragua on the shared engine. It rests at L2 (nicaragua_hold.py).
# One scan every 12 hours, the first about 16 minutes after a start.
try:
    from rhetoric_tracker_nicaragua import register_nicaragua_rhetoric_endpoints
    register_nicaragua_rhetoric_endpoints(app, force_gate=_public_force_allowed)
except Exception as _nir_err:
    print(f'[WHA Backend] WARNING: Nicaragua rhetoric tracker unavailable ({_nir_err})')
# v1.7.3 (Dec 21 2026): shared hazard watch for WHA stability pages (stats only): USGS
# earthquakes by bounding box, GDACS alerts naming the country, ReliefWeb v2 reports once
# RELIEFWEB_APPNAME is set. One cycle every 12 hours, skipped when the stored read is fresh.
try:
    from wha_hazard_watch import register_hazard_endpoints
    register_hazard_endpoints(app)
except Exception as _hz_err:
    print(f'[WHA Backend] WARNING: hazard watch unavailable ({_hz_err})')
# v1.7.4 (Dec 23 2026): WHA actor matrix -- a reader over the stored tracker payloads (Redis only,
# cached 15 min, no scans). /api/wha/actor-matrix (+ ?actor=<card id>, + /debug).
try:
    from wha_actor_matrix import register_wha_actor_matrix
    register_wha_actor_matrix(app)
except Exception as _amx_err:
    print(f'[WHA Backend] WARNING: actor matrix unavailable ({_amx_err})')


@app.route('/health', methods=['GET'])
def health():
    return jsonify({
        'status': 'ok',
        'service': 'asifah-wha-backend',
        'version': VERSION,
        'countries': WHA_COUNTRIES,
        'military_available': MILITARY_AVAILABLE,
        'cuba_rhetoric_available': CUBA_RHETORIC_AVAILABLE,
        'peru_rhetoric_available': PERU_RHETORIC_AVAILABLE,
        'chile_rhetoric_available': CHILE_RHETORIC_AVAILABLE,
        'wha_bluf_available': WHA_BLUF_AVAILABLE,
        'wha_commodity_proxy_available': WHA_COMMODITY_PROXY_AVAILABLE,
        'redis_configured': bool(UPSTASH_REDIS_URL and UPSTASH_REDIS_TOKEN),
        'newsapi_configured': bool(_napi_fetch and os.environ.get('NEWSAPI_GATEWAY_KEY')),
        # v1.3.0 -- gateways and feed health
        'gateways': {'gdelt': _GDELT_GATEWAY, 'brave': _BRAVE_GATEWAY,
                     'feed_health': _FEED_HEALTH},
        'feeds': get_feed_health_report(),
        'brave_budget': (_gw_brave_stats() if _gw_brave_stats else
                         {'note': 'brave_gateway not installed -- '
                                  'spend is uncapped and unattributed'}),
        'timestamp': datetime.now(timezone.utc).isoformat()
    })


@app.route('/api/debug/redis-keys', methods=['GET'])
def api_debug_redis_keys():
    """
    Redis introspection endpoint — diagnostic ONLY, not for production traffic.

    Usage:
      /api/debug/redis-keys                   → lists all keys (capped at 100)
      /api/debug/redis-keys?pattern=fingerprint:*  → filter by pattern
      /api/debug/redis-keys?pattern=jawboning:*    → see jawboning keys
      /api/debug/redis-keys?pattern=rhetoric:*     → rhetoric snapshots
      /api/debug/redis-keys?pattern=*&values=true  → include values (slow!)

    Returns:
      { redis_configured, pattern, keys: [...], total_count, sample_values: {...} }
    """
    import urllib.parse

    # --- ADMIN GATE (Jul 27 2026, cross-repo review P0-03) --------------
    # This route enumerates Redis keys and can return raw sample VALUES,
    # behind permissive CORS. Unauthenticated, that is a disclosure surface.
    # Fails CLOSED: if DEBUG_TOKEN is unset on the service, the route 404s
    # as though it does not exist. With DEBUG_TOKEN set, append
    # &token=<your token> to every call.
    _expected = os.environ.get('DEBUG_TOKEN', '')
    if not _expected or request.args.get('token', '') != _expected:
        return jsonify({'error': 'Not found'}), 404
    # -------------------------------------------------------------------

    pattern = request.args.get('pattern', '*')
    include_values = request.args.get('values', 'false').lower() == 'true'
    max_keys = int(request.args.get('max', '100'))

    out = {
        'redis_configured': bool(UPSTASH_REDIS_URL and UPSTASH_REDIS_TOKEN),
        'pattern': pattern,
        'keys': [],
        'total_count': 0,
        'sample_values': {},
        'timestamp': datetime.now(timezone.utc).isoformat(),
    }
    if not out['redis_configured']:
        out['error'] = 'Redis env vars not configured on this backend.'
        return jsonify(out), 503

    # Upstash REST SCAN — using cursor=0, paginating up to max_keys
    try:
        url = f"{UPSTASH_REDIS_URL}/scan/0/match/{urllib.parse.quote(pattern)}/count/{max_keys}"
        resp = requests.get(
            url,
            headers={'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}'},
            timeout=8,
        )
        if resp.status_code != 200:
            out['error'] = f'Redis SCAN HTTP {resp.status_code}: {resp.text[:200]}'
            return jsonify(out), 502
        data = resp.json()
        # Upstash SCAN returns: {"result": ["cursor", ["key1","key2",...]]}
        result = data.get('result', [])
        if isinstance(result, list) and len(result) >= 2:
            keys = result[1] if isinstance(result[1], list) else []
        else:
            keys = []
        out['keys'] = sorted(keys)
        out['total_count'] = len(keys)
        out['note'] = (f'Scan capped at {max_keys}. Some keys may exist beyond this cap. '
                       f'Use ?max=200 (etc.) to expand.')

        # Optionally fetch values for the first N keys
        if include_values and keys:
            sample_keys = keys[:10]   # never sample more than 10 to keep response small
            for k in sample_keys:
                try:
                    vurl = f"{UPSTASH_REDIS_URL}/get/{urllib.parse.quote(k, safe='')}"
                    vresp = requests.get(
                        vurl,
                        headers={'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}'},
                        timeout=4,
                    )
                    if vresp.status_code == 200:
                        vdata = vresp.json()
                        out['sample_values'][k] = vdata.get('result')
                except Exception as e:
                    out['sample_values'][k] = f'<error: {str(e)[:100]}>'

        return jsonify(out), 200
    except Exception as e:
        out['error'] = f'{type(e).__name__}: {str(e)[:200]}'
        return jsonify(out), 500


@app.route('/api/wha/threat/<country_id>', methods=['GET', 'OPTIONS'])
def api_wha_threat(country_id):
    if request.method == 'OPTIONS':
        return '', 200

    if country_id not in WHA_COUNTRIES:
        return jsonify({'success': False, 'error': f'Unknown country: {country_id}'}), 404

    try:
        days = int(request.args.get('days', 7))
    except (TypeError, ValueError):
        days = 7
    if days < 1 or days > 30:
        days = 7
    want_force = request.args.get('force', 'false').lower() == 'true'
    # Dec 23 2026: the gate is per country AND per window. Keyed by path only, a
    # 7-day scan refused the 24h/48h/30d buttons for 15 minutes and the card
    # silently showed the old read as if it were fresh.
    force = want_force and _public_force_allowed(f"{request.path}/{days}d")
    cache_key = _threat_key(country_id, days)

    if not force:
        # Page loads (and refused rescans) read the stored read for this window.
        # Dec 23 2026: a stale read no longer starts a scan -- the background
        # loop refreshes every country twice a day.
        cached = cache_get(cache_key)
        if cached:
            cached['cached'] = True
            cached['stale'] = not is_cache_fresh(cached, max_hours=CACHE_TTL_HOURS)
            cached.setdefault('days', cached.get('days_analyzed', days))
            cached['force_refused'] = want_force
            return jsonify(news_only(cached, PUBLIC_LISTS))

        # Nothing stored. Only the 7-day read gets one background scan (locked).
        if days == 7:
            threading.Thread(target=_background_scan_country,
                             args=(country_id, 7), daemon=True).start()
        return jsonify({'success': True, 'country': country_id, 'days': days,
                        'conflict_probability': None, 'awaiting_scan': True,
                        'force_refused': want_force,
                        'last_updated': None, 'cached_at': None,
                        'message': ('No stored scan yet -- background scan queued.' if days == 7
                                    else 'No stored scan for this window yet.')})

    # Force (Scan OSINT button) -- run scan now, store under this window's key
    result = scan_country(country_id, days=days)
    if result:
        cache_set(cache_key, result)
        result['days'] = days
        result['force_refused'] = False
        return jsonify(news_only(result, PUBLIC_LISTS))

    return jsonify({'success': False, 'error': 'Scan failed', 'country': country_id, 'days': days}), 500


@app.route('/api/wha/stability/<country_id>', methods=['GET', 'OPTIONS'])
def api_wha_stability(country_id):
    """Lightweight stability summary card -- reads from threat cache."""
    if request.method == 'OPTIONS':
        return '', 200

    if country_id not in WHA_COUNTRIES:
        return jsonify({'success': False, 'error': f'Unknown country: {country_id}'}), 404

    force = (request.args.get('force', 'false').lower() == 'true' and _public_force_allowed(request.path))
    cache_key = f'wha:threat:{country_id}'

    cached = cache_get(cache_key)

    if cached and not force:
        config = COUNTRY_CONFIG.get(country_id, {})
        return jsonify({
            'success': True,
            'country': country_id,
            'country_name': cached.get('country_name', country_id),
            'flag': cached.get('flag', ''),
            'conflict_probability': cached.get('conflict_probability', config.get('base_conflict_pct', 50)),
            'level': cached.get('level', 'medium'),
            'level_label': cached.get('level_label', ''),
            'context': cached.get('context', config.get('context', '')),
            'articles_scanned': cached.get('articles_scanned', 0),
            'last_updated': cached.get('last_updated', ''),
            'cached': True,
            'version': VERSION
        })

    # No cache yet -- return baseline from config
    config = COUNTRY_CONFIG.get(country_id, {})
    base = config.get('base_conflict_pct', 50)
    if base >= 75:
        level, label = 'surge', config.get('labels', {}).get('surge', 'Crisis')
    elif base >= 55:
        level, label = 'high', config.get('labels', {}).get('high', 'High')
    elif base >= 35:
        level, label = 'medium', config.get('labels', {}).get('medium', 'Elevated')
    else:
        level, label = 'low', config.get('labels', {}).get('low', 'Stable')

    return jsonify({
        'success': True,
        'country': country_id,
        'country_name': config.get('name', country_id),
        'flag': config.get('flag', ''),
        # v1.6.8: no made-up % for an unscanned card (was the hand-set base).
        'conflict_probability': None,
        'awaiting_scan': True,
        'level': None,
        'level_label': 'Awaiting first scan',
        'context': config.get('context', ''),
        'articles_scanned': 0,
        'last_updated': None,
        'cached': False,
        'scan_pending': True,
        'message': 'Initial scan in progress. Data will populate within 2-3 minutes.',
        'version': VERSION
    })


@app.route('/api/wha/cache-status', methods=['GET'])
def api_wha_cache_status():
    """v1.6.8 -- every card: stored? how old? last background result (this instance)."""
    now = datetime.now(timezone.utc)
    rows = {}
    for cid in WHA_COUNTRIES:
        cached = cache_get(f'wha:threat:{cid}')
        row = {'cached': bool(cached), 'refresh_every_h': 12, 'check_every_min': 30,
               'scan_running': bool(_scan_running.get(cid)),
               'last_background_try': _SCAN_LAST.get(cid)}
        if cached:
            try:
                row['age_hours'] = round((now - datetime.fromisoformat(cached.get('cached_at'))).total_seconds() / 3600, 1)
            except Exception:
                row['age_hours'] = 'unknown'
            row['probability'] = cached.get('conflict_probability')
        rows[cid] = row
    return jsonify({'success': True, 'version': VERSION,
                    'timestamp': now.isoformat(), 'targets': rows})


@app.route('/api/wha/countries', methods=['GET'])
def api_wha_countries():
    """Return summary of all WHA countries -- used by the WHA index page."""
    summaries = []
    for country_id in WHA_COUNTRIES:
        config = COUNTRY_CONFIG.get(country_id, {})
        cached = cache_get(f'wha:threat:{country_id}')
        base   = config.get('base_conflict_pct', 50)
        if cached:
            conflict_pct = cached.get('conflict_probability', base)
            level        = cached.get('level', 'medium')
            level_label  = cached.get('level_label', '')
            last_updated = cached.get('last_updated', '')
            cached_at    = cached.get('cached_at')
        else:
            # v1.6.8: no stored scan -> say so. The old fallback showed the
            # hand-set base_conflict_pct as if it had been read.
            conflict_pct = None
            level        = None
            level_label  = 'Awaiting first scan'
            last_updated = None
            cached_at    = None
            # Only a country with NO stored read starts a scan, and only one
            # (the Redis lock inside _background_scan_country, 15 min).
            threading.Thread(target=_background_scan_country,
                             args=(country_id, 7), daemon=True).start()

        summaries.append({
            'country': country_id,
            'country_name': config.get('name', country_id),
            'flag': config.get('flag', ''),
            'conflict_probability': conflict_pct,
            'level': level,
            'level_label': level_label,
            'last_updated': last_updated,
            'cached_at': cached_at,
            'days': 7,
            'cached': bool(cached)
        })

    summaries.sort(key=lambda x: (x['conflict_probability'] if x['conflict_probability'] is not None else -1), reverse=True)

    return jsonify({
        'success': True,
        'countries': summaries,
        'count': len(summaries),
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'version': VERSION
    })


# ========================================
# MILITARY POSTURE PROXY (v1.1.0 — April 2026)
# ========================================
# WHA backend doesn't scan military posture itself — that's ME's job.
# These endpoints proxy requests to ME backend, which has military_tracker.py
# installed and runs the periodic scans. Benefits:
#   - Single source of truth for military_tracker.py (lives on ME only)
#   - Local 10-min cache layer reduces cross-backend traffic
#   - Safe-default fallback when ME unreachable (frontend stays functional)
MILITARY_PROXY_TIMEOUT = 10  # seconds for per-target requests
MILITARY_PROXY_FULL_TIMEOUT = 60  # seconds for full scan requests
MILITARY_PROXY_CACHE_TTL = 600  # cache ME responses locally for 10 min
_military_proxy_cache = {}  # {target: (timestamp, data)}


def _military_proxy_safe_default(error_msg=None):
    """Safe-default response when ME is unreachable — keeps frontend from breaking."""
    resp = {
        'alert_level': 'normal',
        'alert_label': 'Normal',
        'alert_color': 'green',
        'military_bonus': 0,
        'show_banner': False,
        'banner_text': '',
        'top_signals': [],
    }
    if error_msg:
        resp['_proxy_error'] = error_msg
    return resp


@app.route('/api/military-posture', methods=['GET', 'OPTIONS'])
def api_military_posture():
    """Proxy: forward full posture scan request to ME backend."""
    if request.method == 'OPTIONS':
        return '', 200
    try:
        params = dict(request.args)
        resp = requests.get(
            f'{ME_BACKEND}/api/military-posture',
            params=params,
            timeout=(5, MILITARY_PROXY_FULL_TIMEOUT)
        )
        return app.response_class(
            response=resp.content,
            status=resp.status_code,
            mimetype='application/json'
        )
    except Exception as e:
        print(f"[Military Proxy] Full scan error: {str(e)[:100]}")
        return jsonify({'success': False, 'error': str(e)[:200]}), 503


@app.route('/api/military-posture/<target>', methods=['GET', 'OPTIONS'])
def api_military_posture_target(target):
    """
    Proxy: forward per-target military posture requests to ME backend.
    WHA caches ME's response briefly to reduce cross-backend traffic.
    """
    if request.method == 'OPTIONS':
        return '', 200

    # Check local proxy cache
    now = time.time()
    cached = _military_proxy_cache.get(target)
    if cached and (now - cached[0] < MILITARY_PROXY_CACHE_TTL):
        resp = dict(cached[1])
        resp['_proxy_cache'] = True
        resp['_proxy_cache_age_s'] = int(now - cached[0])
        return jsonify(resp)

    # Fetch from ME backend
    try:
        me_url = f'{ME_BACKEND}/api/military-posture/{target}'
        r = requests.get(me_url, timeout=MILITARY_PROXY_TIMEOUT)
        if r.status_code != 200:
            print(f"[Military Proxy] {target}: ME returned HTTP {r.status_code}")
            return jsonify(_military_proxy_safe_default(f'ME backend returned {r.status_code}')), 200
        data = r.json()
        _military_proxy_cache[target] = (now, data)
        data['_proxy_cache'] = False
        return jsonify(data)
    except requests.exceptions.Timeout:
        print(f"[Military Proxy] {target}: ME backend timeout")
        return jsonify(_military_proxy_safe_default('ME backend timeout')), 200
    except Exception as e:
        print(f"[Military Proxy] {target}: {str(e)[:100]}")
        return jsonify(_military_proxy_safe_default(str(e)[:100])), 200


print('[WHA Backend] ✅ Military tracker proxy endpoints registered (v1.1.0 with cache + fallback)')


# ========================================
# TRAVEL ADVISORY ENDPOINT
# ========================================

# Dec 24 2026: read by travel_advisories.py -- one background read a day of
# State's whole list, saved in Redis. No page view ever calls State, and no
# level is typed in here. To add a country, add its key to this list.
TRAVEL_ADVISORY_TARGETS = [
    'venezuela', 'cuba', 'haiti', 'panama', 'colombia', 'mexico', 'brazil', 'chile',
    'peru', 'argentina', 'paraguay', 'canada', 'honduras', 'bolivia', 'el_salvador', 'nicaragua',
]

try:
    from travel_advisories import register_travel_advisories
    register_travel_advisories(app, '/api/wha/travel-advisories', TRAVEL_ADVISORY_TARGETS, _public_force_allowed)
except Exception as e:
    print(f"[Travel Advisories] not registered: {e}")

# ========================================
# APP STARTUP
# ========================================

_start_background_refresh()


# Start Cuba rhetoric tracker background refresh (12h cycle, 90s boot delay)
if CUBA_RHETORIC_AVAILABLE:
    start_cuba_rhetoric_refresh()

# Start US Rhetoric tracker background refresh (12h cycle, 90s boot delay)
# Reads cross-theater fingerprints from all 23 trackers. Writes fingerprint:us:current
# that every other tracker reads back for cross-theater awareness.
if US_RHETORIC_AVAILABLE:
    start_us_rhetoric_refresh()

# Start Venezuela Rhetoric tracker background refresh (12h cycle, 90s boot delay)
# Reads US/CU/IR/RU/CN fingerprints + pulls commodity pressure for oil/gold/wheat.
# Writes fingerprint:venezuela:current with canonical schema (diplomatic_active +
# ceasefire_level + diplomatic_modifier so US tracker reads back the détente state).
if VENEZUELA_RHETORIC_AVAILABLE:
    start_venezuela_rhetoric_refresh()

# Start US Stability periodic scanner (12h cycle, 90s boot delay)
# Pulls fresh economic indicators, government composition, all keyword dimensions,
# and military fingerprint reads. Writes composite score + 30-day history.
if US_STABILITY_AVAILABLE:
    start_us_stability_scanner()

# Start the NYSE twice-daily scheduler (7am + 7pm ET, 120s boot delay).
# WIRED Jul 26 2026. start_nyse_scheduler() was DEFINED in us_stability.py but
# never called, so the thread never ran, us:nyse:latest was never populated, and
# Market Watch rendered no US card. The cache carries a 14h TTL, so without this
# the card also goes blank ~14h after any manual ?refresh=true&nyse=true.
if US_STABILITY_AVAILABLE:
    start_nyse_scheduler()


# ── Airspace Watch (shared module, Nov 1 2026) ─────────────────────────
# Replaces the old FAA NOTAM code (dead: none -- WHA had no airspace sensor before). Same file on all five
# backends; this backend sees only its own regions.
try:
    from airspace_watch import register_airspace_endpoints
    # v1.6.0: legacy_route='/api/notams' -- the landing page has always called this
    # path, and nothing served it (404). Airspace Watch now answers it.
    register_airspace_endpoints(app, 'wha', legacy_route='/api/notams')
except Exception as _e:
    print(f"[WHA] ⚠️ Airspace Watch unavailable: {_e}")


# ── Flight Watch (shared module, Nov 1 2026) ───────────────────────────
# Live airline suspensions / cancellations / declared end dates / resumptions from
# Google News, leader-only every 6 h. Same file on all five backends; this backend
# sees only its own destinations. Requests only ever read the Redis cache.
try:
    from flight_watch import register_flight_endpoints
    register_flight_endpoints(app, 'wha', legacy_routes=['/flight-cancellations', '/api/wha/flights'])
except Exception as _e:
    print(f"[WHA] ⚠️ Flight Watch unavailable: {_e}")


@app.route('/api/social-search-status', methods=['GET'])
def social_search_status():
    """Bluesky keyword search + Lemmy: what was read, per source and target."""
    from reddit_status import health_block as _rhb
    return jsonify({
        'reddit': _rhb(),
        'social_search': (social_search.get_status() if SOCIAL_SEARCH_AVAILABLE
                          else {'state': 'module_unavailable'}),
    })

if __name__ == '__main__':
    app.run(debug=False, host='0.0.0.0', port=5000)
