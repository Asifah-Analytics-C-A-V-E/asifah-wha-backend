"""
Asifah Analytics -- WHA Actor Matrix v1.0.0
December 23, 2026

The Western Hemisphere sibling of the ME, Africa, Asia and Europe actor
matrices. A READER, NOT A SCANNER: every cell comes from a tracker that
already runs on this backend. Nothing here fetches the news, and nothing here
starts a scan.

THE QUESTION THIS BOARD ANSWERS
  IS WASHINGTON PRESSING ONE FRONT IN THE HEMISPHERE OR SEVERAL AT ONCE --
  AND WHERE ARE CHINA, RUSSIA AND IRAN BUYING IN?
  US -> Venezuela, Mexico, Panama, Cuba, Canada and Brazil are read side by side, next
  to the outside powers' footholds (Chinese ports, loans and lithium; Russian
  and Iranian patronage of Caracas and Havana; the Hizballah money network in
  the Tri-Border Area) and the region's armed groups pressing their own states.

KINDS
  pressure   who is pressing whom
  patron     who is backing whom (investment, loans, arms, diplomatic cover)
  dyad       rivalries and disputes where the tracker cannot split the two directions

WHERE THE CELLS COME FROM
  Shared-engine trackers (wha_rhetoric_engine): Argentina, Bolivia, Canada,
    Honduras, Mexico, Panama, Paraguay. rhetoric:<c>:latest ->
    actor_summaries[id].level, a word: low 0 / normal 1 / elevated 2 /
    high 3 / surge 4. (Volume tops out at elevated; high and surge need a
    warning trigger confirmed by 2+ outlets, so surge is a real L4.)
  Chile and Peru (own files, same words): actor_summaries[id].level.
  Venezuela and Cuba (own files): actors[id].escalation_level, an integer
    (keywords reach 2, a trigger confirmed by 2+ outlets reaches 4).
  Venezuela's vectors.essequibo_dispute (integer) for the Guyana dispute.
  hizballah_latam:summary -> countries[c].level (0-4). Its level 0 means
    "nothing reported -- this network is built to be quiet", so 0 is read as
    NOT SENSED here, never as calm.

TWO HONESTY RULES
  * Both sides named: for a spoke actor (a country-to-country relationship the
    engine trackers watch), engine v1.2.0 counts only reporting that names
    BOTH sides (pair_count). With none, and no warning trigger, the pair reads
    L0 -- the same quiet the spoke wheel shows.
  * The country's own level is the ceiling: a pair never reads above the
    tracker's own theatre_level (after the shared level gate), so a card
    cannot say L3 for a pair while its own page says L2. Capped cells say so.
  Nothing here asserts L5: every source caps at L4.

NOT A SOURCE
  The US tracker: it reads Washington's own branches, and its outbound_targets
  are mention counts, not levels. US pressure is read from each target
  country's own tracker instead.

ABSENCE-HONEST
  No tracker -> 'unread'. Tracker read but the actor absent -> 'not sensed'.
  Older than 48h -> 'stale'. None of these is ever L0.

ENDPOINTS
  /api/wha/actor-matrix                  all pairs + headline + So What lines
  /api/wha/actor-matrix?actor=mexico     pairs touching one card
  /api/wha/actor-matrix/debug            per tracker: what was read, what each pair uses

Cost: Redis reads only (~13 keys), cached 15 min. No external fetch, ever.
"""

import os
import json
import time
from datetime import datetime, timezone

import requests

MATRIX_VERSION = '1.4.0'   # Jan 1 2027: Nicaragua, also as a US front | 1.3.0 Dec 26 2026 (b): Brazil, also as a US front | 1.2.0 Dec 26 2026: Haiti, El Salvador and Colombia
CACHE_KEY = 'actor_matrix:wha:latest'
PREV_KEY = 'actor_matrix:wha:previous_levels'
CACHE_SEC = 15 * 60
STALE_HOURS = 48

UPSTASH_REDIS_URL = os.environ.get('UPSTASH_REDIS_URL') or os.environ.get('UPSTASH_REDIS_REST_URL')
UPSTASH_REDIS_TOKEN = os.environ.get('UPSTASH_REDIS_TOKEN') or os.environ.get('UPSTASH_REDIS_REST_TOKEN')

LADDER = {0: 'Monitoring', 1: 'Rhetoric', 2: 'Warning', 3: 'Confrontation',
          4: 'Coercion', 5: 'Active Conflict', 6: 'Red Line Breached'}
KIND_LABELS = {'pressure': 'Who is pressing whom',
               'patron': 'Who is backing whom',
               'dyad': 'Rivalries and disputes (both directions)'}

# The WHA trackers that carry actor levels (the US tracker is deliberately absent: see NOT A SOURCE).
DEFAULT_TRACKER_KEYS = {
    'argentina': 'rhetoric:argentina:latest', 'bolivia': 'rhetoric:bolivia:latest',
    'canada': 'rhetoric:canada:latest', 'chile': 'rhetoric:chile:latest',
    'brazil': 'rhetoric:brazil:latest', 'colombia': 'rhetoric:colombia:latest',
    'el_salvador': 'rhetoric:el_salvador:latest', 'haiti': 'rhetoric:haiti:latest',
    'cuba': 'rhetoric:cuba:latest', 'honduras': 'rhetoric:honduras:latest',
    'mexico': 'rhetoric:mexico:latest', 'panama': 'rhetoric:panama:latest',
    'paraguay': 'rhetoric:paraguay:latest', 'peru': 'rhetoric:peru:latest',
    'venezuela': 'rhetoric:venezuela:latest', 'nicaragua': 'rhetoric:nicaragua:latest',
    'hizballah': 'hizballah_latam:summary',
}

# The words the WHA trackers use for actor levels (wha_rhetoric_engine LEVEL_NAMES, Chile, Peru).
WORDS = {'low': 0, 'normal': 1, 'elevated': 2, 'high': 3, 'surge': 4}
CAP = 4   # nothing here asserts L5

US, MX, PA, CU, VE, CA, CN, RU, IR = '🇺🇸', '🇲🇽', '🇵🇦', '🇨🇺', '🇻🇪', '🇨🇦', '🇨🇳', '🇷🇺', '🇮🇷'
AR, BO, CL, HN, PY, PE, BR, GB, GY, TW = '🇦🇷', '🇧🇴', '🇨🇱', '🇭🇳', '🇵🇾', '🇵🇪', '🇧🇷', '🇬🇧', '🇬🇾', '🇹🇼'
HT, SV, DO, UN = '🇭🇹', '🇸🇻', '🇩🇴', '🇺🇳'
CO, IL = '🇨🇴', '🇮🇱'
NI, CR = '🇳🇮', '🇨🇷'
GROUP = '💀'

CARD_IDS = ['argentina', 'bolivia', 'brazil', 'canada', 'chile', 'colombia', 'cuba', 'el_salvador', 'haiti',
            'honduras', 'mexico', 'nicaragua', 'panama', 'paraguay', 'peru', 'us', 'venezuela']
CARD_ALIASES = {'usa': 'us', 'united_states': 'us', 'unitedstates': 'us'}


def _P(pid, kind, actor, a_flag, target, t_flag, keys, sources, theatre, note=''):
    return {'id': pid, 'kind': kind, 'actor': actor, 'actor_flag': a_flag, 'target': target,
            'target_flag': t_flag, 'keys': keys, 'sources': sources, 'theatre': theatre, 'note': note}


# Source forms:
#   ('actor', tracker, actor_id)          actors[id] / actor_summaries[id] -> level | escalation_level
#   ('actor', tracker, actor_id, 'pair')  the same, under the both-sides-named rule (engine spoke actors)
#   ('path', tracker, 'a.b', 'int4')      an integer field, capped at L4
#   ('path', tracker, 'a.b', 'int4nz')    the same, but 0 means "nothing reported" -> not sensed

# The US fronts: the core question counts how many are hot at once.
US_FRONTS = ['us>venezuela', 'us>mexico', 'us>panama', 'us>cuba', 'us>canada', 'us>brazil', 'us>nicaragua']
FRONT_LABELS = {'us>venezuela': 'Venezuela', 'us>mexico': 'Mexico', 'us>panama': 'Panama',
                'us>cuba': 'Cuba', 'us>canada': 'Canada', 'us>brazil': 'Brazil',
                'us>nicaragua': 'Nicaragua'}
OUTSIDE_POWERS = ('china>', 'china<>', 'russia>', 'iran>', 'hizballah>')

PAIRS = [
    # ---------------- WASHINGTON'S FRONTS (the core question) ----------------
    _P('us>venezuela', 'pressure', 'United States', US, 'Venezuela (transition plan · sanctions · force posture)', VE,
       ['venezuela', 'us'],
       [('actor', 'venezuela', 'us_government'), ('actor', 'venezuela', 'us_sanctions_regulatory'),
        ('actor', 'venezuela', 'us_military_posture')], 'venezuela',
       note='Read from the Venezuela tracker: the White House and State, Treasury sanctions, and US military posture.'),
    _P('us>mexico', 'pressure', 'United States', US, 'Mexico (cartels · tariffs · the border)', MX, ['mexico', 'us'],
       [('actor', 'mexico', 'us_security', 'pair'), ('actor', 'mexico', 'us_trade')], 'mexico',
       note='Cartel terrorist designations give Washington a legal hook for force; tariffs and USMCA are the trade lever.'),
    _P('us>panama', 'pressure', 'United States', US, 'Panama (the canal · sovereignty)', PA, ['panama', 'us'],
       [('actor', 'panama', 'us_panama', 'pair')], 'panama',
       note='Washington\'s canal campaign: the Belt and Road exit, the security MOU, the annulled Hutchison concessions.'),
    _P('us>cuba', 'pressure', 'United States', US, 'Cuba (sanctions · force posture)', CU, ['cuba', 'us'],
       [('actor', 'cuba', 'us_government'), ('actor', 'cuba', 'us_sanctions_regulatory'),
        ('actor', 'cuba', 'us_military_posture')], 'cuba'),
    _P('us>brazil', 'pressure', 'United States', US, 'Brazil (tariffs · the terrorist label on gangs)', BR, ['brazil', 'us'],
       [('actor', 'brazil', 'us_brazil', 'pair'), ('actor', 'brazil', 'us_security')], 'brazil',
       note='Extra US tariffs of up to 37.5% since July 2026. Ambassadors and talks came back in December, and the tariffs stay.'),
    _P('us>canada', 'pressure', 'United States', US, 'Canada (tariffs · "51st state")', CA, ['canada', 'us'],
       [('actor', 'canada', 'us_trade', 'pair'), ('actor', 'canada', 'us_security')], 'canada',
       note='The closest ally as a pressure target: tariffs since August 2026 and sovereignty talk.'),

    # ---------------- ARMED GROUPS PRESSING THEIR OWN STATES ----------------
    _P('cartels>mexico', 'pressure', 'Cartels (Sinaloa · CJNG)', GROUP, 'Mexico (the state)', MX, ['mexico'],
       [('actor', 'mexico', 'cartels')], 'mexico'),
    _P('gangs>honduras', 'pressure', 'Gangs & cocaine networks (MS-13 · Barrio 18)', GROUP, 'Honduras (the state)', HN,
       ['honduras'],
       [('actor', 'honduras', 'gangs_security'), ('actor', 'honduras', 'narco')], 'honduras'),
    _P('gangs>haiti', 'pressure', 'Gangs (Viv Ansanm)', GROUP, 'Haiti (the capital · the July 18 vote)', HT, ['haiti'],
       [('actor', 'haiti', 'gangs')], 'haiti',
       note='Gangs hold about half of Port-au-Prince. The vote on July 18, 2027 needs those streets.'),
    _P('groups>colombia', 'pressure', 'Armed groups (Clan del Golfo · ELN · FARC dissidents)', GROUP, 'Colombia (the state)', CO, ['colombia'],
       [('actor', 'colombia', 'attacks'), ('actor', 'colombia', 'eln'), ('actor', 'colombia', 'farc_dissidents'),
        ('actor', 'colombia', 'clan_del_golfo')], 'colombia',
       note='Seven organized groups, about 29,000 members on the army count of July 2026. Drones are their new weapon.'),
    _P('gangs>brazil', 'pressure', 'Gangs (PCC · Comando Vermelho)', GROUP, 'Brazil (the state)', BR, ['brazil'],
       [('actor', 'brazil', 'pcc_cv')], 'brazil',
       note='Gang fights with each other stay at L2. Attacks on the state in several places, or a raid with 20 or more dead, lift Brazil to L3.'),
    _P('pcc>paraguay', 'pressure', 'PCC & organised crime', GROUP, 'Paraguay (border cities · prisons)', PY,
       ['paraguay'],
       [('actor', 'paraguay', 'pcc_crime')], 'paraguay',
       note='Brazil\'s PCC in Paraguay\'s border cities and prisons.'),
    _P('sendero>peru', 'pressure', 'Sendero remnants & VRAEM narco', GROUP, 'Peru (the state)', PE, ['peru'],
       [('actor', 'peru', 'vraem_sendero')], 'peru'),
    _P('hizballah>tba', 'pressure', 'Hizballah (Iran-linked finance network)', '🏴',
       'The Tri-Border Area & Venezuela', PY, ['paraguay', 'argentina', 'brazil', 'venezuela'],
       [('path', 'hizballah', 'countries.paraguay.level', 'int4nz'),
        ('path', 'hizballah', 'countries.argentina.level', 'int4nz'),
        ('path', 'hizballah', 'countries.brazil.level', 'int4nz'),
        ('path', 'hizballah', 'countries.venezuela.level', 'int4nz'),
        ('actor', 'paraguay', 'tba_hizballah', 'pair'), ('actor', 'argentina', 'security_iran', 'pair'),
        ('actor', 'venezuela', 'hizballah_vz_signals')], 'paraguay',
       note='Mostly crime and money: the So What is money flowing to Lebanon, not local attack risk.'),

    # ---------------- OUTSIDE POWERS BACKING CARACAS AND HAVANA ----------------
    _P('russia>venezuela', 'patron', 'Russia', RU, 'Venezuela (debt · oil · advisers)', VE, ['venezuela'],
       [('actor', 'venezuela', 'russia_vz_axis')], 'venezuela'),
    _P('china>venezuela', 'patron', 'China', CN, 'Venezuela (oil-for-loans · CNPC)', VE, ['venezuela'],
       [('actor', 'venezuela', 'china_vz_axis')], 'venezuela'),
    _P('iran>venezuela', 'patron', 'Iran', IR, 'Venezuela (gasoline · gold · drones)', VE, ['venezuela'],
       [('actor', 'venezuela', 'iran_vz_axis')], 'venezuela'),
    _P('russia>cuba', 'patron', 'Russia', RU, 'Cuba (oil · credit · port calls)', CU, ['cuba'],
       [('actor', 'cuba', 'russia_cuba_axis')], 'cuba'),
    _P('china>cuba', 'patron', 'China', CN, 'Cuba (credit · listening posts)', CU, ['cuba'],
       [('actor', 'cuba', 'china_cuba_axis')], 'cuba'),
    _P('iran>cuba', 'patron', 'Iran', IR, 'Cuba', CU, ['cuba'],
       [('actor', 'cuba', 'iran_cuba_axis')], 'cuba'),

    # ---------------- CHINA AND RUSSIA: PORTS, LOANS, LITHIUM ----------------
    _P('china>peru', 'patron', 'China', CN, 'Peru (Chancay port · mining)', PE, ['peru'],
       [('actor', 'peru', 'china_peru')], 'peru'),
    _P('china>argentina', 'patron', 'China', CN, 'Argentina (yuan swap · space station · soy)', AR, ['argentina'],
       [('actor', 'argentina', 'china_argentina', 'pair')], 'argentina'),
    _P('china>chile', 'patron', 'China', CN, 'Chile (lithium · copper)', CL, ['chile'],
       [('actor', 'chile', 'china_chile')], 'chile'),
    _P('china>brazil', 'patron', 'China', CN, 'Brazil (soy · iron ore · rare earths)', BR, ['brazil'],
       [('actor', 'brazil', 'china_brazil', 'pair')], 'brazil',
       note='China took 28.5% of Brazil\'s trade from January to November 2026. The United States took 10%.'),
    _P('china>colombia', 'patron', 'China', CN, 'Colombia (Bogotá metro · imports · Belt and Road)', CO, ['colombia'],
       [('actor', 'colombia', 'china_colombia', 'pair')], 'colombia',
       note='China sold Colombia more than the United States did from January to September 2026.'),
    _P('china>bolivia', 'patron', 'China', CN, 'Bolivia (loans · lithium contract)', BO, ['bolivia'],
       [('actor', 'bolivia', 'china_bolivia', 'pair')], 'bolivia'),
    _P('russia>bolivia', 'patron', 'Russia (Rosatom)', RU, 'Bolivia (lithium · nuclear centre)', BO, ['bolivia'],
       [('actor', 'bolivia', 'russia_bolivia', 'pair')], 'bolivia'),
    _P('russia>honduras', 'patron', 'Russia', RU, 'Honduras (small diplomatic spoke)', HN, ['honduras'],
       [('actor', 'honduras', 'russia_honduras', 'pair')], 'honduras',
       note='Small and diplomatic so far; kept in case it grows.'),

    # ---------------- WHO HOLDS THE GROUND IN HAITI ----------------
    _P('el_salvador>haiti', 'patron', 'El Salvador', SV, 'Haiti (2,000+ soldiers in the fight)', HT, ['haiti', 'el_salvador'],
       [('actor', 'haiti', 'el_salvador_force', 'pair')], 'haiti',
       note='If Bukele\'s troops leave before July 18, 2027, someone else must hold those streets for the vote.'),
    _P('un>haiti', 'patron', 'The UN-backed force', UN, 'Haiti (a little over half of 5,500 in place)', HT, ['haiti'],
       [('actor', 'haiti', 'un_force')], 'haiti',
       note='The mandate ends on March 31, 2027 unless the Security Council extends it.'),

    # ---------------- DISPUTES (both directions) ----------------
    _P('gangs<>el_salvador', 'dyad', 'Haiti\'s gangs', GROUP, 'El Salvador (its army in Port-au-Prince)', SV, ['el_salvador'],
       [('actor', 'el_salvador', 'haiti_mission', 'pair')], 'el_salvador',
       note='The fight is in Haiti, not in El Salvador. Four Salvadoran technicians are still missing.'),
    _P('dominican_republic<>haiti', 'dyad', 'Dominican Republic', DO, 'Haiti (the border · deportations)', HT, ['haiti'],
       [('actor', 'haiti', 'dominican_republic', 'pair')], 'haiti',
       note='About 380,000 deportations from January to November 2026 by the Dominican count, and 10,000 soldiers on the border since October.'),
    _P('china<>panama', 'dyad', 'China', CN, 'Panama (the ports fight)', PA, ['panama'],
       [('actor', 'panama', 'china_panama', 'pair')], 'panama',
       note='Panama left the Belt and Road and annulled the Hutchison concessions; Beijing warned of a "heavy price".'),
    _P('china<>mexico', 'dyad', 'China', CN, 'Mexico (goods routed to the US · tariffs)', MX, ['mexico'],
       [('actor', 'mexico', 'china_mexico', 'pair')], 'mexico'),
    _P('china<>canada', 'dyad', 'China', CN, 'Canada (EV and canola tariffs · the truce)', CA, ['canada'],
       [('actor', 'canada', 'china_canada', 'pair')], 'canada'),
    _P('china<>honduras', 'dyad', 'China ↔ Taiwan', CN, 'Honduras (the recognition review)', HN, ['honduras'],
       [('actor', 'honduras', 'china_honduras', 'pair')], 'honduras'),
    _P('china<>paraguay', 'dyad', 'China ↔ Taiwan', TW, 'Paraguay (Taiwan\'s last South American ally)', PY,
       ['paraguay'],
       [('actor', 'paraguay', 'taiwan_china', 'pair')], 'paraguay'),
    _P('venezuela<>colombia', 'dyad', 'Venezuela', VE, 'Colombia (the ELN border)', CO, ['venezuela', 'colombia'],
       [('actor', 'colombia', 'venezuela_border')], 'colombia',
       note='The ELN lives on both sides. The two governments now both fight it, and a strike on one side can push fighters to the other.'),
    _P('venezuela<>guyana', 'dyad', 'Venezuela', VE, 'Guyana (the Essequibo claim)', GY, ['venezuela'],
       [('actor', 'venezuela', 'essequibo_guyana_dispute'),
        ('path', 'venezuela', 'vectors.essequibo_dispute', 'int4')], 'venezuela'),
    _P('uk<>argentina', 'dyad', 'United Kingdom', GB, 'Argentina (the Falklands / Malvinas)', AR, ['argentina'],
       [('actor', 'argentina', 'uk_falklands')], 'argentina'),
    _P('brazil<>paraguay', 'dyad', 'Brazil', BR, 'Paraguay (Itaipú · the river)', PY, ['paraguay', 'brazil'],
       [('actor', 'paraguay', 'itaipu_brazil')], 'paraguay'),

    # ---------------- WASHINGTON AS PARTNER ----------------
    _P('us>argentina', 'patron', 'United States', US, 'Argentina (Treasury swap · Ushuaia)', AR, ['argentina'],
       [('actor', 'argentina', 'us_argentina', 'pair')], 'argentina'),
    _P('us>nicaragua', 'pressure', 'United States', US, 'Nicaragua (emergency measures · tariffs · prisoners)', NI, ['nicaragua', 'us'],
       [('actor', 'nicaragua', 'us_nicaragua', 'pair')], 'nicaragua',
       note='US words on Nicaragua move in steps: prisoners first, then warnings, then force.'),
    _P('china>nicaragua', 'patron', 'China', CN, 'Nicaragua (mines · loans · the Punta Huete runway)', NI, ['nicaragua'],
       [('actor', 'nicaragua', 'china_nicaragua', 'pair')], 'nicaragua'),
    _P('russia>nicaragua', 'patron', 'Russia', RU, 'Nicaragua (military advisers · police training)', NI, ['nicaragua'],
       [('actor', 'nicaragua', 'russia_nicaragua', 'pair')], 'nicaragua'),
    _P('cuba>nicaragua', 'patron', 'Cuba', CU, 'Nicaragua (shared advisers · the last close friend)', NI, ['nicaragua', 'cuba'],
       [('actor', 'nicaragua', 'cuba_nicaragua')], 'nicaragua',
       note='This pair is an alliance. It lights when people, advisers or migrants move between the two.'),
    _P('nicaragua<>costa_rica', 'dyad', 'Nicaragua', NI, 'Costa Rica (exiles · gold at Crucitas · the San Juan)', CR, ['nicaragua'],
       [('actor', 'nicaragua', 'costa_rica')], 'nicaragua'),
    _P('nicaragua<>colombia', 'dyad', 'Nicaragua', NI, 'Colombia (the sea border off San Andrés)', CO, ['nicaragua', 'colombia'],
       [('actor', 'nicaragua', 'colombia_nicaragua')], 'nicaragua'),
    _P('us>honduras', 'patron', 'United States', US, 'Honduras (Soto Cano · deportations)', HN, ['honduras'],
       [('actor', 'honduras', 'us_honduras', 'pair')], 'honduras'),
    _P('us>haiti', 'patron', 'United States', US, 'Haiti (supply flights · sanctions · deportations)', HT, ['haiti'],
       [('actor', 'haiti', 'us_haiti', 'pair')], 'haiti'),
    _P('us>el_salvador', 'patron', 'United States', US, 'El Salvador (deportees · prison deal · tariffs)', SV, ['el_salvador'],
       [('actor', 'el_salvador', 'us_el_salvador', 'pair')], 'el_salvador'),
    _P('us>colombia', 'patron', 'United States', US, 'Colombia (training · intelligence · trade)', CO, ['colombia'],
       [('actor', 'colombia', 'us_colombia', 'pair')], 'colombia',
       note='A US strike that Bogotá approves is support. A strike without that approval is an attack, and the Colombia page says so.'),
    _P('us>paraguay', 'patron', 'United States', US, 'Paraguay (counter-narcotics · Tri-Border)', PY, ['paraguay'],
       [('actor', 'paraguay', 'us_paraguay', 'pair')], 'paraguay'),
    _P('us>bolivia', 'patron', 'United States', US, 'Bolivia (the reset · DEA return)', BO, ['bolivia'],
       [('actor', 'bolivia', 'us_bolivia', 'pair')], 'bolivia'),
    _P('us>peru', 'patron', 'United States', US, 'Peru (INL · SOUTHCOM · the FTA)', PE, ['peru'],
       [('actor', 'peru', 'us_peru')], 'peru'),
    _P('us>chile', 'patron', 'United States', US, 'Chile (minerals · SOUTHCOM · the FTA)', CL, ['chile'],
       [('actor', 'chile', 'us_chile')], 'chile'),
]

COVERAGE_GAPS = [
    'The US tracker is not a source here: it reads Washington\'s own branches, and its outbound targets are '
    'mention counts, not levels. US pressure is read from each target country\'s own tracker.',
]


# ----------------------------------------------------------------------------
# REDIS
# ----------------------------------------------------------------------------
def _rget(key):
    if not (UPSTASH_REDIS_URL and UPSTASH_REDIS_TOKEN):
        return None
    try:
        r = requests.get(f'{UPSTASH_REDIS_URL}/get/{key}',
                         headers={'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}'}, timeout=6)
        res = r.json().get('result')
        return json.loads(res) if res else None
    except Exception as e:
        print(f'[WHA Matrix] Redis get {key}: {str(e)[:100]}')
        return None


def _rset(key, value, ttl=7 * 86400):
    if not (UPSTASH_REDIS_URL and UPSTASH_REDIS_TOKEN):
        return False
    try:
        r = requests.post(UPSTASH_REDIS_URL, headers={'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}'},
                          json=['SET', key, json.dumps(value, default=str), 'EX', str(ttl)], timeout=8)
        return r.status_code == 200
    except Exception as e:
        print(f'[WHA Matrix] Redis set {key}: {str(e)[:100]}')
        return False


def _tracker_keys():
    return dict(DEFAULT_TRACKER_KEYS)


# ----------------------------------------------------------------------------
# READING
# ----------------------------------------------------------------------------
def _num(v):
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return max(0, min(6, int(v)))
    if isinstance(v, str):
        s = v.strip().lower()
        if s.lstrip('-').isdigit():
            return max(0, min(6, int(s)))
        if s in WORDS:
            return WORDS[s]
    return None


def _path(raw, dotted):
    cur = raw
    for part in dotted.split('.'):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


def _age_hours(ts):
    if not ts:
        return None
    try:
        dt = datetime.fromisoformat(str(ts).replace('Z', '+00:00'))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - dt).total_seconds() / 3600
    except Exception:
        return None


def read_trackers(redis_get=None):
    """{tracker: {'raw', 'scanned_at', 'freshness', 'degraded', 'theatre'}}, and the trackers not found."""
    rget = redis_get or _rget
    out, missing = {}, []
    for th, key in _tracker_keys().items():
        try:
            raw = rget(key)
        except Exception:
            raw = None
        if isinstance(raw, dict) and raw and not raw.get('pending'):
            ts = (raw.get('scanned_at') or raw.get('last_updated') or raw.get('cached_at')
                  or raw.get('timestamp') or '')
            age = _age_hours(ts)
            degraded = raw.get('thin_read') if 'thin_read' in raw else raw.get('sensing_degraded')
            theatre = raw.get('theatre_level')
            theatre = None if isinstance(theatre, bool) or not isinstance(theatre, (int, float)) else int(theatre)
            out[th] = {'raw': raw, 'scanned_at': ts,
                       'freshness': 'stale' if (age is not None and age > STALE_HOURS) else 'live',
                       'degraded': bool(degraded), 'theatre': theatre}
        else:
            missing.append(th)
    return out, missing


def _actor_record(raw, sid):
    for block in ('actor_summaries', 'actors'):
        b = raw.get(block)
        if isinstance(b, dict) and isinstance(b.get(sid), dict):
            return b[sid]
    return None


def _has_trigger(rec):
    for t in rec.get('tripwires') or []:
        if isinstance(t, dict) and t.get('grade') in ('corroborated', 'single_source'):
            return True
    return False


def _read_source(src, trackers):
    """-> (state, level, tracker, detail, extra). state: read | absent | unread | stale."""
    kind, th = src[0], src[1]
    t = trackers.get(th)
    if not t:
        return 'unread', None, th, '', {}
    if t['freshness'] == 'stale':
        return 'stale', None, th, '', {}
    raw = t['raw']
    if kind == 'actor':
        sid = src[2]
        rec = _actor_record(raw, sid)
        if rec is None:
            return 'absent', None, th, sid, {}
        lv = _num(rec.get('level'))
        if lv is None:
            lv = _num(rec.get('escalation_level'))
        if lv is None:
            return 'absent', None, th, sid, {}
        lv = min(CAP, lv)
        detail = f'actor:{sid}'
        extra = {}
        if len(src) > 3 and src[3] == 'pair' and 'pair_count' in rec:
            try:
                n = int(rec.get('pair_count') or 0)
            except (TypeError, ValueError):
                n = 0
            extra['pair_count'] = n
            if n == 0 and not _has_trigger(rec):
                lv, detail = 0, f'actor:{sid} · no reporting named both sides'
            else:
                detail = f'actor:{sid} · {n} items naming both sides'
        return 'read', lv, th, detail, extra
    if kind == 'path':
        v = _path(raw, src[2])
        n = _num(v) if not isinstance(v, str) or v.strip().lstrip('-').isdigit() else None
        if n is None:
            return 'absent', None, th, src[2], {}
        if src[3] == 'int4nz' and n == 0:
            return 'absent', None, th, f'{src[2]} (nothing reported)', {}
        return 'read', min(CAP, n), th, src[2], {}
    return 'absent', None, th, '', {}


def read_pair(pair, trackers):
    best, states = None, []
    for src in pair['sources']:
        state, lv, th, detail, extra = _read_source(src, trackers)
        states.append((state, th))
        if state != 'read':
            continue
        t = trackers.get(th) or {}
        ceiling = t.get('theatre')
        capped = min(lv, ceiling) if isinstance(ceiling, int) else lv
        cand = {'level': capped, 'raw_level': lv, 'tracker': th, 'detail': detail,
                'capped': capped < lv, 'degraded_scan': bool(t.get('degraded'))}
        if cand['capped']:
            cand['detail'] = f"{detail} · capped at the country's own L{ceiling}"
        cand.update(extra)
        if best is None or cand['level'] > best['level']:
            best = cand
    cell = {k: pair[k] for k in ('id', 'kind', 'actor', 'actor_flag', 'target', 'target_flag', 'keys', 'theatre', 'note')}
    cell['kind_label'] = KIND_LABELS[pair['kind']]
    read_from = sorted({th for s, th in states if s == 'read'})
    clean_read = any(s == 'read' and not trackers.get(th, {}).get('degraded') for s, th in states)
    if best and (best['level'] > 0 or clean_read):
        cell.update(state='read', level=best['level'], word=LADDER[best['level']], source=best,
                    under_read=best['degraded_scan'])
    elif best:
        cell.update(state='under_read', level=None, word='Under-read', under_read=True,
                    source={'trackers_read': read_from, 'reason': 'sources degraded this cycle and nothing sensed'})
    elif any(s == 'absent' for s, _ in states):
        cell.update(state='not_sensed', level=None, word='Not sensed', under_read=False,
                    source={'trackers_read': sorted({th for s, th in states if s == 'absent'}),
                            'reason': 'tracker read; this field absent'})
    elif any(s == 'stale' for s, _ in states):
        cell.update(state='stale', level=None, word='Stale', under_read=False,
                    source={'trackers_stale': sorted({th for s, th in states if s == 'stale'})})
    else:
        cell.update(state='unread', level=None, word='Unread', under_read=False,
                    source={'trackers_missing': sorted({th for s, th in states if s == 'unread'})})
    return cell


# ----------------------------------------------------------------------------
# SO WHAT
# ----------------------------------------------------------------------------
def _name(c):
    return f"{c['actor']} → {c['target']}"


def _short(c):
    return f"{c['actor']} → {c['target'].split(' (')[0]}"


def build_lines(cells, prev):
    lines = []
    by = {c['id']: c for c in cells}
    read = [c for c in cells if c['state'] == 'read']

    # THE CORE QUESTION: how many US fronts are hot at once?
    present = [i for i in US_FRONTS if i in by]
    fronts = [by[i] for i in present if by[i]['state'] == 'read']
    hot = [c for c in fronts if c['level'] >= 3]
    blind = [by[i] for i in present if by[i]['state'] != 'read']
    if present and len(fronts) * 2 < len(present):
        lines.append(f"Only {len(fronts)} of {len(present)} US fronts were read this cycle -- too few to say whether "
                     "Washington is pressing one front or several. Read the gaps below as blind spots, not calm."
                     + (" Of those read, hot (L3+): " + ', '.join(f"{FRONT_LABELS[c['id']]} L{c['level']}" for c in hot)
                        if hot else ''))
    elif len(hot) >= 2:
        lines.append(f"Washington is pressing {len(hot)} fronts in the hemisphere at once ("
                     + ', '.join(f"{FRONT_LABELS[c['id']]} L{c['level']}" for c in hot)
                     + ") -- several capitals bargaining with the same government in the same weeks.")
    elif len(hot) == 1:
        h = hot[0]
        lines.append(f"US pressure in the hemisphere is concentrated on {FRONT_LABELS[h['id']]} (L{h['level']}); "
                     "the other US fronts read at L2 or below -- one front at a time.")
    elif fronts:
        lines.append('No US front above L2 this cycle -- '
                     + ', '.join(f"{FRONT_LABELS[c['id']]} L{c['level']}" for c in fronts) + '.')
    if blind:
        lines.append('US fronts not read this cycle: '
                     + ', '.join(f"{FRONT_LABELS[c['id']]} ({c['word'].lower()})" for c in blind)
                     + ' -- a gap in the sensor, not a quiet front.')

    # The outside powers: where China, Russia, Iran and Hizballah are busiest
    outside = sorted([c for c in read if c['id'].startswith(OUTSIDE_POWERS) and c['level'] >= 2],
                     key=lambda c: -c['level'])
    if outside:
        lines.append('Outside powers busiest this cycle: '
                     + '; '.join(f"{_short(c)} L{c['level']}" for c in outside[:4])
                     + ' -- where outside powers are most active in the hemisphere.')

    # Armed groups pressing their own states
    groups = [c for c in read if c['actor_flag'] == GROUP and c['level'] >= 3]
    if groups:
        lines.append('Armed groups pressing the state at L3+: '
                     + '; '.join(f"{_short(c)} L{c['level']}" for c in groups) + '.')

    if read:
        top = max(c['level'] for c in read)
        tops = [c for c in read if c['level'] == top]
        if top >= 3:
            lines.append(f"Highest pressure in the hemisphere: {'; '.join(_name(c) for c in tops[:3])} at L{top} {LADDER[top]}.")

    moved = [f"{_name(x)} (L{prev[x['id']]}→L{x['level']})" for x in read
             if isinstance((prev or {}).get(x['id']), int) and x['level'] - prev[x['id']] >= 2]
    if moved:
        lines.append('Sharp moves since the last read: ' + '; '.join(moved[:3]) + '.')
    under = [x for x in cells if x.get('under_read')]
    gaps = [x for x in cells if x['state'] != 'read']
    if gaps or under:
        lines.append(f"{len(gaps)} of {len(cells)} pairs not read this cycle"
                     + (f"; {len(under)} read on degraded sources" if under else '')
                     + ' -- shown as gaps, not as calm.')
    return lines[:7]


def _headline(cells):
    read = [c for c in cells if c['state'] == 'read']
    head = max(read, key=lambda c: c['level']) if read else None
    return ({'pair': _name(head), 'level': head['level'], 'word': head['word'], 'kind': head['kind']}
            if head else None)


def build_matrix(redis_get, redis_set, trackers=None, missing=None):
    if trackers is None:
        trackers, missing = read_trackers(redis_get)
    cells = [read_pair(p, trackers) for p in PAIRS]
    try:
        prev = redis_get(PREV_KEY) or {}
    except Exception:
        prev = {}
    if not isinstance(prev, dict):
        prev = {}
    for c in cells:
        p = prev.get(c['id'])
        c['previous_level'] = p if isinstance(p, int) else None
        c['delta'] = (c['level'] - p) if (c['state'] == 'read' and isinstance(p, int)) else None
    read = [c for c in cells if c['state'] == 'read']
    fronts = [c for c in cells if c['id'] in US_FRONTS and c['state'] == 'read']
    payload = {
        'success': True, 'version': MATRIX_VERSION, 'region': 'wha',
        'built_at': datetime.now(timezone.utc).isoformat(),
        'question': ('Is Washington pressing one front in the hemisphere or several at once -- and where are '
                     'China, Russia and Iran buying in?'),
        'headline': _headline(cells),
        'us_fronts': {'read': len(fronts), 'hot': sum(1 for c in fronts if c['level'] >= 3),
                      'levels': {c['id']: c['level'] for c in fronts},
                      'not_read': [i for i in US_FRONTS if i not in {c['id'] for c in fronts}]},
        'front_labels': FRONT_LABELS,
        'pairs': cells,
        'kinds': KIND_LABELS,
        'lines': build_lines(cells, prev),
        'trackers_read': sorted(trackers), 'trackers_missing': sorted(missing or []),
        'trackers_degraded': sorted(t for t, v in trackers.items() if v.get('degraded')),
        'coverage': {'tracked_countries': sorted(k for k in _tracker_keys() if k != 'hizballah'),
                     'gaps': COVERAGE_GAPS},
        'method': ('Each pair reads the WHA trackers that watch it and takes the highest reading, never above the '
                   'country\'s own level. A country-to-country spoke counts only reporting that names both sides. '
                   'Nothing here asserts L5, and nothing is scanned separately. Unread, stale and not-sensed pairs '
                   'are gaps, never L0.'),
    }
    if read:
        try:
            redis_set(PREV_KEY, {c['id']: c['level'] for c in read})
        except Exception:
            pass
    return payload


def filter_for_actor(payload, actor):
    a = CARD_ALIASES.get(actor, actor)
    pairs = [c for c in payload.get('pairs', []) if a in c['keys']]
    out = dict(payload)
    out['pairs'], out['actor'] = pairs, a
    out['headline'] = _headline(pairs)
    out['lines'] = build_lines(pairs, {c['id']: c.get('previous_level') for c in pairs}) if pairs else []
    return out


# ----------------------------------------------------------------------------
# FLASK
# ----------------------------------------------------------------------------
def register_wha_actor_matrix(app):
    from flask import jsonify, request
    _mem = {'payload': None, 'at': 0}

    def current():
        if _mem['payload'] and time.time() - _mem['at'] < CACHE_SEC:
            return _mem['payload']
        cached = _rget(CACHE_KEY)
        if isinstance(cached, dict) and cached.get('version') == MATRIX_VERSION \
                and time.time() - cached.get('_at', 0) < CACHE_SEC:
            _mem.update(payload=cached, at=cached['_at'])
            return cached
        payload = build_matrix(_rget, _rset)
        payload['_at'] = time.time()
        _rset(CACHE_KEY, payload, ttl=CACHE_SEC * 4)
        _mem.update(payload=payload, at=time.time())
        return payload

    def api_matrix():
        try:
            data = current()
            actor = (request.args.get('actor') or '').strip().lower()
            return jsonify(filter_for_actor(data, actor) if actor else data)
        except Exception as e:
            return jsonify({'success': False, 'version': MATRIX_VERSION, 'state': 'unread',
                            'error': f'{type(e).__name__}: {str(e)[:200]}', 'pairs': []}), 200

    def api_debug():
        try:
            trackers, missing = read_trackers()
        except Exception as e:
            return jsonify({'error': f'{type(e).__name__}: {e}'}), 200
        rows = {}
        for th, t in trackers.items():
            used, absent = set(), []
            for p in PAIRS:
                for s in p['sources']:
                    if s[1] != th:
                        continue
                    used.add(f'{s[0]}:{s[2]}')
                    if _read_source(s, trackers)[0] == 'absent':
                        absent.append(f"{p['id']} <- {s[0]}:{s[2]}")
            rows[th] = {'scanned_at': t['scanned_at'], 'freshness': t['freshness'], 'degraded': t['degraded'],
                        'theatre_level': t['theatre'], 'fields_used': sorted(used), 'expected_but_absent': absent}
        return jsonify({'version': MATRIX_VERSION, 'trackers': rows, 'missing': missing,
                        'pairs_by_source': {p['id']: [':'.join(str(x) for x in s) for s in p['sources']]
                                            for p in PAIRS}})

    app.add_url_rule('/api/wha/actor-matrix', 'wha_actor_matrix', api_matrix, methods=['GET'])
    app.add_url_rule('/api/wha/actor-matrix/debug', 'wha_actor_matrix_debug', api_debug, methods=['GET'])
    print(f"[WHA Matrix] ✅ /api/wha/actor-matrix (+ /debug) -- {len(PAIRS)} pairs, reader only")
