"""
wha_rhetoric_engine.py -- Asifah Analytics -- SHARED MODULE (WHA backend)
v1.1.0 -- Dec 6 2026  (v1.0.1 Nov 4 2026 night; v1.0.0 Nov 4 2026 evening)

v1.1.0 THE NEW PLUMBING (via wha_discipline.py)
  * VOICE-OF: Russian, Chinese and Iranian state media are listed in a
    voice_of_lane, weight 0, never scored, never an outlet.
  * HISTORY: a story naming 2024 or earlier cannot fire a warning trigger of
    severity 3+ (an anniversary is not an attack).
  * RIPPLES: CONFIG['ripples'] = {actor: {country, region, continent, globe,
    questions}} -> ripple_map / ripples_lit (actors at high or above).
  * UNASKED: CONFIG['unasked_question'] -> payload unasked_question, the
    standing question the plain-language voice sharpens each week.

ONE ENGINE, MANY COUNTRIES
The Chile and Peru trackers are ~1,600 lines each, and ~1,300 of those lines
are the same machinery: fetch, filter, classify, score, grade, write, serve.
Every fix had to be typed twice. This module is that machinery, once. A new
country tracker is now a CONFIG (actors, feeds, red lines, plain-language
meanings, So What rules) plus one register() call.

First consumers: rhetoric_tracker_mexico.py and rhetoric_tracker_argentina.py.
Chile / Peru / Cuba / Venezuela / US keep their own files for now (no reason to
touch working trackers in the same release).

PLATFORM RULINGS THIS ENCODES (via evidence_gate)
  * A keyword is not a war. Volume alone tops out at 'elevated' (L2).
  * L3+ needs 2+ separate OUTLETS reporting the event as fact.
  * One outlet = "approaching" (L2 at most). Hedged / social = rumour lane.
  * Items older than 10 days are dropped.
  * L5 only from kinetic ladders: these trackers cap at L4.
  * Absence-honest: no articles is "unread", never "calm".

OUTPUT CONTRACT (what the page, the WHA BLUF and the GPI read)
  rhetoric:<slug>:latest   full payload (13h TTL)
  rhetoric:<slug>:lastgood same payload (7 days) -- BLUF cold-start fallback
  rhetoric:<slug>:history  canonical snapshots (theatre_level, theatre_score,
                           scanned_at, red_lines_count + vector levels)
  spoke:<hub>:<slug>       for spoke_wheel_reader (30h TTL)
  payload fields: theatre_level (int 0-4), theatre_label, top_signals[]
  (int level + level_name + pressure_type + meaning), top_indicator,
  executive_summary, so_what[], red_lines[] (status BREACHED / APPROACHING /
  RUMOUR / WATCHING), green_lines[], vectors_meta[], actor_order[],
  actor_summaries{}, vector_levels{}, evidence_rules{}.

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

import os
import re
import json
import time
import threading
import unicodedata
from datetime import datetime, timezone, timedelta
from urllib.parse import quote_plus

import requests

import act_watch
try:
    import direct_feeds                 # Dec 27 2026: outlets' own feeds, read only when Google refuses a search
except Exception:
    direct_feeds = None

__version__ = '1.6.0'   # Jan 1 2027: a light line can stay dark until an event of its own (actor option 'dark_until_event', Nicaragua: Honduras and Venezuela) | 1.5.0 Dec 26 2026 (f): Portuguese GDELT searches, and a hold can also set the highest level of the week (config 'hold' returns 'cap', Brazil: brazil_hold.py) | 1.4.2 Dec 26 2026 (e): a red line can wait for the hold's own trigger (Haiti: a force that leaves is not a vacuum) | 1.4.1 Dec 26 2026 (d): a country with a held level (Haiti, Colombia) no longer reads "not a crisis" in a week with no new event | 1.4.0 Dec 26 2026 (c): a country's options for a line can be a function of the week's articles (Colombia: a US strike with Bogota's approval is support), and Colombia's armed groups use hub_spokes.py | 1.3.1 Dec 26 2026 (b): an actor can ask that a story names the country itself (requires_home) | 1.3.0 Dec 26 2026: a country can carry a held level (config 'hold', Haiti: haiti_hold.py), a tripwire can be a pattern as well as a phrase, French GDELT searches, and three more hubs use hub_spokes.py | Dec 23 2026: a spoke's evidence must name BOTH sides (hub and home country); with none, the spoke reports no evidence and the wheel shows it quiet | 1.1.2 Dec 21 2026: spoke lines name the reporting behind them (headline + outlet, or tripwire + outlets) and carry up to 3 evidence items | 1.1.1 Dec 6 2026 (b): optional 4th item on a Google query = edition code (Chinese-language search for Panama) | 1.1.0 Dec 6 2026: voice-of lane, historical-year guard, ripple chains, unasked question (wha_discipline) | v1.0.2 Nov 11 2026: the theatre read names what happened instead of 'X reads level N this cycle' | v1.0.1 Nov 4 2026 night: no duplicate So What when an event bullet already covers its vector

try:
    import feedparser
    FEEDPARSER_AVAILABLE = True
except ImportError:
    FEEDPARSER_AVAILABLE = False

try:
    from evidence_gate import (TripwireLedger, drop_stale, outlet_of, is_hedged,
                               MAX_ARTICLE_AGE_DAYS)
    EVIDENCE_GATE_AVAILABLE = True
except ImportError:                                   # pragma: no cover
    EVIDENCE_GATE_AVAILABLE = False
    MAX_ARTICLE_AGE_DAYS = 10
    def drop_stale(a, max_age_days=10): return list(a), 0
    def outlet_of(a): return str(a.get('source') or 'unknown').lower()
    def is_hedged(t): return False
    class TripwireLedger:
        def __init__(self): self._h = {}
        def add(self, tw, a, text=None): self._h.setdefault(tw, set()).add(outlet_of(a))
        def ids(self): return list(self._h)
        def result(self, tw):
            o = sorted(self._h.get(tw, ()))
            return {'grade': 'corroborated' if len(o) >= 2 else ('single_source' if o else 'none'),
                    'grade_text': '', 'outlets': o, 'rumint_outlets': [], 'items': []}

try:
    from wha_discipline import (split_voice, voice_lane, historical, lit_ripples, RIPPLE_LABELS,
                                __version__ as DISCIPLINE_VERSION)
    DISCIPLINE_AVAILABLE = True
except ImportError:                                   # pragma: no cover
    DISCIPLINE_AVAILABLE = False
    DISCIPLINE_VERSION = None
    def split_voice(a): return list(a), []
    def voice_lane(items): return {'label': 'Voice of', 'items': [], 'note': 'wha_discipline not installed'}
    def historical(t): return False
    def lit_ripples(r, a, lit_level=3): return []
    RIPPLE_LABELS = {}

try:
    from gdelt_gateway import gdelt_fetch as _gw_fetch
    _GDELT_GATEWAY = True
except ImportError:
    _GDELT_GATEWAY = False

UPSTASH_REDIS_URL = os.environ.get('UPSTASH_REDIS_URL')
UPSTASH_REDIS_TOKEN = os.environ.get('UPSTASH_REDIS_TOKEN')
NEWSAPI_KEY = os.environ.get('NEWSAPI_KEY')
BRAVE_API_KEY = os.environ.get('BRAVE_API_KEY')

CACHE_TTL_HOURS = 13
LASTGOOD_TTL_HOURS = 24 * 7
SCAN_INTERVAL_HOURS = 12
SPOKE_TTL_HOURS = 30
FORCE_GAP_SECONDS = 15 * 60

LEVEL_NAMES = ['low', 'normal', 'elevated', 'high', 'surge']
LEVEL_INT = {n: i for i, n in enumerate(LEVEL_NAMES)}
ESCALATORY = {'elevated', 'high', 'surge'}
PRIORITY_BY_LEVEL = {0: 2, 1: 4, 2: 7, 3: 10, 4: 12}
WHA_LABEL = {0: 'Monitoring', 1: 'Rhetoric', 2: 'Warning', 3: 'Direct Threat',
             4: 'Imminent Crisis', 5: 'Active Crisis'}
_ISO = {'eng': 'en', 'spa': 'es', 'fra': 'fr', 'por': 'pt'}   # GDELT's language names to ours
UA = 'Mozilla/5.0 (compatible; AsifahAnalytics-WHA/rhetoric-engine-%s; +https://asifahanalytics.com)' % __version__


# ════════════════════════════════════════════════════════════════════
# TEXT HELPERS
# ════════════════════════════════════════════════════════════════════
def fold(text):
    """Lower-case and strip accents: 'excepción' == 'excepcion'."""
    return ''.join(c for c in unicodedata.normalize('NFKD', text or '')
                   if not unicodedata.combining(c)).lower()


def lower_first(label):
    """'The UN-backed force' -> 'the UN-backed force'; 'US troops' stays."""
    return label if label[1:2].isupper() else label[:1].lower() + label[1:]


_RX = {}


def has_phrase(text, phrase):
    """Whole-word match on folded text ('kast' never matches 'broadcast')."""
    rx = _RX.get(phrase)
    if rx is None:
        rx = re.compile(r'(?<![a-z0-9])' + re.escape(fold(phrase)) + r'(?![a-z0-9])')
        _RX[phrase] = rx
    return bool(rx.search(text))


def has_any(text, patterns):
    """True when the folded text holds one of the phrases, or matches one of the
    compiled patterns (written for folded text: no accents, lower case)."""
    return any(p.search(text) if hasattr(p, 'search') else has_phrase(text, p) for p in patterns)


def article_text(a):
    """Title + description, folded. The source name is deliberately excluded."""
    return fold(' '.join(str(a.get(k) or '') for k in ('title', 'description', 'snippet')))


def level_max(levels):
    return max(levels, key=lambda lv: LEVEL_INT.get(lv, 0), default='low')


def volume_level(score, baseline):
    ratio = score / max(1, baseline)
    if ratio >= 2.5:
        return 'surge'
    if ratio >= 1.7:
        return 'high'
    if ratio >= 1.1:
        return 'elevated'
    if ratio >= 0.4:
        return 'normal'
    return 'low'


# ════════════════════════════════════════════════════════════════════
# REDIS
# ════════════════════════════════════════════════════════════════════
def redis_get(key):
    if not (UPSTASH_REDIS_URL and UPSTASH_REDIS_TOKEN):
        return None
    try:
        r = requests.get(f'{UPSTASH_REDIS_URL}/get/{key}',
                         headers={'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}'}, timeout=5)
        raw = r.json().get('result')
        return json.loads(raw) if raw else None
    except Exception:
        return None


def redis_set(key, value, ttl_hours=CACHE_TTL_HOURS):
    if not (UPSTASH_REDIS_URL and UPSTASH_REDIS_TOKEN):
        return False
    try:
        r = requests.post(f'{UPSTASH_REDIS_URL}/setex/{key}/{int(ttl_hours * 3600)}',
                          headers={'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}'},
                          data=json.dumps(value, default=str), timeout=8)
        return r.status_code == 200
    except Exception:
        return False


def redis_lpush_trim(key, value, max_len=336):
    if not (UPSTASH_REDIS_URL and UPSTASH_REDIS_TOKEN):
        return False
    try:
        h = {'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}'}
        r = requests.post(f'{UPSTASH_REDIS_URL}/lpush/{key}', headers=h,
                          data=json.dumps(value, default=str), timeout=8)
        if r.status_code != 200:
            return False
        requests.post(f'{UPSTASH_REDIS_URL}/ltrim/{key}/0/{max_len - 1}', headers=h, timeout=8)
        return True
    except Exception:
        return False


# ════════════════════════════════════════════════════════════════════
# v1.2.0 Dec 23 2026 -- A SPOKE'S EVIDENCE NAMES BOTH SIDES
# ════════════════════════════════════════════════════════════════════
# Rachel: lit spokes are always backed by real sourcing. The US-Honduras
# card listed La Prensa stories about Russia and Cuba, Clint Eastwood and
# Israel: they mentioned Trump, so the US actor took them, but none was
# about Honduras. Iran-Paraguay lit on a medical-school story. A spoke now
# counts and quotes only articles whose title or summary names the hub AND
# the home country. The country's own page is unchanged.
HOME_WORDS = {
    'argentina': ('argentina', 'argentino', 'argentinos', 'argentinas', 'argentine', 'buenos aires', 'casa rosada'),
    'bolivia':   ('bolivia', 'boliviano', 'boliviana', 'bolivianos', 'bolivianas', 'bolivian', 'la paz'),
    'brazil':    ('brazil', 'brazilian', 'brazilians', 'brasil', 'brasileiro', 'brasileira', 'brasileiros', 'brasileiras', 'lula', 'brasilia', 'planalto', 'itamaraty', 'embraer'),
    'canada':    ('canada', 'canadian', 'canadians', 'canadien', 'canadienne', 'ottawa'),
    'colombia':  ('colombia', 'colombian', 'colombians', 'colombiano', 'colombiana', 'colombianos', 'colombianas', 'bogota'),
    'el_salvador': ('el salvador', 'salvadoran', 'salvadorans', 'salvadoreno', 'salvadorena', 'salvadorenos', 'bukele', 'san salvador'),
    'haiti':     ('haiti', 'haitian', 'haitians', 'haitiano', 'haitiana', 'haitianos', 'haitien', 'haitienne', 'haitiens', 'port-au-prince', 'puerto principe'),
    'nicaragua': ('nicaragua', 'nicaraguense', 'nicaraguenses', 'nicaraguan', 'nicaraguans', 'managua', 'daniel ortega', 'rosario murillo', 'ortega-murillo', 'ortega y murillo'),
    'honduras':  ('honduras', 'hondureno', 'hondurena', 'hondurenos', 'hondurenas', 'honduran', 'tegucigalpa'),
    'mexico':    ('mexico', 'mexican', 'mexicans', 'mexicano', 'mexicana', 'mexicanos', 'cdmx'),
    'panama':    ('panama', 'panameno', 'panamena', 'panamenos', 'panamanian'),
    'paraguay':  ('paraguay', 'paraguayo', 'paraguaya', 'paraguayos', 'paraguayan', 'asuncion', 'ciudad del este'),
}
HUB_WORDS = {
    'us':     ('estados unidos', 'eeuu', 'ee.uu.', 'united states', 'u.s.', 'washington', 'trump', 'rubio',
               'pentagon', 'pentagono', 'casa blanca', 'white house', 'southcom', 'comando sur',
               'estadounidense', 'estadounidenses', 'american', 'americans', 'etats-unis', 'eua', 'norte-americano', 'norte-americana'),
    'china':  ('china', 'chino', 'china', 'chinos', 'chinese', 'beijing', 'pekin', 'xi jinping', 'taiwan', 'taipei', 'pequim', 'chines', 'chinesa', 'chineses', 'chinesas'),
    'russia': ('rusia', 'russia', 'ruso', 'rusa', 'rusos', 'russian', 'moscu', 'moscow', 'kremlin', 'putin'),
    'iran':   ('iran', 'irani', 'iranian', 'iranies', 'teheran', 'tehran', 'hezbollah', 'hizbollah',
               'hizballah', 'hezbola', 'hizbola'),
    'israel': ('israel', 'israeli', 'israelies', 'israelis', 'netanyahu', 'tel aviv', 'jerusalen', 'jerusalem'),
    'el_salvador': ('el salvador', 'salvadoran', 'salvadoreno', 'salvadorenos', 'salvadorena', 'bukele'),
    'dominican_republic': ('dominican republic', 'republica dominicana', 'dominican', 'dominicano', 'dominicana', 'santo domingo',
                           'abinader', 'republique dominicaine'),
    'haiti_gangs': ('gang', 'gangs', 'viv ansanm', 'pandillas', 'bandas', 'bandits', '400 mawozo', 'gran grif', 'barbecue'),
    'colombia_groups': ('eln', 'disidencias', 'disidentes', 'dissidents', 'clan del golfo', 'farc', 'guerrilla', 'guerrillas', 'mordisco'),
}
# Hubs whose line hub_spokes.py reads from every article that names both sides.
SHARED_LINE_HUBS = ('china', 'el_salvador', 'dominican_republic', 'haiti_gangs', 'colombia_groups')


def article_names_pair(text, hub_words, home_words):
    """True when folded text names the hub and the home country."""
    return (any(has_phrase(text, w) for w in hub_words)
            and any(has_phrase(text, w) for w in home_words))


# ════════════════════════════════════════════════════════════════════
# THE TRACKER
# ════════════════════════════════════════════════════════════════════
class CountryRhetoricTracker:
    """A config-driven rhetoric tracker. See rhetoric_tracker_mexico.py for a
    fully commented config."""

    def __init__(self, cfg):
        self.c = cfg
        self.slug = cfg['slug']
        self.name = cfg['name']
        self.version = cfg.get('version', '1.0.0')
        self.tag = '[%s Rhetoric]' % self.name
        self.cache_key = 'rhetoric:%s:latest' % self.slug
        self.lastgood_key = 'rhetoric:%s:lastgood' % self.slug
        self.history_key = 'rhetoric:%s:history' % self.slug
        self.actors = cfg['actors']
        self.vectors = cfg['vectors']
        # v1.2.0: words that mark an article as about this country / this hub
        self.home_words = tuple(cfg.get('home_words') or HOME_WORDS.get(self.slug) or (self.slug, fold(self.name)))
        self.spoke_hub = {actor: hub for hub, actor, _r, _w in cfg.get('spokes', [])}
        # Dec 23 2026: these three lines had slipped below hub_words()'s return,
        # so no tracker built on this engine had a scan lock and every
        # background scan failed ("no attribute '_scan_lock'").
        self._last_forced = [0.0]
        self._lock = threading.Lock()
        self._scan_lock = threading.Lock()

    def hub_words(self, hub, actor):
        """The hub's words: the actor's own gate plus the shared list."""
        own = tuple((self.actors.get(actor) or {}).get('requires_any') or ())
        return own + tuple(HUB_WORDS.get(hub, (hub,)))

    # ── logging ─────────────────────────────────────────────────────
    def log(self, msg):
        print('%s %s' % (self.tag, msg))

    # ── fetch ───────────────────────────────────────────────────────
    def fetch_rss(self):
        out = []
        if not FEEDPARSER_AVAILABLE:
            return out
        for fid, f in self.c.get('rss_feeds', {}).items():
            try:
                resp = requests.get(f['url'], headers={'User-Agent': UA}, timeout=12)
                parsed = feedparser.parse(resp.content)
                for e in parsed.entries[:f.get('max', 40)]:
                    out.append({'title': (e.get('title') or '')[:300],
                                'description': re.sub(r'<[^>]+>', ' ', e.get('summary') or '')[:500],
                                'url': e.get('link', ''), 'source': f['name'],
                                'language': f.get('language', 'es'),
                                'published': e.get('published') or e.get('updated') or '',
                                'feed_type': 'rss'})
            except Exception as ex:
                self.log('RSS error (%s): %s' % (fid, str(ex)[:100]))
        return out

    def fetch_google(self):
        """Google News search RSS -- free, keyless, multilingual. The <source>
        element names the real outlet, which evidence_gate counts."""
        out = []
        if not FEEDPARSER_AVAILABLE:
            return out
        for gq in self.c.get('google_queries', []):
            q, hl, gl = gq[:3]
            # v1.1.1: an optional 4th item is Google's own edition code (e.g. 'HK:zh-Hant' for
            # Chinese, which the hl/gl guess gets wrong). Three-item queries work as before.
            ceid = gq[3] if len(gq) > 3 else '%s:%s' % (gl, hl.split('-')[0] if hl.startswith('en') else hl)
            url = ('https://news.google.com/rss/search?q=%s+when:7d&hl=%s&gl=%s&ceid=%s'
                   % (quote_plus(q), hl, gl, ceid))
            try:
                resp = requests.get(url, headers={'User-Agent': UA}, timeout=12)
                parsed = feedparser.parse(resp.content)
                for e in parsed.entries[:25]:
                    src = (e.get('source') or {}).get('title') if isinstance(e.get('source'), dict) else None
                    title = e.get('title') or ''
                    if not src and ' - ' in title:
                        title, src = title.rsplit(' - ', 1)
                    elif src and title.endswith(' - ' + src):
                        title = title[:-(len(src) + 3)]
                    out.append({'title': title[:300], 'url': e.get('link', ''),
                                'source': src or 'Google News', 'language': hl[:2],
                                'published': e.get('published', ''), 'feed_type': 'google_news'})
            except Exception as ex:
                self.log('Google News error (%s): %s' % (q, str(ex)[:100]))
            time.sleep(0.4)
        return out

    def fetch_gdelt(self, days=7):
        out = []
        for lang, key in (('eng', 'gdelt_en'), ('spa', 'gdelt_es'), ('fra', 'gdelt_fr'), ('por', 'gdelt_pt')):
            for q in self.c.get(key, []):
                try:
                    if _GDELT_GATEWAY:
                        raw = _gw_fetch(q, language=lang, timespan='%dd' % days, maxrecords=40,
                                        label='%s/%s' % (self.slug, lang))
                        out.extend({'title': (a.get('title') or '')[:300], 'url': a.get('url', ''),
                                    'source': a.get('source') or 'GDELT', 'language': _ISO.get(lang, lang[:2]),
                                    'published': a.get('published', ''), 'feed_type': 'gdelt'} for a in raw)
                    else:
                        r = requests.get('https://api.gdeltproject.org/api/v2/doc/doc',
                                         params={'query': q, 'mode': 'ArtList', 'format': 'json',
                                                 'maxrecords': 40, 'timespan': '%dd' % days,
                                                 'sourcelang': lang}, timeout=(5, 15))
                        if r.status_code == 200:
                            out.extend({'title': (a.get('title') or '')[:300], 'url': a.get('url', ''),
                                        'source': a.get('domain', 'GDELT'), 'language': _ISO.get(lang, lang[:2]),
                                        'published': a.get('seendate', ''), 'feed_type': 'gdelt'}
                                       for a in r.json().get('articles', []))
                except Exception:
                    pass
                time.sleep(0.5)
        return out

    def fetch_newsapi(self, days=7):
        if not NEWSAPI_KEY:
            return []
        out = []
        frm = (datetime.now(timezone.utc) - timedelta(days=days)).strftime('%Y-%m-%d')
        for q in self.c.get('newsapi_queries', []):
            try:
                r = requests.get('https://newsapi.org/v2/everything',
                                 params={'q': q, 'from': frm, 'sortBy': 'relevancy', 'pageSize': 40,
                                         'apiKey': NEWSAPI_KEY}, timeout=10)
                if r.status_code == 200:
                    out.extend({'title': (a.get('title') or '')[:300],
                                'description': (a.get('description') or '')[:500],
                                'url': a.get('url', ''),
                                'source': (a.get('source') or {}).get('name', 'NewsAPI'),
                                'language': 'en', 'published': a.get('publishedAt', ''),
                                'feed_type': 'newsapi'} for a in r.json().get('articles', []))
            except Exception:
                pass
            time.sleep(0.3)
        return out

    def fetch_brave(self, weak):
        """Fallback only, when the other sources came back thin."""
        if not BRAVE_API_KEY or not weak:
            return []
        out = []
        try:
            from brave_gateway import brave_fetch as _gw_brave
            for q in self.c.get('brave_queries', []):
                out.extend({'title': (a.get('title') or '')[:300], 'url': a.get('url', ''),
                            'source': (a.get('source') or {}).get('name', 'Brave'),
                            'language': 'en', 'published': a.get('published') or '',
                            'feed_type': 'brave'}
                           for a in (_gw_brave(q, count=20, freshness='pw',
                                               label='wha/%s_rhetoric' % self.slug) or []))
            return out
        except ImportError:
            pass
        for q in self.c.get('brave_queries', []):
            try:
                r = requests.get('https://api.search.brave.com/res/v1/news/search',
                                 params={'q': q, 'count': 20, 'freshness': 'pw'},
                                 headers={'X-Subscription-Token': BRAVE_API_KEY}, timeout=8)
                if r.status_code == 200:
                    out.extend({'title': (a.get('title') or '')[:300], 'url': a.get('url', ''),
                                'source': (a.get('meta_url') or {}).get('hostname', 'Brave'),
                                'language': 'en', 'published': a.get('page_age') or '',
                                'feed_type': 'brave'} for a in r.json().get('results', []))
            except Exception:
                pass
            time.sleep(0.5)
        return out

    def fetch_social(self, days=7):
        """Optional social lane (Bluesky). evidence_gate puts social items in
        the rumour lane: they can never confirm an event on their own."""
        target = self.c.get('bluesky_target')
        if not target:
            return []
        try:
            from bluesky_signals_wha import fetch_bluesky_for_target
            items = fetch_bluesky_for_target(target, days=days) or []
            for it in items:
                it['feed_type'] = 'bluesky'
                if isinstance(it.get('source'), dict):
                    it['source'] = it['source'].get('name', 'Bluesky')
            return items
        except Exception as ex:
            self.log('Bluesky unavailable: %s' % str(ex)[:100])
            return []

    # ── geography gate ──────────────────────────────────────────────
    def scrub(self, text):
        """Remove look-alike names before matching ('New Mexico' is not Mexico;
        the 'Gulf of Mexico' is a sea)."""
        for ph in self.c.get('scrub', ()):
            text = re.sub(r'(?<![a-z0-9])' + re.escape(fold(ph)) + r'(?![a-z0-9])', ' ', text)
        return text

    def is_about_country(self, a, text):
        c = self.c
        if any(has_phrase(text, t) for t in c['context_terms']):
            return True
        src = str(a.get('source') or '').lower()
        url = str(a.get('url') or '').lower()
        own = any(o in src or o in url for o in c.get('own_outlets', ()))
        if not own and c.get('own_tld') and c['own_tld'] in url:
            own = True
        return own and not any(has_phrase(text, f) for f in c.get('foreign_markers', ()))

    # ── classification ──────────────────────────────────────────────
    def classify(self, text):
        hits = []
        for aid, a in self.actors.items():
            gate = a.get('requires_any')
            if gate and not any(has_phrase(text, g) for g in gate):
                continue
            # v1.3.1: a local paper's story about the United States is not a story about both countries.
            # A tuple adds names that also mean this country for this actor (a president, a city, a base).
            home = a.get('requires_home')
            if home and not any(has_phrase(text, t) for t in
                                tuple(self.c['context_terms']) + (home if isinstance(home, tuple) else ())):
                continue
            if any(has_phrase(text, k) for k in a['keywords']):
                hits.append(aid)
        return hits

    def tripwires(self, text):
        fired = []
        excl = self.c.get('exclusions', {})
        for aid, a in self.actors.items():
            for tw_id, sev, patterns in a.get('tripwires', []):
                if has_any(text, excl.get(tw_id, ())):
                    continue
                if has_any(text, patterns):
                    fired.append((aid, tw_id, sev))
        return fired

    @staticmethod
    def score(arts):
        w = {'rss': 1.5, 'newsapi': 1.2, 'google_news': 1.2, 'gdelt': 1.0, 'brave': 1.0, 'bluesky': 0.4}
        seen, s = set(), 0.0
        for a in arts:
            u = a.get('url') or a.get('title')
            if u in seen:
                continue
            seen.add(u)
            s += w.get(a.get('feed_type'), 1.0)
        return round(s, 2)

    # ── interpretation helpers ──────────────────────────────────────
    def meaning(self, key):
        return dict((self.c.get('meanings') or {}).get(key) or {})

    def meaning_sentence(self, key):
        m = (self.c.get('meanings') or {}).get(key) or {}
        return ' '.join(b for b in (m.get('plain'), m.get('global') or m.get('regional')) if b)

    def tw_plain(self, tw_id):
        return (self.c.get('tripwire_plain') or {}).get(tw_id, (tw_id.replace('_', ' '), 'governance'))

    def sig(self, category, level, short, long_text, ptype, mkey=None, actor=None,
            sources=None, kind=None, extra=None):
        level = max(0, min(4, int(level)))
        s = {'category': category, 'type': kind or category, 'theatre': self.slug,
             'level': level, 'level_name': LEVEL_NAMES[level],
             'priority': PRIORITY_BY_LEVEL.get(level, 2), 'pressure_type': ptype,
             'short_text': short[:230], 'long_text': long_text, 'actor': actor,
             'sources': sources or []}
        if mkey:
            s['what_it_means'] = self.meaning(mkey)
            s['meaning'] = self.meaning_sentence(mkey)
        if extra:
            s.update(extra)
        return s

    def tripwire_signal(self, tw):
        grade = tw.get('grade')
        what, ptype = self.tw_plain(tw['id'])[:2]
        sev = LEVEL_INT.get(tw.get('severity'), 3)
        outlets = tw.get('outlets') or []
        mk = (self.c.get('tripwire_meaning') or {}).get(tw['id'])
        if grade == 'corroborated':
            level, short = sev, '%s: %s -- reported by %d separate outlets' % (self.name, what, len(outlets) or 2)
        elif grade == 'single_source':
            level, short = min(2, sev), '%s: one outlet reports %s -- not yet corroborated' % (self.name, what)
        else:
            return None
        m = (self.c.get('meanings') or {}).get(mk) or {}
        long_text = ' '.join(x for x in (
            '%s: %s.' % (what[0].upper() + what[1:],
                         'confirmed by ' + ', '.join(outlets[:4]) if grade == 'corroborated' else 'a single report so far'),
            self.meaning_sentence(mk) if mk else '',
            m.get('not_implied', '') if grade != 'corroborated' else '') if x)
        return self.sig('tripwire_' + tw['id'], level, short, long_text, ptype, mk, actor=tw.get('actor'),
                        sources=[{'title': i.get('title'), 'url': i.get('url'), 'source': i.get('outlet')}
                                 for i in (tw.get('items') or [])[:3]],
                        kind='tripwire', extra={'evidence': grade, 'outlets': outlets})

    # ── red / green lines ───────────────────────────────────────────
    def line_status(self, line, tw_by_id):
        hits = [tw_by_id[t] for t in line['tripwires'] if t in tw_by_id]
        grades = {h['grade'] for h in hits}
        if 'corroborated' in grades:
            status = 'BREACHED' if line.get('kind', 'red') == 'red' else 'ACTIVE'
        elif 'single_source' in grades:
            status = 'APPROACHING' if line.get('kind', 'red') == 'red' else 'REPORTED'
        elif 'rumint' in grades:
            status = 'RUMOUR'
        else:
            status = 'WATCHING'
        outlets = sorted({o for h in hits for o in (h.get('outlets') or [])})
        items = [i for h in hits for i in (h.get('items') or [])][:3]
        return {'id': line['id'], 'label': line['label'], 'why': line.get('why', ''),
                'status': status, 'outlets': outlets,
                'items': [{'title': i.get('title'), 'url': i.get('url'), 'source': i.get('outlet')}
                          for i in items]}

    @staticmethod
    def held_line(line, status, held):
        """A red line that names a hold trigger ('hold') is crossed only when the hold says so. The news alone can bring it
        near. Haiti: a foreign force that leaves is near the line; gangs that take back the ground cross it."""
        want = line.get('hold')
        if not want:
            return status
        info = (held or {}).get('info') or {}
        if isinstance(want, (tuple, list, set)):       # v1.6.0: one line can wait for several of the hold's events
            e = next((x for x in info.get('events') or [] if x.get('id') in want), None)
            if e:
                return dict(status, status='BREACHED', outlets=e.get('outlets') or [], items=[{'title': e.get('title'), 'url': e.get('url'), 'source': e.get('source')}])
            return dict(status, status='APPROACHING') if status['status'] == 'BREACHED' else status
        if info.get('trigger') == want:
            it = info.get('item') or {}
            return dict(status, status='BREACHED', outlets=info.get('outlets') or [],
                        items=[{'title': it.get('title'), 'url': it.get('url'), 'source': it.get('source')}] if it else [])
        if status['status'] == 'BREACHED' or info.get('left_since'):
            return dict(status, status='APPROACHING')
        return status

    # ── spokes ──────────────────────────────────────────────────────
    def write_spokes(self, summaries, tripwires_global, articles=None):
        written = []
        now = datetime.now(timezone.utc).isoformat()
        for hub, actor, rel, why in self.c.get('spokes', []):
            more = (self.c.get('spoke_options') or {}).get(hub) or {}      # the country's own plain sentences
            pool = articles
            if callable(more):                 # v1.4.0: options read from this week's articles
                try:
                    more = dict(more(articles or []))
                    pool = more.pop('articles', articles)
                except Exception as e:
                    self.log('%s options skipped: %s' % (hub, str(e)[:80]))
                    more = {}
            # Dec 24 2026: the US line reads every article that names both sides,
            # not only the ones sorted to one actor, and says whether it is
            # pressure, support, talks or a pullback (us_spokes.py, shared).
            if hub == 'us' and articles is not None:
                try:
                    import us_spoke_countries
                    if us_spoke_countries.run(self.slug, pool, node_class=rel, why=why, **more):
                        written.append(hub)
                        continue
                except Exception as e:
                    self.log('US spoke fell back to the older read: %s' % str(e)[:80])
            # Dec 24 2026: the China line the same way (hub_spokes.py, shared), so
            # everyday trade reads as trade. A corroborated tripwire keeps the
            # older read below: that is where a real break shows first.
            # Dec 26 2026: Haiti's lines too. They always use the shared read.
            if hub in SHARED_LINE_HUBS and articles is not None and (hub != 'china' or not any(
                    t.get('actor') == actor and t.get('grade') == 'corroborated' for t in tripwires_global)):
                try:
                    import hub_spokes
                    if hub_spokes.update(hub, self.slug, pool, node_class=rel, why=why,
                                         source='rhetoric_tracker_%s' % self.slug, **more):
                        written.append(hub)
                        continue
                except Exception as e:
                    self.log('%s spoke fell back to the older read: %s' % (hub, str(e)[:80]))
            a = summaries.get(actor) or {}
            lvl = LEVEL_INT.get(a.get('level', 'low'), 0)
            # v1.2.0: only reporting that names both sides counts for the spoke
            n = a.get('pair_count', a.get('article_count', 0))
            corro = [t for t in tripwires_global if t.get('actor') == actor and t.get('grade') == 'corroborated']
            hub_name = self.c.get('hub_names', {}).get(hub, hub.upper() if len(hub) <= 3 else hub.title())
            pair = '%s-%s' % (hub_name, self.name)
            # v1.1.2 (Dec 21 2026): a lit spoke names what is behind it. The
            # line leads with the actual reporting (headline and outlet, or
            # the tripwire and who reported it) so the wheel never shows a
            # bare "busier than usual". The reader cuts top_signal at 120
            # characters, so the substance comes first. Up to three items
            # ride along as 'evidence' for the wheel cards to show.
            single = [t for t in tripwires_global if t.get('actor') == actor and t.get('grade') == 'single_source']
            evidence = []
            for x in (a.get('pair_articles') if 'pair_articles' in a else a.get('top_articles') or [])[:3]:
                t = str(x.get('title') or '').strip()
                if t:
                    evidence.append({'title': t[:200], 'url': x.get('url', ''),
                                     'outlet': x.get('source') or x.get('outlet') or '',
                                     'published': x.get('published', '')})
            lead = ''
            if evidence:
                h = evidence[0]['title']
                h = h if len(h) <= 62 else h[:58].rsplit(' ', 1)[0] + '...'
                lead = '"%s"%s' % (h, (' (%s)' % evidence[0]['outlet']) if evidence[0]['outlet'] else '')
            if corro:
                outs = ', '.join((corro[0].get('outlets') or [])[:2])
                top = '%s: %s, confirmed by %s.' % (pair, self.tw_plain(corro[0]['id'])[0],
                                                    outs or 'two or more outlets')
            elif single:
                outs = ', '.join((single[0].get('outlets') or [])[:1]) or 'one outlet'
                top = '%s: %s reports %s, not yet corroborated.' % (pair, outs, self.tw_plain(single[0]['id'])[0])
            elif n and lead:
                top = '%s: %s. %d items%s.' % (pair, lead, n, ', busier than usual' if lvl >= 2 else '')
            elif n:
                top = '%s: %d items%s.' % (pair, n, ', busier than usual' if lvl >= 2 else '')
            elif a.get('article_count'):
                top = ('No %s reporting named both sides this cycle; %d %s items were about something else.'
                       % (pair, a.get('article_count', 0), hub_name))
            else:
                top = 'No %s reporting reached the scanners this cycle -- unread, not calm.' % pair
            prev = redis_get('spoke:%s:%s' % (hub, self.slug)) or {}
            try:
                p = int(prev.get('level'))
                direction = 'expanding' if lvl > p else ('contracting' if lvl < p else 'holding')
            except (TypeError, ValueError):
                direction = 'holding'
            conf = 'corroborated' if corro else ('reported' if (n or single) else 'no_evidence')
            if redis_set('spoke:%s:%s' % (hub, self.slug), {
                    'ts': now, 'hub': hub, 'country': self.slug, 'level': lvl, 'top_signal': top,
                    'why': why, 'items': n, 'relationship': rel, 'evidence': evidence,
                    'trajectory': {'direction': direction, 'level': lvl, 'confidence': conf},
                    'source': 'rhetoric_tracker_%s v%s' % (self.slug, self.version)},
                    ttl_hours=SPOKE_TTL_HOURS):
                written.append(hub)
        return written

    def write_neighbor_spokes(self, articles):
        """v1.4.0: a line that this tracker reads for a neighbor, from articles it already
        has (Colombia reads its armed groups' line to Venezuela)."""
        for hub, country, rel, why, opts in self.c.get('neighbor_spokes', []):
            try:
                import hub_spokes
                hub_spokes.update(hub, country, articles, node_class=rel, why=why,
                                  source='rhetoric_tracker_%s' % self.slug, **opts)
            except Exception as e:
                self.log('%s line for %s skipped: %s' % (hub, country, str(e)[:80]))

    # ── the scan ────────────────────────────────────────────────────
    def scan(self, force=False, days=7):
        if not force:
            cached = redis_get(self.cache_key)
            if cached and self._fresh(cached):
                cached['cached'] = True
                return cached
        if not self._scan_lock.acquire(blocking=False):
            cached = redis_get(self.cache_key) or redis_get(self.lastgood_key)
            if cached:
                cached['cached'] = True
                cached['scan_in_progress'] = True
                return cached
            return {'success': True, 'country': self.slug, 'pending': True, 'total_articles_scanned': 0,
                    'top_signals': [], 'top_indicator': 'First scan in progress -- check back in a few minutes.'}
        try:
            return self._scan(days)
        finally:
            self._scan_lock.release()

    def _fresh(self, data):
        try:
            age = (datetime.now(timezone.utc) - datetime.fromisoformat(data['scanned_at'])).total_seconds()
            return age < SCAN_INTERVAL_HOURS * 3600
        except Exception:
            return False

    def _scan(self, days):
        t0 = time.time()
        self.log('scan starting')
        rss = self.fetch_rss()
        goog = self.fetch_google()
        gdelt = self.fetch_gdelt(days)
        napi = self.fetch_newsapi(days)
        brave = self.fetch_brave(weak=(len(goog) + len(gdelt) + len(napi)) < 40)
        social = self.fetch_social(days)
        counts = {'rss': len(rss), 'google_news': len(goog), 'gdelt': len(gdelt),
                  'newsapi': len(napi), 'brave': len(brave), 'bluesky': len(social)}
        direct = direct_feeds.fill(self.slug, rss + goog + gdelt + napi + brave, days) if direct_feeds else []
        if direct:
            counts['direct'] = len(direct)
        seen, dedup = set(), []
        for a in rss + goog + gdelt + napi + brave + direct + social:
            k = a.get('url') or a.get('title')
            tk = fold(a.get('title') or '')[:90]
            if k and k not in seen and tk not in seen:
                seen.add(k)
                if tk:
                    seen.add(tk)
                dedup.append(a)
        fresh, stale = drop_stale(dedup, MAX_ARTICLE_AGE_DAYS)
        # Dec 19 2026 -- Article Reader: title-only items (GDELT, one-line
        # feeds) get the opening paragraphs of the article itself, so the
        # actor and tripwire matching below can see what was actually said.
        # Google News links are skipped. Capped and cached; see article_reader.py.
        try:
            from article_reader import enrich_thin_articles
            enrich_thin_articles(fresh, label=self.name, max_items=6)
        except Exception as e:
            self.log('article reader skipped: %s' % str(e)[:80])
        kept, off = [], 0
        for a in fresh:
            text = self.scrub(article_text(a))
            if self.is_about_country(a, text):
                a['_text'] = text
                a['outlet'] = outlet_of(a)
                kept.append(a)
            else:
                off += 1
        # v1.1.0: foreign state media is listed, never scored
        kept, voice_items = split_voice(kept)
        self.log('%d fetched, %d stale, %d not about %s, %d kept, %d voice-of listed'
                 % (len(dedup), stale, off, self.name, len(kept), len(voice_items)))

        by_actor = {a: [] for a in self.actors}
        ledgers = {a: TripwireLedger() for a in self.actors}
        sev_of = {}
        hist_held = 0
        for art in kept:
            for aid in self.classify(art['_text']):
                by_actor[aid].append(art)
            is_hist = historical(art['_text'])
            for aid, tw_id, sev in self.tripwires(art['_text']):
                if sev >= 3 and is_hist:          # v1.1.0: an anniversary is not an attack
                    hist_held += 1
                    continue
                ledgers[aid].add(tw_id, art, art['_text'])
                sev_of[(aid, tw_id)] = sev

        tripwires_global = []
        green_set = {t for g in self.c.get('green_lines', []) for t in g['tripwires']}
        for aid, led in ledgers.items():
            for tw_id in led.ids():
                r = led.result(tw_id)
                if r['grade'] == 'none':
                    continue
                sev = sev_of.get((aid, tw_id), 3)
                tripwires_global.append({
                    'id': tw_id, 'actor': aid, 'severity': LEVEL_NAMES[max(0, min(4, sev))],
                    # Dec 24 2026: the event in plain words, and whether it eases tension
                    # (level_reasons.py reads both).
                    'plain': self.tw_plain(tw_id)[0], 'green': tw_id in green_set,
                    'grade': r['grade'], 'grade_text': r.get('grade_text', ''),
                    'outlets': r.get('outlets', []), 'rumint_outlets': r.get('rumint_outlets', []),
                    'items': r.get('items', [])})

        # Green-line (cooperation / de-escalation) tripwires never raise a level.
        green_ids = {t for g in self.c.get('green_lines', []) for t in g['tripwires']}
        summaries = {}
        for aid, cfg in self.actors.items():
            arts = by_actor[aid]
            sc = self.score(arts)
            vol = volume_level(sc, cfg['baseline'])
            level = LEVEL_NAMES[min(LEVEL_INT[vol], 2)]
            # v1.6.0: a light line stays dark until an event of its own. Busy news alone never lights it.
            dark = bool(cfg.get('dark_until_event'))
            if dark:
                level = 'low'
            mine = [t for t in tripwires_global if t['actor'] == aid]
            for tw in mine:
                if tw['id'] in green_ids:
                    continue
                if tw['grade'] == 'corroborated':
                    level = level_max([level, tw['severity']])
                elif tw['grade'] == 'single_source':
                    level = level_max([level, LEVEL_NAMES[min(2, LEVEL_INT[tw['severity']])]])
            top = sorted(arts, key=lambda a: (a.get('feed_type') == 'rss', a.get('published') or ''),
                         reverse=True)[:8]
            # v1.2.0: for spoke actors, the articles that name both sides
            pair = []
            if aid in self.spoke_hub:
                hw = self.hub_words(self.spoke_hub[aid], aid)
                pair = [a for a in arts if article_names_pair(a.get('_text', ''), hw, self.home_words)]
            pair_top = sorted(pair, key=lambda a: (a.get('feed_type') == 'rss', a.get('published') or ''),
                              reverse=True)[:8]
            summaries[aid] = {
                'name': cfg['name'], 'flag': cfg.get('flag', ''), 'icon': cfg.get('icon', ''),
                'role': cfg.get('role', ''), 'vector': cfg['vector'], 'score': sc,
                'baseline': cfg['baseline'], 'level': level, 'volume_level': vol,
                'article_count': len(arts), 'outlet_count': len({a.get('outlet') for a in arts}),
                'top_articles': [{k: v for k, v in a.items() if k != '_text'} for a in top],
                'pair_count': len(pair),
                'pair_articles': [{k: v for k, v in a.items() if k != '_text'} for a in pair_top],
                'tripwires': mine}
            if dark:
                lit = LEVEL_INT[level] >= 2
                summaries[aid].update(dark_until_event=True, lit=lit, quiet_line='' if lit else cfg.get('quiet_line', ''))

        vector_scores, vector_levels = {}, {}
        for vid, v in self.vectors.items():
            vector_scores[vid] = round(sum(summaries[a]['score'] for a in v['actors'] if a in summaries), 2)
            vector_levels[vid] = level_max([summaries[a]['level'] for a in v['actors'] if a in summaries])
        composite_score = round(sum(vector_scores.values()), 2)
        composite_level = level_max([s['level'] for s in summaries.values()])
        theatre_level = min(4, LEVEL_INT[composite_level])     # L5 only from kinetic ladders
        theatre_score = min(100, int(composite_score))
        corro = [t for t in tripwires_global if t['grade'] == 'corroborated' and t['id'] not in green_ids]
        tw_by_id = {}
        rank = {'corroborated': 0, 'single_source': 1, 'rumint': 2}
        for t in tripwires_global:
            cur = tw_by_id.get(t['id'])
            if cur is None or rank.get(t['grade'], 3) < rank.get(cur['grade'], 3):
                tw_by_id[t['id']] = t
        # A standing condition can hold the level (Haiti rests at L4). Read once, here, so a red line can use it too.
        held = {}
        if self.c.get('hold'):
            try:
                held = self.c['hold'](kept, redis_get, redis_set) or {}
            except Exception as ex:
                self.log('hold skipped: %s' % str(ex)[:80])
        red_lines = [self.held_line(l, self.line_status(dict(l, kind='red'), tw_by_id), held) for l in self.c.get('red_lines', [])]
        green_lines = [self.line_status(dict(l, kind='green'), tw_by_id) for l in self.c.get('green_lines', [])]

        extras = {}
        for name, fn in (self.c.get('extra_reads') or {}).items():
            try:
                extras[name] = fn(redis_get)
            except Exception as ex:
                self.log('extra read %s failed: %s' % (name, str(ex)[:80]))

        ctx = {'summaries': summaries, 'tripwires': tripwires_global, 'tw_by_id': tw_by_id,
               'corro_ids': {t['id'] for t in corro},
               'single_ids': {t['id'] for t in tripwires_global if t['grade'] == 'single_source'},
               'vector_levels': vector_levels, 'red_lines': red_lines, 'green_lines': green_lines,
               'extras': extras, 'articles': len(kept), 'green_ids': green_ids}
        drift = self.alignment_drift(ctx)
        ctx['drift'] = drift
        top_signals = self.build_top_signals(ctx)
        top_indicator = self.build_top_indicator(ctx)
        executive_summary = self.build_executive_summary(ctx)
        so_what = self.build_so_what(ctx)

        short, long_ = self.theatre_text(theatre_level, vector_levels, ctx)
        vp = self.c.get('vector_pressure', {})
        hottest = max(vector_levels, key=lambda v: (LEVEL_INT[vector_levels[v]], vector_scores[v]), default=None)
        lead_pressure = vp.get(hottest, 'composite') if hottest and vector_levels[hottest] in ESCALATORY else 'composite'
        # a confirmed kinetic tripwire always makes the read kinetic
        if any(self.tw_plain(t)[1] == 'kinetic' for t in ctx['corro_ids'] if t not in green_ids):
            lead_pressure = 'kinetic'
        theatre_sig = {'priority': PRIORITY_BY_LEVEL.get(theatre_level, 2), 'category': 'theatre_high',
                       'type': 'theatre_read', 'theatre': self.slug, 'level': theatre_level,
                       'level_name': LEVEL_NAMES[theatre_level], 'pressure_type': lead_pressure,
                       'icon': '🔴' if theatre_level >= 4 else '🟠',
                       'color': '#ef4444' if theatre_level >= 4 else '#f97316',
                       'short_text': short, 'long_text': long_}
        top_signals = [theatre_sig] + top_signals

        spokes = self.write_spokes(summaries, tripwires_global, kept)
        self.write_neighbor_spokes(kept)
        for key, ids in (self.c.get('fingerprints') or {}).items():
            hit = [i for i in ids if i in ctx['corro_ids']]
            if hit:
                redis_set(key, {'active': True, 'tripwires': hit,
                                'scanned_at': datetime.now(timezone.utc).isoformat()})

        now = datetime.now(timezone.utc).isoformat()
        breached = sum(1 for r in red_lines if r['status'] == 'BREACHED')
        result = {
            'success': True, 'country': self.slug, 'name': self.name, 'flag': self.c.get('flag', ''),
            'composite_score': composite_score, 'composite_level': composite_level,
            'theatre_level': theatre_level, 'raw_theatre_level': LEVEL_INT[composite_level],
            'theatre_score': theatre_score, 'theatre_label': WHA_LABEL[theatre_level],
            'source_class': self.c.get('source_class', 'absorber'),
            'l5_gate': {'kinetic': False, 'humanitarian': False, 'economic': False, 'diplomatic': False,
                        'any': False, 'reason': 'L5 comes only from kinetic ladders; this tracker caps at L4'},
            'l5_capped': False,
            'signal_text_short': short, 'signal_text_long': long_,
            'vector_scores': vector_scores, 'vector_levels': vector_levels,
            'vectors_meta': [{'id': vid, 'name': v['name'], 'plain': v.get('plain', ''), 'actors': v['actors']}
                             for vid, v in self.vectors.items()],
            'actor_order': list(self.actors.keys()),
            'actor_summaries': summaries, 'tripwires_global': tripwires_global,
            'red_lines': red_lines, 'green_lines': green_lines, 'red_lines_breached': breached,
            'top_signals': top_signals[:14], 'top_indicator': top_indicator, 'bluf': top_indicator,
            'executive_summary': executive_summary, 'so_what': so_what, 'alignment_drift': drift,
            'extras': extras, 'spokes_written': spokes,
            'unasked_question': self.c.get('unasked_question', ''),
            'ripple_map': self.c.get('ripples') or None,
            'ripples_lit': lit_ripples(self.c.get('ripples') or {}, summaries),
            'ripples_as_of': self.c.get('ripples_as_of', ''),
            'ripple_labels': RIPPLE_LABELS,
            'voice_of_lane': voice_lane(voice_items),
            'evidence_rules': {
                'stale_dropped': stale, 'not_about_country': off, 'articles_kept': len(kept),
                'corroborated_tripwires': len(corro), 'gate_available': EVIDENCE_GATE_AVAILABLE,
                'historical_held': hist_held, 'voice_of_listed': len(voice_items),
                'discipline_version': DISCIPLINE_VERSION,
                'note': ('Only articles about %s count. Busier-than-usual reporting tops out at elevated; '
                         'a high-impact event needs two separate outlets to count in full; one outlet reads '
                         'as approaching; rumour, social posts and hedged wording never lift the level. '
                         'A story naming a past year (2024 or earlier) cannot fire a serious warning trigger, '
                         'and Russian, Chinese and Iranian state media are listed, never scored.'
                         % self.name)},
            'source_counts': counts, 'total_articles_scanned': len(kept),
            'total_articles': len(kept), 'red_lines_count': breached,     # names the WHA landing banner reads
            'articles_fetched': len(dedup), 'scan_time_seconds': round(time.time() - t0, 1),
            'scanned_at': now, 'last_updated': now, 'cached': False,
            'version': self.version, 'engine_version': __version__,
            'facts_as_of': self.c.get('facts_as_of', ''),
        }
        # Dec 23 2026: the shared level rule (level_gate.py) has the last word on
        # the theatre level, before anything is cached: volume reaches L2; L3
        # needs changing rhetoric or converging threads; L4+ needs two kinds of
        # support. The raw level stays in result['level_gate'].
        try:
            import level_gate
            # Dec 26 2026: a standing condition can hold the level (Haiti rests at L4).
            floor_kw = {}
            if self.c.get('hold'):
                floor_kw = {'floor': held.get('floor'), 'floor_reason': held.get('reason', '')}
                if held.get('cap') is not None:      # v1.5.0: only the hold's own events go above this
                    floor_kw['cap'] = held['cap']
                result['level_hold'] = held.get('info') or {}
                if self.c.get('hold_l5_note'):
                    result['l5_gate'] = dict(result['l5_gate'], reason=self.c['hold_l5_note'])
                if held.get('act'):
                    result['level_act'] = held['act']
                if held.get('floor') == 5:
                    result['l5_gate'] = {'kinetic': True, 'any': True, 'humanitarian': False, 'economic': False,
                                         'diplomatic': False, 'reason': held.get('reason', '')}
            # Dec 28 2026: an event can read L5 by itself (Colombia). The shared rule then asks for a second sign: without it, the floor holds L4.
            if held.get('raw') == 5:
                result['theatre_level'], result['l5_event'] = 5, held.get('event') or {}
            result = level_gate.apply(result, self.slug, ladder={k: {'label': v} for k, v in WHA_LABEL.items()},
                                      name=self.name, **floor_kw, articles=kept)
            if held.get('raw') == 5 and result.get('theatre_level') in (4, 5):
                act = dict(held['act'], at=result['theatre_level'])
                yes = result['theatre_level'] == 5
                result['level_act'] = act
                result['l5_gate'] = {'kinetic': yes, 'any': yes, 'humanitarian': False, 'economic': False, 'diplomatic': False,
                                     'reason': act['say'] if yes else act['say'] + ' L5 also needs a second sign, such as talk that has risen since last week or several active threads.'}
                result['l5_capped'] = not yes
                label, gloss = level_gate.PLATFORM_LADDER[act['at']]
                item = act.get('item') or {}
                result['level_explainer'] = dict(result.get('level_explainer') or {}, headline=item.get('title', ''), outlet=item.get('outlet', ''), sentence='%s is at L%d, which means %s %s posture: %s. %s %s %s' % (
                    self.name, act['at'], 'an' if label[0] in 'AEIOU' else 'a', label.lower(), gloss, act['say'], act_watch.source_line(item), (held.get('info') or {}).get('line', '') if yes else 'This is an event for L5. The level is L4 until there is a second sign, such as talk that has risen since last week or several active threads.'))
            # v1.5.0: the reason is the standing condition or the act that set the level, not the week's loudest headline.
            if self.c.get('hold') and held.get('say_rest') and result.get('theatre_level') == held.get('floor'):
                rest = level_gate.explain(self.slug, held['floor'], name=self.name, floor_note=held.get('reason', ''))
                if held.get('act'):
                    says = rest['sentence'].replace(' It stays at L%d or above because ' % held['floor'], " It's at L%d because " % held['floor'])
                    item = held['act'].get('item') or {}                # the headline beside the sentence is the act's own
                    result['level_explainer'] = dict(result.get('level_explainer') or {}, sentence=says, **({'headline': item['title'], 'outlet': item.get('outlet', '')} if item.get('title') else {}))
                else:
                    result['level_explainer'] = dict(result.get('level_explainer') or {}, sentence=rest['sentence'], headline='', outlet='')
            # Threats aimed at the country (SCORING_NOTES.md): a flag first, and L3 at most from a pattern.
            import threat_pairs
            result = threat_pairs.apply(result, self.slug, kept, ladder={k: {'label': v} for k, v in WHA_LABEL.items()})
            theatre_level = result.get('theatre_level', theatre_level)
        except Exception as _lg_err:
            self.log('level gate skipped: %s' % str(_lg_err)[:80])
        redis_set(self.cache_key, result, CACHE_TTL_HOURS)
        if kept:
            redis_set(self.lastgood_key, result, LASTGOOD_TTL_HOURS)
        snap = {'theatre_level': theatre_level, 'theatre_score': theatre_score, 'scanned_at': now,
                'red_lines_count': breached}
        snap.update(vector_levels)
        redis_lpush_trim(self.history_key, snap)
        self.log('scan complete: L%d (%s), %d articles, %ss'
                 % (theatre_level, composite_level, len(kept), result['scan_time_seconds']))
        return result

    # ════════════════════════════════════════════════════════════════
    # INTERPRETATION (plain language; config supplies the facts)
    # ════════════════════════════════════════════════════════════════
    def theatre_text(self, level, vector_levels, ctx):
        names = {vid: v.get('plain') or v['name'].lower() for vid, v in self.vectors.items()}
        busy = [names[v] for v, lv in vector_levels.items() if lv in ESCALATORY]
        hot = [names[v] for v, lv in vector_levels.items() if lv in ('high', 'surge')]
        # v1.0.2 (Nov 11 2026): lead with WHAT was confirmed, by name. The old
        # opening ("Paraguay reads level 4 this cycle.") repeated the chip and
        # was the first thing the maps, the BLUF and the GPI showed.
        tw = [t for t in (ctx.get('tw_by_id') or {}).values() if t['id'] not in (ctx.get('green_ids') or set())]
        sevk = lambda t: -LEVEL_INT.get(t.get('severity'), 3)
        corro = [self.tw_plain(t['id'])[0] for t in sorted((t for t in tw if t['grade'] == 'corroborated'), key=sevk)]
        single = [self.tw_plain(t['id'])[0] for t in sorted((t for t in tw if t['grade'] == 'single_source'), key=sevk)]
        def _list(xs):
            xs = xs[:3]
            return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]
        if corro:
            short = '%s: %s -- confirmed by 2+ outlets' % (self.name, corro[0])
        elif hot:
            short = '%s: confirmed high-impact reporting on %s' % (self.name, ' and '.join(hot[:2]))
        elif busy:
            short = '%s: busier than usual on %s -- more news, nothing high-impact confirmed' % (
                self.name, ' and '.join(busy[:2]))
        elif ctx['articles'] < 15:
            short = '%s: thin coverage this cycle -- unread, not calm' % self.name
        else:
            short = '%s: quiet -- nothing high-impact confirmed' % self.name
        parts = []
        if corro:
            parts.append('Confirmed by 2+ outlets: %s.' % _list(corro))
        if single:
            parts.append('One outlet only (not yet confirmed): %s.' % _list(single))
        if busy:
            parts.append('Reporting is above its usual level on ' + ', '.join(busy) + '.')
        if not corro:
            parts.append('At least one high-impact event is confirmed by more than one outlet.' if hot else
                         'Volume alone never lifts %s above "elevated"; nothing high-impact is confirmed.' % self.name)
        text = ' '.join(parts)
        return short[:230], text[0].upper() + text[1:]

    def build_top_signals(self, ctx):
        sigs = []
        for tw in ctx['tw_by_id'].values():
            if tw['id'] in ctx['green_ids']:
                continue
            s = self.tripwire_signal(tw)
            if s:
                sigs.append(s)
        # green lines that are ACTIVE are worth a signal (de-escalation), capped at L1
        for g in ctx['green_lines']:
            if g['status'] in ('ACTIVE', 'REPORTED'):
                sigs.append(self.sig('green_' + g['id'], 1,
                                     '%s: %s (%s)' % (self.name, g['label'],
                                                      'confirmed by 2+ outlets' if g['status'] == 'ACTIVE'
                                                      else 'one outlet'),
                                     g.get('why', ''), 'diplomatic', kind='off_ramp',
                                     sources=g.get('items', []), extra={'green': True}))
        # convergence: 2+ vectors busy at once
        vl = ctx['vector_levels']
        busy = [v for v, lv in vl.items() if lv in ESCALATORY]
        if len(busy) >= 2:
            names = [self.vectors[v]['name'] for v in busy]
            vp = self.c.get('vector_pressure', {})
            ptypes = {vp.get(v, 'governance') for v in busy}
            sigs.append(self.sig('convergence', min(3, max(LEVEL_INT[vl[v]] for v in busy)),
                                 '%s: several areas are busier than usual at once -- %s' % (
                                     self.name, ' and '.join(names[:3])),
                                 'More than one part of the %s picture is active in the same week: %s. '
                                 'Pressures that usually move separately are moving together.' % (
                                     self.name, ', '.join(names)),
                                 ptypes.pop() if len(ptypes) == 1 else ('kinetic' if 'kinetic' in ptypes else 'governance'),
                                 kind='convergence'))
        covered = {t['actor'] for t in ctx['tw_by_id'].values()
                   if t['grade'] in ('corroborated', 'single_source') and t['id'] not in ctx['green_ids']}
        ameaning = self.c.get('actor_meaning') or {}
        for aid, a in ctx['summaries'].items():
            if a['level'] not in ESCALATORY or aid in covered:
                continue
            mk = ameaning.get(aid)
            m = (self.c.get('meanings') or {}).get(mk) or {}
            long_text = ' '.join(x for x in (
                'Coverage of %s is running above its usual weekly level. This counts reporting, not events: '
                'it says something is happening there, not how serious it is.' % a['name'],
                self.meaning_sentence(mk) if mk else '', m.get('not_implied', '')) if x)
            ptype = self.c.get('vector_pressure', {}).get(a['vector'], 'governance')
            sigs.append(self.sig('actor_volume', LEVEL_INT[a['level']],
                                 '%s: more reporting than usual on %s (%d items from %d outlet%s)' % (
                                     self.name, a['name'], a['article_count'], a['outlet_count'],
                                     '' if a['outlet_count'] == 1 else 's'),
                                 long_text, ptype, mk, actor=aid, kind='actor_signal',
                                 sources=[{'title': x.get('title'), 'url': x.get('url'),
                                           'source': x.get('outlet') or x.get('source')}
                                          for x in a['top_articles'][:3]]))
        if ctx.get('drift') and ctx['drift'].get('band') not in (None, 'US-anchored'):
            d = ctx['drift']
            sigs.append(self.sig('alignment_drift', d['level'],
                                 '%s: China and the US competing for influence -- %s' % (self.name, d['band'].lower()),
                                 (d['so_what_factor'] + ' ' + d['disclaimer'])[:480], 'diplomatic',
                                 self.c.get('drift_meaning'), kind='alignment_drift'))
        for fn in (self.c.get('extra_signals') or []):
            try:
                sigs.extend(fn(self, ctx) or [])
            except Exception as ex:
                self.log('extra signal error: %s' % str(ex)[:100])
        sigs.sort(key=lambda s: (-s['level'], -len(s.get('sources') or [])))
        return sigs[:13]

    def build_top_indicator(self, ctx):
        corro = [t for t in ctx['tw_by_id'].values() if t['grade'] == 'corroborated' and t['id'] not in ctx['green_ids']]
        single = [t for t in ctx['tw_by_id'].values() if t['grade'] == 'single_source' and t['id'] not in ctx['green_ids']]
        busy = sorted(((k, a) for k, a in ctx['summaries'].items() if a['level'] in ESCALATORY),
                      key=lambda kv: -kv[1]['score'])
        breached = [r for r in ctx['red_lines'] if r['status'] == 'BREACHED']
        if breached:
            r = breached[0]
            main = 'Red line crossed, confirmed by more than one outlet: %s. %s' % (
                lower_first(r['label']), r.get('why', ''))
        elif corro:
            t = max(corro, key=lambda x: LEVEL_INT.get(x['severity'], 3))
            mk = (self.c.get('tripwire_meaning') or {}).get(t['id'])
            m = (self.c.get('meanings') or {}).get(mk) or {}
            main = 'Confirmed by more than one outlet: %s. %s' % (self.tw_plain(t['id'])[0],
                                                                  m.get('global') or m.get('plain') or '')
        elif self.c.get('hold'):
            # A standing condition holds this country's level, so "not a crisis" and "reads quiet" would be wrong.
            main = 'No new high-impact event is confirmed in %s this scan' % self.name
            main += ('. Reporting is busier than usual on %s.' % ' and '.join(a['name'] for _, a in busy[:2]) if busy
                     else ', and no area is unusually busy.')
            if self.c.get('standing_note'):
                main += ' ' + self.c['standing_note']
        elif busy:
            main = ('Nothing high-impact is confirmed in %s. Reporting is busier than usual on %s -- '
                    'more news, not a crisis.' % (self.name, ' and '.join(a['name'] for _, a in busy[:2])))
        else:
            main = '%s reads quiet: nothing high-impact is confirmed and no area is unusually busy.' % self.name
        if single and not corro:
            main += ' Watching: one outlet reports %s, not yet corroborated.' % self.tw_plain(single[0]['id'])[0]
        act = [g for g in ctx['green_lines'] if g['status'] == 'ACTIVE']
        if act:
            main += ' Cooperation signal: %s.' % lower_first(act[0]['label'])
        if ctx['articles'] < 30 and not corro:
            main += ' Coverage is thin this cycle, so quiet may be unread rather than calm.'
        return main.strip()

    def build_executive_summary(self, ctx):
        parts = []
        corro = sorted({self.tw_plain(t)[0] for t in ctx['corro_ids'] if t not in ctx['green_ids']})
        busy = [self.vectors[v].get('plain') or self.vectors[v]['name'].lower()
                for v, lv in ctx['vector_levels'].items() if lv in ESCALATORY]
        if corro:
            parts.append('High-impact events confirmed by more than one outlet: ' + '; '.join(corro[:3]) + '.')
        if busy:
            parts.append('Reporting is busier than usual on ' + ', '.join(busy) + '.')
        if not corro and not busy:
            parts.append('%s reads quiet this cycle: no area is unusually busy and nothing high-impact is confirmed.'
                         % self.name)
        single = sorted({self.tw_plain(t)[0] for t in ctx['single_ids'] if t not in ctx['green_ids']})
        if single:
            parts.append('Single-outlet reports not yet corroborated: ' + ', '.join(single[:3]) + '.')
        if self.c.get('background'):
            parts.append(self.c['background'])
        return ' '.join(parts)

    def build_so_what(self, ctx):
        bullets = []
        covered_vectors = set()        # v1.0.1: an event bullet already speaks for its vector
        for rule in self.c.get('so_what_rules', []):
            ids = set(rule['tripwires'])
            hit = (ids & ctx['corro_ids']) or (ids & ctx['single_ids'] if rule.get('single') else set())
            if ids & ctx['corro_ids']:
                bullets.append({'bullet': rule['confirmed'], 'weight': rule.get('weight', 5.0)})
            elif ids & ctx['single_ids'] and rule.get('single'):
                bullets.append({'bullet': rule['single'], 'weight': rule.get('weight', 5.0) - 1.2})
            for t in hit:
                aid = (ctx['tw_by_id'].get(t) or {}).get('actor')
                if aid in self.actors:
                    covered_vectors.add(self.actors[aid]['vector'])
        d = ctx.get('drift')
        if d and d.get('band') in ('Contested', 'Drifting', 'Realigning'):
            bullets.append({'bullet': 'China and the US: ' + d['so_what_factor'], 'weight': 5.0})
        for vid, (w, text) in (self.c.get('vector_so_what') or {}).items():
            if ctx['vector_levels'].get(vid) in ESCALATORY and vid not in covered_vectors:
                bullets.append({'bullet': text, 'weight': w})
        for fn in (self.c.get('extra_so_what') or []):
            try:
                bullets.extend(fn(self, ctx) or [])
            except Exception as ex:
                self.log('extra so-what error: %s' % str(ex)[:100])
        if not bullets:
            bullets.append({'bullet': self.c.get('quiet_so_what', '%s reads quiet this cycle.' % self.name),
                            'weight': 1.0})
        # The standing structural So What always closes the list (the unasked question).
        for s in self.c.get('standing_so_what', []):
            bullets.append({'bullet': s, 'weight': 0.5, 'standing': True})
        bullets.sort(key=lambda b: -b['weight'])
        return bullets[:8]

    def alignment_drift(self, ctx):
        p = self.c.get('drift_profile')
        if not p:
            return None
        s = ctx['summaries']
        inroad = LEVEL_INT.get((s.get(p['inroad_actor']) or {}).get('level', 'low'), 0)
        counter = LEVEL_INT.get((s.get(p['counter_actor']) or {}).get('level', 'low'), 0)
        i_tw = [t for t in p['inroad_tripwires'] if t in ctx['corro_ids']]
        c_tw = [t for t in p['counter_tripwires'] if t in ctx['corro_ids']]
        inroad += len(i_tw)
        counter += len(c_tw)
        if inroad <= 1:
            band = 'US-anchored'
        elif inroad >= 2 and counter >= 2:
            band = 'Contested'
        elif inroad - counter >= 3 and inroad >= 4:
            band = 'Realigning'
        elif inroad - counter >= 2:
            band = 'Drifting'
        elif counter >= 2:
            band = 'Contested'
        else:
            band = 'US-anchored'
        meta = {'US-anchored': (1, '#38bdf8', 4), 'Contested': (2, '#f59e0b', 7),
                'Drifting': (3, '#f97316', 8), 'Realigning': (4, '#dc2626', 11)}[band]
        return {'id': 'bri_inroad_' + self.slug, 'country': self.slug, 'band': band,
                'inroad_power': 'China', 'incumbent_power': 'the US',
                'inroad_score': inroad, 'counter_score': counter, 'net': inroad - counter,
                'active_inroad_tripwires': i_tw, 'active_counter_tripwires': c_tw,
                'so_what_factor': p['so_what'][band],
                'leading_indicators': list(p['leading_indicators']),
                'disclaimer': ('A convergence / influence indicator, not a prediction of realignment. '
                               '%s keeps full agency over its partners.' % self.name),
                'level': meta[0], 'color': meta[1], 'priority': meta[2], 'icon': '🧭'}

    # ════════════════════════════════════════════════════════════════
    # FLASK
    # ════════════════════════════════════════════════════════════════
    def _local_force_ok(self):
        with self._lock:
            now = time.time()
            if now - self._last_forced[0] < FORCE_GAP_SECONDS:
                return False
            self._last_forced[0] = now
            return True

    def register(self, app, force_gate=None, start_background=True, warmup_seconds=180):
        from flask import jsonify, request
        slug = self.slug

        def _view():
            if request.method == 'OPTIONS':
                return '', 200
            try:
                force = request.args.get('refresh', request.args.get('force', 'false')).lower() in ('true', '1', 'yes')
                if force:
                    ok = force_gate('rhetoric/%s' % slug) if force_gate else True
                    force = ok and self._local_force_ok()
                return jsonify(self.scan(force=force))
            except Exception as ex:
                return jsonify({'success': False, 'country': slug, 'error': str(ex)[:200]}), 500

        def _debug():
            cached = redis_get(self.cache_key)
            return jsonify({
                'version': self.version, 'engine_version': __version__, 'cache_key': self.cache_key,
                'actors': len(self.actors), 'vectors': len(self.vectors),
                'rss_feeds': list(self.c.get('rss_feeds', {}).keys()),
                'google_queries': len(self.c.get('google_queries', [])),
                'gdelt_queries': sum(len(self.c.get(k, [])) for k in ('gdelt_en', 'gdelt_es', 'gdelt_fr', 'gdelt_pt')),
                'newsapi_configured': bool(NEWSAPI_KEY), 'brave_configured': bool(BRAVE_API_KEY),
                'redis_configured': bool(UPSTASH_REDIS_URL and UPSTASH_REDIS_TOKEN),
                'feedparser': FEEDPARSER_AVAILABLE, 'evidence_gate': EVIDENCE_GATE_AVAILABLE,
                'last_scan': (cached or {}).get('scanned_at'),
                'last_level': (cached or {}).get('theatre_level'),
                'source_counts': (cached or {}).get('source_counts'),
            })

        app.add_url_rule('/api/rhetoric/%s' % slug, 'rhetoric_%s' % slug, _view, methods=['GET', 'OPTIONS'])
        app.add_url_rule('/api/rhetoric/%s/debug' % slug, 'rhetoric_%s_debug' % slug, _debug, methods=['GET'])

        if start_background:
            def _loop():
                time.sleep(warmup_seconds)
                while True:
                    try:
                        self.scan(force=True)
                    except Exception as ex:
                        self.log('background scan error: %s' % str(ex)[:200])
                    time.sleep(SCAN_INTERVAL_HOURS * 3600)
            threading.Thread(target=_loop, daemon=True, name='%sRhetoricBG' % self.name).start()
        self.log('endpoints registered: /api/rhetoric/%s (+/debug)' % slug)
