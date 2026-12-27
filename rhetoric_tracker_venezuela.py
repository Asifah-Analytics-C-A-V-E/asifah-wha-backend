"""
Venezuela Rhetoric Tracker — v1.2.0 (Dec 6 2026)   [v1.1.0 Nov 4 2026; v1.0.0 May 21 2026]

v1.2.0 (Dec 6 2026) -- THE NEW PLUMBING (wha_discipline + wha_ripples)
  * VOICE-OF: Russian, Chinese and Iranian state media are listed in
    voice_of_lane, never scored. teleSUR stays in the pool (Venezuela's own
    state voice is part of what the tracker reads).
  * RIPPLES + UNASKED: ripple_map / ripples_lit / unasked_question.
  * The Hizballah wheel spoke (spoke:hizballah:venezuela) is now written by
    hizballah_latam 1.1.0, which folds in this tracker's Margarita node.

Hybrid command-node + absorber tracker for Venezuela.
First tracker built CONTRACT-NATIVE — L5 Reservation Contract baked in
from day 1 (no retrofit). 16 actors, 6 vectors + a transition track.

═══════════════════════════════════════════════════════════════════
v1.1.0 (Nov 4 2026) -- WHA Phase 2 refresh
═══════════════════════════════════════════════════════════════════
- EVIDENCE LAYER. A tripwire phrase in one headline no longer makes an
  actor L4. Hedged wording ("could", "warns", "rumours"...) never counts
  as a tripwire; articles older than MAX_ARTICLE_AGE_DAYS are dropped;
  a tripwire needs 2+ distinct OUTLETS to score L4 (1 outlet = L3,
  social-only = L2). Outlet names come from the item's <source> tag or
  the " - Outlet" title suffix, so a Google News feed is not one outlet.
- TRANSITION TRACK (new). The election/transition process is now the
  main Venezuela story and nothing measured it. _detect_transition_track
  reads stages 0-5 plus spoiler signals.
- PLAIN LANGUAGE. top_indicator / bluf sentences; signal short_text is
  "Venezuela: ..." in plain English (no L-codes, no flag emoji).
- SPOKES. Writes spoke:{china,russia,iran,us}:venezuela (the richest
  convention in spoke_wheel_reader) with a plain top_signal, a
  trajectory and an honest coverage note. Targeted feeds added for the
  China / Russia / Iran axes -- they were dark because nothing fetched
  them, not because nothing was happening.
- HIZBALLAH NODE. Margarita Island hook with corroborated vs RUMINT
  lanes, written to hizballah_latam:venezuela for the coming shared
  Latin America module.
- FORCE GATE. ?force and /refresh are rate-limited (one forced scan per
  15 min) and /refresh no longer spawns a new infinite thread per call.
- Dated facts refreshed (below). Stale May claims removed.

═══════════════════════════════════════════════════════════════════
REALITY CONTEXT (as of Dec 19 2026 -- re-verify ~Feb 2 2027)
═══════════════════════════════════════════════════════════════════
- Maduro: US federal custody since the Jan 3 2026 operation. Oct 15 2026:
  he and Cilia Flores pleaded not guilty to new charges (conspiracy to
  torture opponents); trial moved to Jun 14 2027 (SDNY, Judge Hellerstein).
- Delcy Rodríguez: interim president since Jan 5 2026. The US restored
  relations and recognised her government (Mar 2026). Dec 14 2026: she
  pardoned 1,000+ people (~300 in custody); Foro Penal verified 141
  releases by Dec 15 and counted 321 political prisoners beforehand.
- Elections: NO DATE. US sequence (Rubio): new Supreme Tribunal (32 seats;
  appointments slipping to late Dec or Jan 2027) -> new CNE -> vacancy
  declaration -> six-month election window. Rubio has not committed to
  2027; CRS says officials floated late 2027 or early 2028.
- Machado: back in Venezuela since Oct 25 2026, touring the country, wants
  a vote by mid-2027; Dec 5 her convoy was stoned in Portuguesa (no
  injuries). She and Edmundo González are excluded from the US-backed
  talks, whose fifth round opened Dec 10 (government side led by Jorge
  Rodríguez; opposition side = 2015 National Assembly members).
- Foreign Minister: Oliver Blanco (named Oct 29 2026; replaced Félix
  Plasencia, who moved to the presidency's international affairs office
  -- first task, the gold held at the Bank of England). Rubio met Blanco
  in Washington in early Nov (reported Nov 2).
- Defense Minister: Gen. Gustavo González López (since Mar 18 2026,
  replacing Padrino López). Nov 18 2026: Hegseth in Caracas announced a
  deal re-establishing US-Venezuela military ties (training, intelligence).
- Diosdado Cabello: still Interior Minister (Dec 15 2026) and still the
  wild card (indicted; US reward up to $25m).
- Oil: output ~1.22m bpd (Oct, report to OPEC); Nov exports ~969k bpd.
  Marketing is US-licensed: Chevron (record ~325k bpd Nov), traders
  Vitol/Trafigura, and North American Blue Energy Partners (NABEP), the
  US-linked partner Machado has attacked.
- Jun 24 2026 twin earthquakes (M7.5, M7.2) near Caracas: 6,125 dead
  (Aug 3 count); recovery and relief politics continue.
- Essequibo: ICJ heard the merits in May 2026; no ruling yet. Guyana now
  expects one "very early" in 2027 (Ali, Dec 2026); Caracas rejects ICJ
  jurisdiction -- a live date, not a background fact.

═══════════════════════════════════════════════════════════════════
L5 RESERVATION CONTRACT (v1.0.0 — May 21 2026)
═══════════════════════════════════════════════════════════════════
Per platform contract, L5 "Active Conflict" requires explicit axis
trigger across kinetic / humanitarian / economic / diplomatic.

VZ has REAL detection for 3 of 4 axes (kinetic uses ceasefire-aware
logic mirroring US tracker; humanitarian uses migration surge +
civilian pressure; economic uses currency/PDVSA tripwires).
Diplomatic axis is SCAFFOLD for weekend audit.

US-VZ DÉTENTE acts as kinetic L5 suppressor — when Trump cooperation
signals are active AND no kinetic tripwires fired, kinetic stays L4.
If détente breaks (Trump reverses, second-wave strikes threatened,
US embassy withdrawn), kinetic L5 fires.

═══════════════════════════════════════════════════════════════════
ARCHITECTURE
═══════════════════════════════════════════════════════════════════
- Backend: asifah-wha-backend
- Cache keys: rhetoric:venezuela:latest, :summary, :history
- Fingerprint key: fingerprint:venezuela:current
- Cross-theater reads: US, Cuba, Iran, Russia, China
- Sources: TeleSur, Reuters, El País, Caracas Chronicles,
  Efecto Cocuyo, Tal Cual, Provea, El Pitazo, OVCS, Reddit r/vzla,
  Brave, Telegram

Author: Asifah Analytics
"""

import os
import re
import json
import time
import threading
import requests
from datetime import datetime, timezone, timedelta
from urllib.parse import quote_plus
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from headline_sources import is_social_item
from flask import request, jsonify

# ── Signal interpreter (red lines + so-what + executive summary) ──
try:
    from venezuela_signal_interpreter import interpret_venezuela_signals
    INTERPRETER_AVAILABLE = True
except ImportError:
    print('[VZ Rhetoric] WARNING: venezuela_signal_interpreter not available')
    INTERPRETER_AVAILABLE = False

# ── Commodity proxy (pulls oil/gold/wheat pressure from ME backend) ──
try:
    from commodity_proxy_wha import (
        get_commodity_pressure,
        get_commodity_fingerprints_for_country,
    )
    COMMODITY_PROXY_AVAILABLE = True
except ImportError:
    print('[VZ Rhetoric] WARNING: commodity_proxy_wha not available')
    COMMODITY_PROXY_AVAILABLE = False

# ════════════════════════════════════════════════════════════════════
# REDIS CONFIG
# ════════════════════════════════════════════════════════════════════
UPSTASH_URL    = os.environ.get('UPSTASH_REDIS_REST_URL') or os.environ.get('UPSTASH_REDIS_URL', '')
UPSTASH_TOKEN  = os.environ.get('UPSTASH_REDIS_REST_TOKEN') or os.environ.get('UPSTASH_REDIS_TOKEN', '')

RHETORIC_CACHE_KEY  = 'rhetoric:venezuela:latest'
SUMMARY_CACHE_KEY   = 'rhetoric:venezuela:summary'
HISTORY_KEY         = 'rhetoric:venezuela:history'
# Shared GDELT gateway (v1.1.0) -- one paced, serialised path to GDELT for
# every tracker on this backend.
try:
    from gdelt_gateway import gdelt_fetch as _gw_fetch
    _GDELT_GATEWAY = True
except ImportError:
    print("[VZ Rhetoric] gdelt_gateway not available -- using direct GDELT calls")
    _GDELT_GATEWAY = False

FINGERPRINT_KEY     = 'fingerprint:venezuela:current'
CROSSTHEATER_KEY    = 'rhetoric:crosstheater:fingerprints'  # shared wheel-readable dict (mirrors ME theaters)

# 12-hour refresh cadence (matches Cuba + other WHA trackers)
SCAN_INTERVAL_HOURS = 12
CACHE_TTL           = 14 * 3600  # 14h -- outlasts the 12h scan interval (cold-gap lesson, Jul 2026)

# ════════════════════════════════════════════════════════════════════
# API KEYS
# ════════════════════════════════════════════════════════════════════
NEWSAPI_KEY     = os.environ.get('NEWSAPI_KEY', '')
BRAVE_API_KEY   = os.environ.get('BRAVE_API_KEY', '')

# ════════════════════════════════════════════════════════════════════
# ESCALATION LEVELS (canonical platform schema)
# ════════════════════════════════════════════════════════════════════
# ════════════════════════════════════════════════════════════════════
# ESCALATION LEVELS — canonical band/level vocabulary (v1.1 May 21 2026)
# ════════════════════════════════════════════════════════════════════
# Bands harmonize across trackers (STABLE / ACTIVE / VOLATILE / CRISIS).
# Tracker-specific level names preserve analytical voice.
# Phase 4b platform reconciliation: canonical target = US tracker vocab.
ESCALATION_LEVELS = {
    0: {'label': 'Stable',            'band': 'STABLE',   'color': '#6b7280', 'icon': '🟢'},
    1: {'label': 'Active',            'band': 'ACTIVE',   'color': '#3b82f6', 'icon': '🟢'},
    2: {'label': 'Active+',           'band': 'ACTIVE',   'color': '#f59e0b', 'icon': '🟡'},
    3: {'label': 'Pressure Building', 'band': 'VOLATILE', 'color': '#f97316', 'icon': '🟠'},
    4: {'label': 'Pressure Peak',     'band': 'VOLATILE', 'color': '#ef4444', 'icon': '🔴'},
    5: {'label': 'Active Crisis',     'band': 'CRISIS',   'color': '#7f1d1d', 'icon': '🔴'},
}

THEATRE_LABELS = {
    0: 'Stable',
    1: 'Active',
    2: 'Active+',
    3: 'Pressure Building',
    4: 'Pressure Peak',
    5: 'Active Crisis',
}

# Convenience lookup: level → band (for cross-tracker aggregation)
THEATRE_BANDS = {
    0: 'STABLE',
    1: 'ACTIVE',
    2: 'ACTIVE',
    3: 'VOLATILE',
    4: 'VOLATILE',
    5: 'CRISIS',
}

# ════════════════════════════════════════════════════════════════════
# L5 RESERVATION CONTRACT CONSTANTS
# ════════════════════════════════════════════════════════════════════
#
# CEASEFIRE_PARTNERS: theaters where VZ has an active diplomatic/ceasefire
# track. Today: US-VZ détente is the analog of a ceasefire. When kinetic
# L5 conditions are detected AND détente is active, the L5 trigger is
# SUPPRESSED. If détente collapses, gate auto-fires.
#
# Mirror of US tracker pattern (v1.1.0 May 21 2026).
CEASEFIRE_PARTNERS  = ['us']
CEASEFIRE_THRESHOLD = 3  # ceasefire_level >= 3 = framework agreed or better

SOURCE_CLASS = 'hybrid'  # command-node + absorber

# ════════════════════════════════════════════════════════════════════
# ACTOR DISPLAY ORDER (frontend UI hint)
# ════════════════════════════════════════════════════════════════════
ACTOR_DISPLAY_ORDER = [
    # US side
    'us_government',
    'us_sanctions_regulatory',
    'us_military_posture',
    'us_vz_envoys',
    # VZ government
    'vz_delcy_rodriguez',
    'vz_jorge_rodriguez',
    'vz_yvan_gil',
    'vz_diosdado_cabello',
    'vz_internal_security',
    # VZ opposition
    'vz_opposition',
    # Chavismo residual
    'vz_chavismo_residual',
    # Adversary axes
    'russia_vz_axis',
    'china_vz_axis',
    'iran_vz_axis',
    # Special watch + territorial
    'hizballah_vz_signals',
    'essequibo_guyana_dispute',
]


# ════════════════════════════════════════════════════════════════════
# ACTORS DICT (16 actors)
# ════════════════════════════════════════════════════════════════════
ACTORS = {

    # ══════════════════════════════════════════════════════════════
    # US SIDE (4 actors)
    # ══════════════════════════════════════════════════════════════

    'us_government': {
        'name':  'U.S. Government',
        'flag':  '🇺🇸',
        'icon':  '🏛️',
        'color': '#2563eb',
        'role':  'WH / State / Treasury — Political Rhetoric Toward Venezuela',
        'butterfly_boost': 'Phase 6 upstream signal (+1)',
        'description': (
            'US executive branch political rhetoric toward Venezuela. As of Dec '
            '2026 Washington recognises the Rodríguez government and backs a '
            'sequence: new Supreme Tribunal, then a new CNE, then a vacancy '
            'declaration that opens a six-month election window. Rubio has not '
            'committed to a 2027 vote and welcomed the Dec 14 pardon. Watch for: '
            'deadlines or ultimatums attached to the plan, praise or threats aimed '
            'at Rodríguez, sanctions easing or re-tightening, and any vote date.'
        ),
        'keywords': [
            'trump venezuela', 'trump maduro', 'trump caracas',
            'trump delcy', 'trump rodriguez venezuela',
            'rubio venezuela', 'rubio maduro', 'rubio caracas',
            'state department venezuela', 'state dept venezuela',
            'white house venezuela', 'wh venezuela',
            'treasury venezuela', 'treasury maduro',
            'us venezuela policy', 'venezuela policy',
            'venezuela detente', 'us venezuela cooperation',
            'venezuela regime change', 'venezuela transition',
            'rubio blanco', 'rubio rodriguez', 'us transition plan venezuela',
            'estados unidos venezuela', 'rubio venezuela elecciones',
        ],
        'tripwires': [
            'trump threatens venezuela', 'second wave venezuela',
            'us reverses venezuela', 'detente collapse',
            'venezuela ultimatum', 'regime change ordered',
            'rubio escalates venezuela', 'us threatens delcy',
        ],
        'baseline_statements_per_week': 30,
    },

    'us_sanctions_regulatory': {
        'name':  'U.S. Sanctions & Regulatory',
        'flag':  '🇺🇸',
        'icon':  '⚖️',
        'color': '#1e40af',
        'role':  'OFAC / Commerce / Treasury — Specific Regulatory Actions on Venezuela',
        'butterfly_boost': 'Phase 6 upstream signal (+1)',
        'description': (
            'Named sanctions, designations, regulatory actions. Easing cycle since '
            'early 2026: temporary waivers let US firms work in oil, mining and '
            'finance; exports go via Chevron, licensed traders and the US-linked '
            'NABEP (Nov 2026). '
            'Watch for: OFAC SDN additions/removals, '
            'Chevron license renewals or revocations, PDVSA-related licenses, '
            'secondary sanctions threats, oil services waivers, gold sanctions.'
        ),
        'keywords': [
            'ofac venezuela', 'treasury sanctions venezuela',
            'chevron venezuela', 'chevron license', 'chevron waiver',
            'pdvsa sanctions', 'venezuela sanctions',
            'venezuela oil license', 'venezuela license',
            'venezuela sdn list', 'delcy sdn',
            'venezuela gold sanctions', 'arco minero sanctions',
            'venezuela oil waiver', 'venezuela secondary sanctions',
            'venezuela financial sanctions', 'venezuela banking',
            # May 22 2026: Oil-major activity (Exxon, Repsol, ENI, Shell, Maurel)
            'exxon venezuela', 'exxonmobil venezuela', 'exxon pdvsa', 'exxon pump oil',
            'repsol venezuela', 'eni venezuela', 'shell venezuela',
            'maurel prom venezuela', 'reliance venezuela',
            'venezuela oil deal', 'venezuela oil pump', 'venezuela mineral deal',
            'pdvsa joint venture', 'venezuela crude exports',
            'jose terminal', 'orinoco crude', 'heavy crude venezuela',
            'venezuela oil recovery', 'venezuela oil flow',
            # White House / Trump VZ direct statements (May 2026)
            'white house venezuela', 'trump venezuela oil',
            'venezuela mineral white house', 'venezuela oil flowing',
        ],
        'tripwires': [
            'sanctions reimposed', 'license revoked', 'sdn added',
            'chevron revoked', 'pdvsa relisted', 'secondary sanctions venezuela',
            'sanctions snap back', 'gold sanctions tightened',
        ],
        'baseline_statements_per_week': 15,
    },

    'us_military_posture': {
        'name':  'U.S. Military Posture',
        'flag':  '🇺🇸',
        'icon':  '⚓',
        'color': '#0891b2',
        'role':  'SOUTHCOM / Navy / Joint Forces — Kinetic Posture Toward Venezuela',
        'description': (
            'US military posture toward Venezuela. The Jan 3 2026 operation '
            'captured Maduro; a second wave was called off. Nov 18 2026: Hegseth '
            'announced a deal re-establishing military ties (training, intelligence '
            'sharing). Watch for: SOUTHCOM '
            'exercises or deployments in the Caribbean, carrier or amphibious '
            'group movements, renewed strike threats, troop posture '
            'announcements, and any security role tied to the election plan.'
        ),
        'keywords': [
            'southcom venezuela', 'us southern command venezuela',
            'uss nimitz venezuela', 'nimitz caribbean',
            'us military venezuela', 'us troops venezuela',
            'us strike venezuela', 'us forces venezuela',
            'operation absolute resolve', 'absolute resolve venezuela',
            'caribbean naval', 'caribbean exercise',
            'us military caracas', 'delta force venezuela',
            'second wave venezuela', 'second strike venezuela',
        ],
        'tripwires': [
            'us troops to venezuela', 'us forces deploy venezuela',
            'second strike venezuela', 'venezuela strike imminent',
            'us military escalation venezuela', 'pentagon escalates venezuela',
            'carrier deploys caribbean', 'us forces engage venezuela',
        ],
        'baseline_statements_per_week': 10,
    },

    'us_vz_envoys': {
        'name':  'U.S.-Venezuela Diplomatic Channel',
        'flag':  '🇺🇸',
        'icon':  '🤝',
        'color': '#0284c7',
        'role':  'Charge d\'Affaires / DCM / Embassy Caracas / VZ Rep in DC',
        'description': (
            'Diplomatic channel between Washington and Caracas: the reopened US '
            'embassy, Venezuelan envoys in Washington, and the Rubio-Blanco '
            'channel (Nov 2026). Named officials change -- re-verify before '
            'quoting one. Watch for: embassy statements, envoy meetings, '
            'election-infrastructure talks, channel disruptions.'
        ),
        'keywords': [
            'john barrett venezuela', 'cda barrett', 'charge daffaires venezuela',
            'mike garcia venezuela', 'dcm garcia venezuela',
            'felix plasencia', 'plasencia washington',
            'us embassy caracas', 'embassy reopen venezuela',
            'us vz channel', 'us venezuela diplomacy',
            'laura dogu', 'ambassador dogu venezuela',
            'venezuela rep washington', 'venezuela us channel',
        ],
        'tripwires': [
            'embassy closed', 'embassy withdrawn', 'barrett expelled',
            'cda withdrawn', 'venezuela rep expelled', 'channel broken',
            'plasencia recalled', 'embassy staff withdrawn',
        ],
        'baseline_statements_per_week': 5,
    },

    # ══════════════════════════════════════════════════════════════
    # VZ GOVERNMENT (5 actors)
    # ══════════════════════════════════════════════════════════════

    'vz_delcy_rodriguez': {
        'name':  'Delcy Rodríguez',
        'flag':  '🇻🇪',
        'icon':  '👑',
        'color': '#dc2626',
        'role':  'Acting President of Venezuela',
        'description': (
            'Interim President since Jan 5 2026; former VP and oil minister; '
            'sister of NA head Jorge Rodríguez. Oct 29 2026 she promised '
            'constitutional elections under a renewed electoral authority but '
            'set no date; she also ordered no detentions without a court order. '
            'Dec 14 2026 she pardoned 1,000+ people (~300 in custody). Under the '
            'US sequence she declares the presidency vacant only after a new '
            'Supreme Tribunal and CNE. Watch for: TSJ and CNE appointments, an '
            'election date or vacancy declaration, '
            'cabinet changes, US-cooperation language, and any slippage.'
        ),
        'keywords': [
            # Domestic identity (existing)
            'delcy rodriguez', 'delcy rodríguez', 'presidenta delcy',
            'acting president venezuela', 'interim president venezuela',
            'venezuela acting president', 'presidenta encargada',
            'delcy speech', 'delcy announces', 'delcy declares',
            'venezuela president', 'rodriguez caracas',
            'miraflores delcy', 'delcy miraflores',
            'venezuela cabinet', 'consejo de ministros venezuela',
            'venezuela oil minister', 'delcy oil',
            # May 22 2026: Rodriguez foreign engagement + oil-pivot diplomacy
            'rodriguez india', 'rodriguez visit india', 'delcy india',
            'venezuela india oil', 'venezuela india oil supply',
            'rodriguez china visit', 'rodriguez beijing',
            'rodriguez moscow', 'rodriguez russia visit',
            'rodriguez tehran', 'rodriguez iran visit',
            'delcy foreign trip', 'delcy travel',
            'venezuela oil diplomacy', 'rodriguez oil agenda',
            'rodriguez elections', 'rodríguez elecciones', 'delcy elecciones',
            'presidenta interina', 'interim president rodriguez',
        ],
        'tripwires': [
            'delcy steps down', 'delcy resigns', 'delcy removed',
            'delcy defies us', 'delcy breaks détente', 'delcy arrested',
            'delcy challenges trump', 'rodriguez ousted',
        ],
        'baseline_statements_per_week': 20,
    },

    'vz_jorge_rodriguez': {
        'name':  'Jorge Rodríguez',
        'flag':  '🇻🇪',
        'icon':  '📜',
        'color': '#b91c1c',
        'role':  'President of National Assembly — Legislative Parallel Power',
        'description': (
            'Head of the National Assembly; brother of Delcy Rodríguez; swore '
            'her in Jan 5. The Assembly matters again because the transition '
            'runs through it: appointing the new 32-seat Supreme Tribunal, naming '
            'a new electoral council (CNE) and electoral law reform. He also leads '
            'the government side of the US-backed talks (fifth round opened Dec '
            '10 2026). Watch for: TSJ and CNE votes, the electoral calendar, '
            'sibling coordination or splits.'
        ),
        'keywords': [
            'jorge rodriguez', 'jorge rodríguez',
            'asamblea nacional venezuela', 'venezuela national assembly',
            'venezuela legislature', 'venezuela parliament',
            'national assembly caracas', 'venezuela na president',
            'venezuela assembly speaker', 'rodriguez assembly',
            'venezuela legislative', 'venezuela parliamentary',
            'venezuela elections schedule', 'snap election venezuela',
        ],
        'tripwires': [
            # v1.1.0: a vacancy declaration is now a TRANSITION MILESTONE under
            # the US plan, not a rupture, so it lives in TRANSITION_STAGES.
            'assembly dissolves', 'asamblea disuelta',
            'jorge breaks with delcy', 'siblings split',
            'assembly blocks elections', 'asamblea bloquea elecciones',
        ],
        'baseline_statements_per_week': 8,
    },

    'vz_yvan_gil': {
        # Key kept as 'vz_yvan_gil' so the pages and history stay joined up;
        # the office is what we track, and the holder has changed twice.
        'name':  'Foreign Ministry (Oliver Blanco)',
        'flag':  '🇻🇪',
        'icon':  '🌐',
        'color': '#991b1b',
        'role':  'Foreign Minister — Diplomatic Operations',
        'description': (
            'Venezuela\'s foreign ministry. Oliver Blanco, 34, was named foreign '
            'minister Oct 29 2026, replacing Félix Plasencia (moved to the '
            'presidency\'s international affairs office, tasked first with '
            'the gold held at the Bank of England). Watch for: Rubio-Blanco '
            'readouts, UN positioning, the Essequibo ruling response, '
            'sanctions-relief diplomacy, sponsor-axis (RU/CN/IR) signals.'
        ),
        'keywords': [
            'oliver blanco', 'canciller blanco', 'félix plasencia',
            'felix plasencia', 'venezuela gold bank of england',
            'oro venezolano banco de inglaterra',
            'yvan gil', 'foreign minister venezuela',
            'venezuela foreign ministry', 'cancilleria venezuela',
            'mre venezuela', 'venezuela mre',
            'gil venezuela diplomat', 'venezuela un envoy',
            'venezuela diplomacy', 'venezuela bilateral',
            'venezuela meeting', 'venezuela treaty',
        ],
        'tripwires': [
            'gil resigns', 'gil withdrawn', 'venezuela severs ties',
            'venezuela expels diplomat', 'venezuela un walkout',
            'venezuela declares persona non grata', 'gil emergency',
        ],
        'baseline_statements_per_week': 6,
    },

    'vz_diosdado_cabello': {
        'name':  'Diosdado Cabello',
        'flag':  '🇻🇪',
        'icon':  '🪖',
        'color': '#7f1d1d',
        'role':  'Interior Minister + Indicted Co-Defendant (Fugitive)',
        'description': (
            'DUAL ROLE: Sitting Interior Minister AND only remaining at-large '
            'co-defendant in Maduro\'s SDNY indictment (per State Dept Apr 2026). '
            'Daughter Daniella Cabello appointed Tourism Minister Feb 2 — family '
            'embedded in Delcy government. Long-suspected of Cartel de los Soles '
            'leadership. Critical signal source for whether US détente extends '
            'to him or eventually targets him. Watch for: Cabello public '
            'appearances, daughter\'s ministry activity, US extradition signals, '
            'Cabello\'s relationship with Delcy, internal-security orders.'
        ),
        'keywords': [
            'diosdado cabello', 'diosdado', 'cabello venezuela',
            'cabello interior', 'venezuela interior minister',
            'cabello psuv', 'cabello strongman',
            'daniella cabello', 'cabello daughter',
            'venezuela interior ministry', 'mij venezuela',
            'cartel de los soles', 'cartel of the suns',
            'cabello indictment', 'cabello fugitive',
        ],
        'tripwires': [
            'cabello arrested', 'cabello extradited', 'cabello flees',
            'cabello defies delcy', 'cabello coup', 'cabello detention',
            'us targets cabello', 'cabello sanctioned',
        ],
        'baseline_statements_per_week': 10,
    },

    'vz_internal_security': {
        'name':  'VZ Internal Security & FANB',
        'flag':  '🇻🇪',
        'icon':  '🛡️',
        'color': '#450a0a',
        'role':  'SEBIN / FAES / FANB — Padrino López + Coercive Apparatus',
        'description': (
            'Venezuela security/intelligence apparatus + military command: '
            'SEBIN, FAES, FANB, DGCIM. Defense Minister since Mar 18 2026: Gen. '
            'Gustavo González López (ex-SEBIN/DGCIM chief), replacing Padrino '
            'López; the high command was rebuilt Mar 19. Watch for: how security '
            'forces treat opposition campaigning, arrests without court orders '
            '(now formally banned), FANB statements on the election plan.'
        ),
        'keywords': [
            'gonzalez lopez', 'gustavo gonzález lópez', 'ministro de defensa venezuela',
            'padrino lopez', 'vladimir padrino', 'padrino venezuela',
            'fanb venezuela', 'venezuela armed forces',
            'venezuela military', 'venezuela army',
            'sebin venezuela', 'faes venezuela', 'dgcim venezuela',
            'venezuela intelligence', 'venezuela security forces',
            'venezuela defense minister', 'venezuela defense ministry',
            'venezuela mass arrest', 'venezuela protest crackdown',
        ],
        'tripwires': [
            'gonzalez lopez removed', 'gonzalez lopez arrested', 'fanb defects',
            'military coup venezuela', 'golpe de estado venezuela',
            'mass arrests venezuela', 'sebin crackdown',
            'soldiers fire on civilians', 'venezuela military uprising',
        ],
        'baseline_statements_per_week': 12,
    },

    # ══════════════════════════════════════════════════════════════
    # VZ OPPOSITION (1 actor)
    # ══════════════════════════════════════════════════════════════

    'vz_opposition': {
        'name':  'Venezuelan Opposition',
        'flag':  '🇻🇪',
        'icon':  '✊',
        'color': '#f59e0b',
        'role':  'Machado / González / MUD — INVERSE INDICATOR',
        'butterfly_boost': 'Phase 6 upstream signal (+1)',
        'description': (
            'INVERSE INDICATOR: opposition strength = government weakness. '
            'María Corina Machado (Nobel Peace Prize laureate) and Edmundo '
            'González (won 2024 election per opposition tally). Machado returned '
            'to Venezuela Oct 25 2026 and wants a vote by mid-2027 (Washington '
            'has not committed to 2027); her convoy was stoned Dec 5 2026 and she '
            'is excluded from the US-backed talks. She has attacked the new '
            'US-linked oil partner (NABEP). Watch for: Machado '
            'campaigning and security, prisoner releases, statements, '
            'González positioning, MUD coalition activity, US recognition signals, '
            'diaspora mobilization, named prisoner releases.'
        ),
        'keywords': [
            'maria corina machado', 'machado venezuela',
            'edmundo gonzalez', 'gonzalez venezuela',
            'venezuela opposition', 'mud venezuela',
            'venezuela nobel', 'machado nobel',
            'venezuela civil society', 'foro penal',
            'venezuela human rights', 'venezuela political prisoners',
            'venezuela diaspora', 'venezuela exiles',
            'plataforma unitaria', 'unitary platform venezuela',
            'guanipa', 'juan pablo guanipa',
            'machado returns', 'machado regresa', 'machado barquisimeto',
            'machado rally', 'machado campaign',
        ],
        'tripwires': [
            'machado arrested', 'machado detained', 'gonzalez detained',
            'opposition leader killed', 'machado attacked', 'atentado contra machado',
            'general strike venezuela',
            'opposition declares victory', 'parallel government venezuela',
        ],
        'baseline_statements_per_week': 18,
    },

    # ══════════════════════════════════════════════════════════════
    # CHAVISMO RESIDUAL (1 actor)
    # ══════════════════════════════════════════════════════════════

    'vz_chavismo_residual': {
        'name':  'Chavismo Residual',
        'flag':  '🇻🇪',
        'icon':  '⛓️',
        'color': '#581c87',
        'role':  'Maduro Detention + Nicolasito + Extradition + Loyalist Signals',
        'description': (
            'Residual Chavismo signals around Maduro\'s US detention (Oct 15 2026: '
            'not-guilty pleas to new torture-conspiracy charges). Includes: '
            'Maduro court appearances (next dates, motions, "prisoner of war" '
            'rhetoric); his son Nicolás Maduro Guerra ("Nicolasito", NA legislator) '
            'speaking for him; defense legal fees fight; Argentina extradition '
            'request; Cilia Flores (wife, co-detained); remaining loyalist '
            'lawmakers; Hugo Chávez legacy invocations. Trial set for Jun 14 2027. '
            'Watch for: trial-date changes, '
            'plea changes, hunger strikes, Nicolasito public appearances, Argentina '
            'extradition rulings, family member sanctions.'
        ),
        'keywords': [
            'nicolas maduro', 'maduro court', 'maduro trial', 'maduro brooklyn',
            'maduro detention', 'maduro custody', 'maduro mdc',
            'maduro prisoner of war', 'maduro kidnapped',
            'cilia flores', 'flores venezuela',
            'nicolas maduro guerra', 'nicolasito', 'maduro guerra',
            'argentina maduro extradition', 'maduro extradition',
            'maduro defense', 'maduro lawyer', 'pollack maduro',
            'maduro legal fees', 'maduro defense fund',
            'chavez legacy', 'chavismo', 'bolivarian',
        ],
        'tripwires': [
            'maduro dies in custody', 'maduro hunger strike',
            'maduro convicted', 'maduro acquitted',
            'maduro plea deal', 'maduro extradited argentina',
            'cilia flores released', 'nicolasito arrested',
            'maduro family sanctioned',
        ],
        'baseline_statements_per_week': 12,
    },

    # ══════════════════════════════════════════════════════════════
    # ADVERSARY AXES (3 actors)
    # ══════════════════════════════════════════════════════════════

    'russia_vz_axis': {
        'name':  'Russia-Venezuela Axis',
        'flag':  '🇷🇺',
        'icon':  '🤝',
        'color': '#7c3aed',
        'role':  'Kremlin-Caracas Cooperation — Debt / Rosneft / Military',
        'butterfly_boost': 'Phase 6 upstream signal (+1)',
        'description': (
            'Russian cooperation signals with Venezuela. Expected to be quiet '
            'while Caracas works with Washington -- but expected quiet is not '
            'measured quiet, so the tracker now fetches this axis directly. '
            'Watch for: Lavrov/Medvedev '
            'visits, Rosneft activity, debt restructuring announcements, military '
            'cooperation signals, Russian advisor presence, Russia abstaining on '
            'UN VZ resolutions, Putin statements on Maduro detention.'
        ),
        'keywords': [
            'russia venezuela', 'lavrov venezuela', 'medvedev venezuela',
            'putin venezuela', 'rosneft venezuela',
            'russia caracas', 'russian advisors venezuela',
            'venezuela russia debt', 'russia venezuela cooperation',
            'kremlin venezuela', 'russia venezuela military',
            'russia oil venezuela', 'russia gas venezuela',
            'russia venezuela summit',
            'rusia venezuela', 'moscú caracas', 'roszarubezhneft venezuela',
        ],
        'tripwires': [
            'russian troops venezuela', 'russia recognizes delcy',
            'rosneft expanded venezuela', 'putin visits caracas',
            'russia bases venezuela', 'lavrov caracas summit',
            'russia condemns us venezuela',
        ],
        'baseline_statements_per_week': 4,
    },

    'china_vz_axis': {
        'name':  'China-Venezuela Axis',
        'flag':  '🇨🇳',
        'icon':  '🤝',
        'color': '#be185d',
        'role':  'Beijing-Caracas — Belt & Road / CITIC / CNPC',
        'description': (
            'Chinese cooperation signals with Venezuela. Belt and Road inclusion, '
            'oil-for-debt arrangements (CITIC, CNPC), infrastructure investment. '
            'Watch for: Xi/Wang Yi statements on Venezuela, CNPC oil shipments, '
            'CITIC debt extensions, Huawei/ZTE infrastructure activity, BRI '
            'announcements, Chinese ambassador statements, Mandarin-language '
            'VZ coverage signals.'
        ),
        'keywords': [
            'china venezuela', 'xi jinping venezuela',
            'wang yi venezuela', 'beijing venezuela',
            'cnpc venezuela', 'citic venezuela',
            'china oil venezuela', 'china loans venezuela',
            'china venezuela belt road', 'belt road venezuela',
            'huawei venezuela', 'zte venezuela',
            'china venezuela infrastructure', 'china caracas',
            'china venezuela debt',
            'china venezuela oil debt', 'deuda china venezuela',
            'china venezuela oil-for-loan', 'chinese oil venezuela',
            'china venezuela restructuring',
        ],
        'tripwires': [
            'china recognizes delcy', 'cnpc expands venezuela',
            'china military venezuela', 'china port venezuela',
            'china naval venezuela', 'xi visits caracas',
            'china condemns us venezuela',
        ],
        'baseline_statements_per_week': 3,
    },

    'iran_vz_axis': {
        'name':  'Iran-Venezuela Axis',
        'flag':  '🇮🇷',
        'icon':  '🤝',
        'color': '#059669',
        'role':  'Tehran-Caracas — IRGC / Oil / Refinery',
        'butterfly_boost': 'Phase 6 upstream signal (+1)',
        'description': (
            'Iranian cooperation signals with Venezuela. Historical: IRGC '
            'presence, refinery rehab projects, oil tanker traffic, gasoline '
            'shipments (paradox: oil exporter needing imports), Tareck El '
            'Aissami connection (now arrested 2024). Watch for: Iranian tanker '
            'arrivals/departures, IRGC delegations, Khamenei/Pezeshkian statements '
            'on VZ, refinery technical cooperation, gold-for-gasoline trades, '
            'persistent IR-VZ-CU triangle signaling.'
        ),
        'keywords': [
            'iran venezuela', 'iranian venezuela',
            'irgc venezuela', 'tehran venezuela',
            'pezeshkian venezuela', 'khamenei venezuela',
            'iranian tanker venezuela', 'iran oil venezuela',
            'iran refinery venezuela', 'paraguana refinery',
            'iran gasoline venezuela', 'iranian gasoline caracas',
            'iran venezuela cooperation', 'iran venezuela trade',
            'tareck el aissami', 'el aissami iran',
            'irán venezuela', 'iran venezuela drones', 'conviasa iran',
        ],
        'tripwires': [
            'iranian troops venezuela', 'irgc deployed venezuela',
            'iran missiles venezuela', 'iran nuclear venezuela',
            'iranian tanker docks venezuela', 'iran condemns us venezuela',
        ],
        'baseline_statements_per_week': 4,
    },

    # ══════════════════════════════════════════════════════════════
    # SPECIAL WATCH + TERRITORIAL (2 actors)
    # ══════════════════════════════════════════════════════════════

    'hizballah_vz_signals': {
        'name':  'Hezbollah-Venezuela Watch',
        'flag':  '🇱🇧',
        'icon':  '🕵️',
        'color': '#facc15',
        'role':  'Margarita Island / Financial Flows / Latam Network',
        'description': (
            'Dedicated watch for Hizballah-Venezuela linkages (Jan 2026: Rubio '
            'vowed to end Hizballah/Iran activity in Venezuela). Historical concern '
            'centered on Margarita Island (Nueva Esparta state), Lebanese-VZ '
            'diaspora financial flows, Tareck El Aissami operation (Tareck arrested '
            '2024 — residual network status unclear). Watch for: Margarita Island '
            'activity, named operatives, sanctions designations citing Hezbollah-VZ '
            'link, alleged uranium/dual-use trafficking routes, OFAC '
            'counter-terrorism designations involving VZ entities, US intelligence '
            'community reports.'
        ),
        'keywords': [
            'hezbollah venezuela', 'hizballah venezuela',
            'hezbollah caracas', 'hezbollah margarita',
            'margarita island', 'isla margarita',
            'nueva esparta hezbollah', 'lebanese venezuela',
            'venezuela uranium', 'venezuela illicit finance',
            'hezbollah latin america', 'hezbollah latam',
            'venezuela terror finance', 'venezuela ct designation',
            'tareck el aissami hezbollah',
            'hezbolá venezuela', 'hizbulá venezuela', 'porlamar hezbollah',
            'nueva esparta', 'margarita hezbollah', 'hezbollah porlamar',
        ],
        'tripwires': [
            'hezbollah cell arrested venezuela',
            'hezbollah attack venezuela', 'hezbollah uranium venezuela',
            'us designates hezbollah venezuela', 'margarita raid',
            'hezbollah operative captured venezuela',
        ],
        'baseline_statements_per_week': 2,
    },

    'essequibo_guyana_dispute': {
        'name':  'Essequibo-Guyana Territorial Dispute',
        'flag':  '🇬🇾',
        'icon':  '🗺️',
        'color': '#16a34a',
        'role':  'ICJ Case / Territorial Claim / Oil Block Tensions',
        'description': (
            'Active territorial dispute between Venezuela and Guyana over '
            'Essequibo region (~⅔ of Guyana\'s current territory). At '
            'International Court of Justice (ICJ). Delcy Rodríguez attended in '
            'Hague May 9, 2026 (her first international trip). Region overlaps '
            'with major ExxonMobil/Hess oil blocks (Stabroek). The ICJ heard the '
            'merits in May 2026; no ruling yet, and Guyana now expects one early '
            'in 2027 (Dec 2026) -- the next big date. Watch for: the ruling and whether '
            'Caracas says it will respect it, VZ referendum revival, Guyana statements, oil '
            'block development announcements, CARICOM positioning, US/UK military '
            'posture toward Guyana.'
        ),
        'keywords': [
            'essequibo', 'esequibo',
            'guyana venezuela', 'venezuela guyana',
            'icj guyana venezuela', 'international court guyana venezuela',
            'stabroek block', 'exxon guyana', 'exxonmobil guyana',
            'hess guyana', 'guyana oil block',
            'caricom guyana venezuela', 'guyana territorial',
            'venezuela claims guyana', 'irfaan ali venezuela',
            'guyana defense', 'guyana military',
            'venezuela referendum essequibo',
        ],
        'tripwires': [
            'venezuela invades guyana', 'venezuela seizes essequibo',
            'venezuela troops essequibo', 'guyana mobilizes',
            'icj rules venezuela', 'icj rules guyana',
            'us troops guyana', 'uk troops guyana',
            'oil block seized', 'exxon evacuates guyana',
        ],
        'baseline_statements_per_week': 6,
    },

}


# ════════════════════════════════════════════════════════════════════
# BIDIRECTIONAL MIGRATION MODEL
# Canonical platform pattern (Apr 25 2026): out flows = escalatory,
# return flows = de-escalatory. Net = sum.
# ════════════════════════════════════════════════════════════════════
MIGRATION_OUT_TRIGGERS = {
    1: ['migration venezuela', 'venezolanos huyen', 'venezolanos exodo',
        'venezuelan exodus', 'venezuela emigration',
        'venezolanos colombia', 'venezolanos peru', 'venezolanos brasil',
        'venezuelan refugees colombia'],
    2: ['venezuela mass migration', 'venezuelan migration surge',
        'emigracion masiva venezuela', 'exodus surge venezuela',
        'darien gap surge', 'venezuelan caravan',
        'venezuela border crossings surge'],
    3: ['venezuela exodus crisis', 'crisis migratoria venezuela',
        'venezuelan refugee crisis', 'massive exodus venezuela',
        'darien gap venezuela record', 'venezuela border crisis'],
    4: ['venezuela mass exodus', 'crisis humanitaria venezuela',
        'venezuela humanitarian emergency', 'venezuela refugee emergency',
        'darien gap chaos venezuela'],
    5: ['venezuela total exodus', 'venezuela collapse migration',
        'venezuela state collapse migration', 'mass evacuation venezuela',
        'venezuela border emergency declared'],
}

MIGRATION_RETURN_TRIGGERS = {
    1: ['venezolanos regresan', 'venezuelan return', 'retornados venezuela',
        'venezuela return migration'],
    2: ['venezuelan returnees surge', 'retorno masivo venezuela',
        'venezuelan deportation returns', 'venezuela voluntary return'],
    3: ['venezuelan mass return', 'retorno masivo venezolanos',
        'venezuela reintegration program'],
    4: ['venezuela receives mass return', 'venezuelan exodus reversed',
        'venezuela reverse migration'],
    5: ['venezuelan mass repatriation', 'reverse exodus venezuela'],
}

# ════════════════════════════════════════════════════════════════════
# CIVILIAN PRESSURE TRIGGERS
# Detects stability signals: blackouts, scarcity, hyperinflation,
# healthcare collapse, food crisis
# ════════════════════════════════════════════════════════════════════
CIVILIAN_PRESSURE_TRIGGERS = {
    1: ['venezuela power outage', 'venezuela apagón', 'venezuela cortes luz',
        'venezuela inflation', 'venezuela inflación',
        'venezuela shortage', 'venezuela escasez',
        'venezuela bolívar', 'bolívar caída', 'bolivar fall'],
    2: ['venezuela blackout', 'venezuela apagón nacional', 'venezuela protests',
        'venezuela protests scarcity', 'venezuela protestas escasez',
        'venezuela hyperinflation', 'venezuela hiperinflación',
        'venezuela food shortage', 'venezuela escasez alimentos',
        'venezuela medicine shortage', 'venezuela escasez medicinas'],
    3: ['venezuela widespread blackout', 'venezuela apagón generalizado',
        'venezuela bread lines', 'venezuela colas pan',
        'venezuela hunger', 'venezuela hambre',
        'venezuela healthcare collapse', 'venezuela colapso salud',
        'venezuela mass protests'],
    4: ['venezuela rolling blackouts', 'venezuela apagones rotativos',
        'venezuela bread riots', 'venezuela bolivar collapse',
        'venezuela currency collapse', 'venezuela colapso moneda',
        'venezuela famine signals', 'venezuela hambruna'],
    5: ['venezuela total grid collapse', 'venezuela colapso eléctrico total',
        'venezuela famine declared', 'venezuela hambruna declarada',
        'venezuela hyperinflation spike', 'venezuela bolivar zero',
        'venezuela currency total collapse', 'venezuela healthcare implodes'],
}

# ════════════════════════════════════════════════════════════════════
# EARTHQUAKE POLITICAL TRIGGERS  (Step 3 -- Jun 2026)
# LEGITIMACY-UNDER-STRAIN from the disaster. POLITICAL signals ONLY --
# government response capacity, aid bottlenecks, relief-failure unrest.
# Raw counts (magnitude / casualties / displaced / shelter) are SENSOR data
# and live in venezuela_humanitarian.py + the stability page, NOT here.
# A major disaster can erode a nascent transitional government's legitimacy.
# ════════════════════════════════════════════════════════════════════
EARTHQUAKE_POLITICAL_TRIGGERS = {
    1: ['venezuela earthquake', 'venezuela terremoto', 'venezuela sismo',
        'venezuela seismic', 'venezuela quake', 'venezuela temblor'],
    2: ['venezuela earthquake response', 'venezuela respuesta terremoto',
        'venezuela earthquake aid', 'venezuela ayuda terremoto',
        'venezuela disaster government', 'venezuela emergency declaration',
        'venezuela estado de emergencia', 'venezuela relief effort',
        'venezuela damnificados'],
    3: ['venezuela earthquake aid bottleneck', 'venezuela relief delay',
        'venezuela ayuda retrasada', 'venezuela government overwhelmed',
        'venezuela gobierno desbordado', 'venezuela relief shortfall',
        'venezuela earthquake protest', 'venezuela protesta terremoto',
        'venezuela transitional government earthquake', 'venezuela crisis terremoto'],
    4: ['venezuela earthquake anger', 'venezuela relief failure',
        'venezuela fracaso ayuda', 'venezuela earthquake mismanagement',
        'venezuela disaster unrest', 'venezuela relief protests',
        'venezuela government blamed earthquake', 'venezuela indignación terremoto'],
    5: ['venezuela earthquake legitimacy crisis', 'venezuela relief collapse',
        'venezuela disaster government collapse', 'venezuela earthquake uprising',
        'venezuela transitional government crisis', 'venezuela colapso respuesta'],
}

# ════════════════════════════════════════════════════════════════════
# RELIEF-AS-FOOTHOLD KEYWORDS  (Step 3 -- Jun 2026)
# External sponsors (Iran / Russia / China) offering "disaster relief" as a
# Coalition ACCESS pretext into a weak transitional government. Each hit feeds
# that hub's presence read -- the earthquake becomes a Coalition VECTOR, not
# just a humanitarian fact. Keyed by hub so it slots into hub_presence.
# ════════════════════════════════════════════════════════════════════
RELIEF_FOOTHOLD_KEYWORDS = {
    'iran':   ['iran earthquake venezuela', 'iran relief venezuela',
               'iran aid venezuela earthquake', 'iranian relief caracas',
               'iran disaster aid venezuela', 'irgc relief venezuela',
               'iran rescue venezuela', 'iran ayuda terremoto venezuela'],
    'russia': ['russia earthquake venezuela', 'russia relief venezuela',
               'russia aid venezuela earthquake', 'russian relief caracas',
               'russia disaster aid venezuela', 'russia rescue venezuela',
               'russian rescuers venezuela', 'rusia ayuda terremoto venezuela'],
    'china':  ['china earthquake venezuela', 'china relief venezuela',
               'china aid venezuela earthquake', 'chinese relief caracas',
               'china disaster aid venezuela', 'china rescue team venezuela',
               'chinese rescuers venezuela', 'china ayuda terremoto venezuela'],
}

# ════════════════════════════════════════════════════════════════════
# OIL EXTRACTION TRIGGERS
# PDVSA production, sanctions, Chevron license, dark fleet
# ════════════════════════════════════════════════════════════════════
OIL_EXTRACTION_TRIGGERS = {
    1: ['pdvsa production', 'venezuela oil output',
        'chevron venezuela', 'venezuela barrels',
        'venezuela petroleum', 'venezuela petróleo'],
    2: ['pdvsa production drop', 'venezuela oil decline',
        'chevron license modified', 'chevron license renewed',
        'venezuela tanker', 'venezuela petrolero',
        'venezuela oil exports'],
    3: ['pdvsa production crisis', 'venezuela oil sector collapse signals',
        'chevron license revoked', 'chevron leaves venezuela',
        'venezuela dark fleet expansion', 'venezuela shadow fleet',
        'pdvsa refinery failure'],
    4: ['pdvsa halt', 'pdvsa shutdown',
        'venezuela oil exports halted', 'venezuela oil zero',
        'venezuela secondary sanctions oil',
        'pdvsa default oil',
        'venezuela refinery total failure'],
    5: ['pdvsa total halt', 'pdvsa cease operations',
        'venezuela oil sector collapse', 'venezuela oil industry implodes',
        'venezuela sovereign default oil',
        'pdvsa bankruptcy', 'venezuela oil zero production'],
}

# ════════════════════════════════════════════════════════════════════
# ESSEQUIBO TRIGGERS
# Territorial dispute escalation signals
# ════════════════════════════════════════════════════════════════════
ESSEQUIBO_TRIGGERS = {
    1: ['essequibo dispute', 'guyana venezuela border',
        'icj guyana venezuela', 'caricom essequibo',
        'guyana venezuela claim'],
    2: ['venezuela essequibo claim', 'venezuela referendum essequibo',
        'guyana defense essequibo', 'icj proceeds essequibo',
        'stabroek venezuela'],
    3: ['venezuela essequibo forces', 'venezuela troops border guyana',
        'guyana mobilizes essequibo', 'venezuela rejects icj',
        'exxon evacuates partial guyana'],
    4: ['venezuela seizes essequibo block', 'venezuela enters essequibo',
        'guyana defense activation', 'us troops guyana',
        'uk troops guyana', 'caricom emergency essequibo'],
    5: ['venezuela invades guyana', 'venezuela annexes essequibo',
        'venezuelan military essequibo', 'guyana under attack',
        'caribbean war', 'oil blocks seized'],
}

# ════════════════════════════════════════════════════════════════════
# DIPLOMATIC / DÉTENTE TRIGGERS (US-VZ ceasefire-analog)
# Mirrors Iran/Israel/Lebanon canonical schema. Writes
# diplomatic_active + ceasefire_level + diplomatic_modifier
# to fingerprint so other trackers (and L5 gate) can read.
# ════════════════════════════════════════════════════════════════════
DIPLOMATIC_TRIGGERS = {
    1: ['us venezuela talks', 'venezuela us cooperation',
        'venezuela diplomatic outreach',
        'plasencia dialogue', 'barrett caracas', 'rubio blanco meeting',
        'rubio se reunió con blanco'],
    2: ['us venezuela direct talks', 'plasencia barrett meeting',
        'venezuela detente signals', 'venezuela us channel',
        'us venezuela engagement', 'venezuela cooperation rhetoric'],
    3: ['us venezuela framework', 'venezuela us understanding',
        'detente venezuela framework', 'venezuela us accord',
        'delcy us cooperation', 'venezuela sanctions easing',
        'chevron license renewed', 'delcy delisted sdn'],
    4: ['us venezuela detente confirmed', 'venezuela us agreement signed',
        'venezuela sanctions relief major', 'us embassy reopens caracas',
        'us venezuela ambassadorial', 'venezuela us comprehensive',
        'us venezuela cooperation deal'],
    5: ['us venezuela normalization', 'venezuela full sanctions lifted',
        'venezuela us ambassador exchange', 'venezuela us treaty',
        'venezuela full diplomatic relations restored'],
}

# Diplomatic modifier (canonical schema):
# 0=baseline, 1=-1, 2=-3, 3=-6, 4=-10, 5=-15
DIPLOMATIC_MODIFIER_MAP = {0: 0, 1: -1, 2: -3, 3: -6, 4: -10, 5: -15}


# ════════════════════════════════════════════════════════════════════
# TRANSITION TRACK  (v1.1.0 -- Nov 4 2026)
# The election/transition process is now the main Venezuela story, and
# the tracker had no instrument for it. Stages describe HOW FAR the process
# has got -- they are not an escalation ladder, so they never feed the
# composite as pressure. Spoilers (postponement, an attack on a candidate,
# a court blocking the vote) are the pressure half and are read separately.
# ════════════════════════════════════════════════════════════════════
TRANSITION_STAGES = {
    1: ['venezuela elections', 'elecciones en venezuela', 'elecciones venezuela',
        'venezuela electoral', 'cne venezuela', 'consejo nacional electoral',
        'venezuela transition plan', 'transición venezuela'],
    2: ['promises elections', 'promete elecciones', 'machado returns',
        'machado regresa', 'machado returned', 'regreso de machado',
        'new electoral council', 'nuevo cne', 'renewed electoral authority',
        'electoral reform venezuela', 'reforma electoral',
        'elections in 2027', 'elecciones en 2027', 'elecciones 2027'],
    3: ['declares presidency vacant', 'presidency vacant', 'falta absoluta',
        'vacancy declared venezuela', 'election date set', 'fecha de las elecciones',
        'electoral calendar', 'cronograma electoral', 'calendario electoral',
        'cne appointed', 'nuevo cne designado', 'new cne named'],
    4: ['candidate registration venezuela', 'inscripción de candidatos',
        'campaign officially begins venezuela', 'inicio de la campaña electoral',
        'electoral observation mission venezuela', 'misión de observación electoral'],
    5: ['venezuelans vote', 'venezuela votes', 'election day venezuela',
        'jornada electoral venezuela', 'venezuela election results',
        'resultados electorales venezuela'],
}
TRANSITION_STAGE_TEXT = {
    0: 'no transition reporting this cycle',
    1: 'transition discussed in general terms',
    2: 'commitments made, no binding steps yet',
    3: 'binding steps under way (vacancy, electoral council or calendar)',
    4: 'campaign phase',
    5: 'voting or results',
}
# Spoilers: the transition's pressure half. Hedge filter applies.
TRANSITION_SPOILERS = [
    'elections postponed venezuela', 'elecciones aplazadas', 'elecciones suspendidas',
    'postpones elections', 'machado arrested', 'machado detenida',
    'machado attacked', 'atentado contra machado', 'attack on machado',
    'tsj blocks', 'tsj suspende', 'cabello rejects elections',
    'cabello rechaza elecciones', 'colectivos attack', 'colectivos atacan',
    'opposition rally attacked', 'disqualified candidate venezuela',
    'inhabilitación', 'inhabilitada',
]


# ════════════════════════════════════════════════════════════════════
# EVIDENCE LAYER  (v1.1.0 -- Nov 4 2026)
# Platform rulings: a keyword is not a war; L3+ needs 2+ outlets; rumour is
# in scope but lives in its own lane until corroborated.
# ════════════════════════════════════════════════════════════════════
MAX_ARTICLE_AGE_DAYS = 10          # older items are dropped before scoring
TRIPWIRE_CORROBORATION = 2         # distinct outlets for a tripwire to score L4

# Hedged or speculative wording. A tripwire inside hedged text is a
# possibility, not an event, so it scores as an ordinary keyword hit.
_HEDGE_RX = re.compile(
    r"\b(could|may|might|would|warns?|warning of|fears?|feared|risk of|"
    r"threat(?:ens)? to|possible|possibly|potential|rumou?rs?|rumou?red|"
    r"reportedly considering|weighs|mulls|if\b|unconfirmed|alleged plan|"
    r"podr[íi]a|podr[íi]an|posible|posiblemente|advierte|teme|temen|"
    r"rumores?|presunto plan|no confirmad[oa]|eventual)\b",
    re.IGNORECASE)

SOCIAL_FEED_TYPES = ('reddit', 'bluesky', 'telegram')


_MONTH_MAY_RX = re.compile(
    r"\b(?:in|of|since|by|until|early|late|mid-?|next|last|this|on)\s+May\b|\bMay\s+\d",
    re.IGNORECASE)


def _is_hedged(text):
    """True when wording is speculative. 'May' the month is not a hedge."""
    t = _MONTH_MAY_RX.sub(' ', text or '')
    return bool(_HEDGE_RX.search(t))


def _outlet_of(article):
    """The real outlet behind an item, one name for each paper ('Tal Cual (Indie)' is Tal Cual)."""
    label = _outlet_label(article)
    try:
        from evidence_gate import one_name
        return one_name(label)
    except Exception:
        return label


def _outlet_label(article):
    """The name that the item itself carries.

    Google News RSS names itself as the feed source; the true outlet sits in
    the item's <source> tag (captured as 'outlet') or the ' - Outlet' title
    suffix. Without this, five Reuters copies through one Google feed would
    count as one outlet and five different outlets through it would also
    count as one.
    """
    o = (article.get('outlet') or '').strip()
    if o:
        return o.lower()
    title = article.get('title') or ''
    m = re.search(r'\s[-–—]\s([^-–—]{2,40})$', title)
    if m and (article.get('source') or {}).get('name', '').lower().startswith('google news'):
        return m.group(1).strip().lower()
    src = article.get('source') or {}
    name = src.get('name') if isinstance(src, dict) else str(src)
    return (name or 'unknown').strip().lower()


def _article_age_days(article):
    dt = _parse_pub_date_strict(article.get('publishedAt'))
    if dt is None:
        return None
    return (datetime.now(timezone.utc) - dt).total_seconds() / 86400.0


def _drop_stale(articles, max_age_days=MAX_ARTICLE_AGE_DAYS):
    """Remove items with a readable date older than the window.

    Undated items are KEPT (Brave gives '2 days ago'-style ages); the stale
    check only removes what it can prove is old. Returns (fresh, dropped_n).
    """
    fresh, dropped = [], 0
    try:                            # Dec 26 2026: year-end lists are not this week's news
        from look_back import drop_look_backs
        articles, dropped = drop_look_backs(articles)
    except Exception:
        dropped = 0
    for a in articles:
        age = _article_age_days(a)
        if age is not None and age > max_age_days:
            dropped += 1
            continue
        fresh.append(a)
    return fresh, dropped


def _grade_evidence(outlets, social_only=False, hedged_only=False):
    """Map who reported something to an evidence grade.

    corroborated  -- 2+ distinct non-social outlets, at least one unhedged
    single_source -- exactly one such outlet
    rumint        -- social-only, or every mention hedged (rumour lane)
    none          -- nothing
    """
    if not outlets:
        return 'none'
    if social_only or hedged_only:
        return 'rumint'
    return 'corroborated' if len(outlets) >= TRIPWIRE_CORROBORATION else 'single_source'

# ════════════════════════════════════════════════════════════════════
# VECTOR DESCRIPTIONS (frontend UI hints)
# ════════════════════════════════════════════════════════════════════
VECTOR_DESCRIPTIONS = {
    'us_pressure': (
        'US pressure on Venezuela: sanctions tempo, executive rhetoric, military '
        'posture, regulatory actions. Currently a cooperation phase built around '
        'a US-backed election plan -- conditional, so still worth measuring.'
    ),
    'regime_legitimacy': (
        'Government legitimacy: whether the interim government\'s mandate holds '
        'through the election process, opposition strength, internal-security '
        'cohesion. Rises when opposition pressure rises.'
    ),
    'adversary_access': (
        'Russia/China/Iran (and Hizballah) signals in Venezuela. Each axis now '
        'has its own feed, so a quiet reading is measured rather than assumed.'
    ),
    'oil_extraction': (
        'PDVSA production levels, Chevron license status, dark fleet activity, '
        'sanctions waivers/revocations affecting Venezuelan oil sector.'
    ),
    'migration_outflow': (
        'Venezuela → Colombia/Brazil/Peru migration flows. Surge = stability '
        'collapse signal. Return flows = de-escalator (bidirectional model).'
    ),
    'essequibo_dispute': (
        'Territorial dispute with Guyana at the ICJ; a ruling is expected '
        'soon (Guyana says as early as Nov 2026). Overlaps ExxonMobil\'s '
        'Stabroek oil blocks.'
    ),
}


# ════════════════════════════════════════════════════════════════════
# RSS SOURCES (Spanish + English, with weight overrides)
# ════════════════════════════════════════════════════════════════════
RSS_SOURCES = [
    # ── State media (regime line) ──
    ('https://www.telesurtv.net/feed', 'TeleSur (State)', 0.9, 'es'),

    # ── International wire (neutral) ──
    ('https://feeds.reuters.com/reuters/INworldNews', 'Reuters World', 0.95, 'en'),
    ('https://elpais.com/rss/internacional/portada.xml', 'El País Internacional', 0.95, 'es'),

    # ── Indie / opposition Venezuelan media ──
    ('https://caracaschronicles.com/feed/', 'Caracas Chronicles', 1.0, 'en'),
    ('https://efectococuyo.com/feed/', 'Efecto Cocuyo (Indie)', 1.0, 'es'),
    ('https://talcualdigital.com/feed/', 'Tal Cual (Indie)', 1.0, 'es'),
    ('https://elpitazo.net/feed/', 'El Pitazo (Indie)', 1.0, 'es'),

    # ── Human rights / civic ──
    ('https://provea.org/feed/', 'Provea (Human Rights)', 1.0, 'es'),
    ('https://www.observatoriodeconflictos.org.ve/feed', 'OVCS (Protest Tracker)', 0.95, 'es'),

    # ── Google News searches (resilience layer) ──
    ('https://news.google.com/rss/search?q=Delcy+Rodriguez+Venezuela&hl=es&gl=VE&ceid=VE:es',
     'Google News — Delcy', 0.85, 'es'),
    ('https://news.google.com/rss/search?q=Venezuela+Trump+detente&hl=en&gl=US&ceid=US:en',
     'Google News — US-VZ Détente', 0.85, 'en'),
    ('https://news.google.com/rss/search?q=Maduro+trial+New+York&hl=en&gl=US&ceid=US:en',
     'Google News — Maduro Trial', 0.85, 'en'),
    ('https://news.google.com/rss/search?q=Essequibo+Guyana&hl=en&gl=US&ceid=US:en',
     'Google News — Essequibo', 0.85, 'en'),
    ('https://news.google.com/rss/search?q=PDVSA+Chevron+oil&hl=en&gl=US&ceid=US:en',
     'Google News — PDVSA/Chevron', 0.85, 'en'),

    # ── v1.1.0 (Nov 4 2026): the transition, and the axes that read dark ──
    # The China / Russia / Iran spokes were dark because nothing fetched
    # them. A dedicated feed per axis makes a quiet reading a MEASURED quiet.
    ('https://news.google.com/rss/search?q=elecciones+Venezuela+Machado+Rodr%C3%ADguez&hl=es&gl=VE&ceid=VE:es',
     'Google News — Transición', 0.85, 'es'),
    ('https://news.google.com/rss/search?q=Venezuela+elections+transition+Rubio&hl=en&gl=US&ceid=US:en',
     'Google News — Transition', 0.85, 'en'),
    ('https://news.google.com/rss/search?q=China+Venezuela&hl=en&gl=US&ceid=US:en',
     'Google News — China-VZ', 0.85, 'en'),
    ('https://news.google.com/rss/search?q=Rusia+Venezuela&hl=es&gl=VE&ceid=VE:es',
     'Google News — Rusia-VZ', 0.85, 'es'),
    ('https://news.google.com/rss/search?q=Iran+Venezuela&hl=en&gl=US&ceid=US:en',
     'Google News — Iran-VZ', 0.85, 'en'),
    ('https://news.google.com/rss/search?q=Hezbollah+Venezuela+OR+Margarita&hl=en&gl=US&ceid=US:en',
     'Google News — Hizballah-VZ', 0.85, 'en'),
]

# Which feed covers which axis -- used to tell 'quiet' from 'unread'.
AXIS_FEEDS = {
    'china':     'Google News — China-VZ',
    'russia':    'Google News — Rusia-VZ',
    'iran':      'Google News — Iran-VZ',
    'hizballah': 'Google News — Hizballah-VZ',
}

# ════════════════════════════════════════════════════════════════════
# SOURCE WEIGHTS (canonical pattern from Cuba)
# ════════════════════════════════════════════════════════════════════
SOURCE_WEIGHTS = {
    'rss':      0.85,
    'gdelt':    0.95,
    'newsapi':  0.90,
    'brave':    0.80,
    'telegram': 0.80,
    'reddit':   0.70,
    'bluesky':  0.85,
}

# ════════════════════════════════════════════════════════════════════
# GDELT QUERIES (multi-language)
# ════════════════════════════════════════════════════════════════════
GDELT_QUERIES = {
    'venezuela_general_en':  ('"Venezuela" AND ("Maduro" OR "Delcy" OR "Caracas")', 'eng'),
    'venezuela_general_es':  ('"Venezuela" AND ("Maduro" OR "Delcy" OR "Caracas")', 'spa'),
    'venezuela_detente':     ('"Venezuela" AND ("Trump" OR "détente" OR "sanctions")', 'eng'),
    'venezuela_oil':         ('"Venezuela" AND ("PDVSA" OR "Chevron" OR "oil")', 'eng'),
    'venezuela_essequibo':   ('("Essequibo" OR "Guyana") AND "Venezuela"', 'eng'),
    'venezuela_opposition':  ('"Venezuela" AND ("Machado" OR "Gonzalez" OR "opposition")', 'eng'),
    'venezuela_maduro_trial':('"Maduro" AND ("court" OR "trial" OR "Brooklyn")', 'eng'),
}

# ════════════════════════════════════════════════════════════════════
# REDIS HELPERS (Upstash REST API)
# ════════════════════════════════════════════════════════════════════

def _redis_get(key):
    """GET from Upstash Redis REST."""
    if not UPSTASH_URL or not UPSTASH_TOKEN:
        return None
    try:
        resp = requests.get(
            f"{UPSTASH_URL}/get/{key}",
            headers={'Authorization': f'Bearer {UPSTASH_TOKEN}'},
            timeout=5
        )
        if resp.status_code != 200:
            return None
        result = resp.json().get('result')
        if not result:
            return None
        try:
            return json.loads(result)
        except (TypeError, ValueError):
            return result
    except Exception as e:
        print(f"[VZ Rhetoric] Redis GET failed for {key}: {type(e).__name__}: {e}")
        return None


def _redis_set(key, value, ttl=None):
    """SET to Upstash Redis REST with optional TTL."""
    if not UPSTASH_URL or not UPSTASH_TOKEN:
        return False
    try:
        payload = json.dumps(value) if not isinstance(value, str) else value
        url = f"{UPSTASH_URL}/set/{key}"
        if ttl:
            url += f"?EX={ttl}"
        resp = requests.post(
            url,
            headers={'Authorization': f'Bearer {UPSTASH_TOKEN}'},
            data=payload,
            timeout=5
        )
        return resp.status_code == 200
    except Exception as e:
        print(f"[VZ Rhetoric] Redis SET failed for {key}: {type(e).__name__}: {e}")
        return False


def _redis_lpush_trim(key, value, max_len=336):
    """LPUSH + LTRIM for circular history buffers (Cuba pattern)."""
    if not UPSTASH_URL or not UPSTASH_TOKEN:
        return False
    try:
        payload = json.dumps(value) if not isinstance(value, str) else value
        requests.post(
            f"{UPSTASH_URL}/lpush/{key}",
            headers={'Authorization': f'Bearer {UPSTASH_TOKEN}'},
            data=payload,
            timeout=5
        )
        requests.post(
            f"{UPSTASH_URL}/ltrim/{key}/0/{max_len - 1}",
            headers={'Authorization': f'Bearer {UPSTASH_TOKEN}'},
            timeout=5
        )
        return True
    except Exception as e:
        print(f"[VZ Rhetoric] Redis LPUSH/LTRIM failed for {key}: {type(e).__name__}: {e}")
        return False


# ════════════════════════════════════════════════════════════════════
# DATE PARSING (RSS edge cases)
# ════════════════════════════════════════════════════════════════════

def _parse_pub_date_strict(pub_str):
    """Like _parse_pub_date but returns None when the date cannot be read.

    The stale-evidence filter must not treat an unreadable date as 'now'.
    Handles RSS, ISO, and GDELT's compact seendate (20261104T120000Z).
    """
    if not pub_str or not isinstance(pub_str, str):
        return None
    s = pub_str.strip()
    for fmt in ('%a, %d %b %Y %H:%M:%S %z', '%a, %d %b %Y %H:%M:%S %Z',
                '%Y-%m-%dT%H:%M:%S%z', '%Y-%m-%dT%H:%M:%SZ',
                '%Y-%m-%dT%H:%M:%S.%fZ', '%Y-%m-%d %H:%M:%S',
                '%Y%m%dT%H%M%SZ', '%Y-%m-%d'):
        try:
            dt = datetime.strptime(s, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        except (ValueError, TypeError):
            continue
    try:
        dt = datetime.fromisoformat(s.replace('Z', '+00:00'))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def _parse_pub_date(pub_str):
    """Best-effort RSS date parse. Returns datetime or now()."""
    if not pub_str:
        return datetime.now(timezone.utc)
    formats = [
        '%a, %d %b %Y %H:%M:%S %z',
        '%a, %d %b %Y %H:%M:%S %Z',
        '%Y-%m-%dT%H:%M:%S%z',
        '%Y-%m-%dT%H:%M:%SZ',
        '%Y-%m-%d %H:%M:%S',
    ]
    for fmt in formats:
        try:
            dt = datetime.strptime(pub_str, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        except (ValueError, TypeError):
            continue
    return datetime.now(timezone.utc)


# ════════════════════════════════════════════════════════════════════
# ARTICLE FETCHERS
# ════════════════════════════════════════════════════════════════════

def _fetch_rss(url, source_name, weight=0.85, lang='es', max_items=20):
    """Fetch one RSS feed. Returns list of articles."""
    articles = []
    try:
        resp = requests.get(
            url,
            headers={'User-Agent': 'Mozilla/5.0 Asifah-Analytics-VZ-Tracker'},
            timeout=10
        )
        if resp.status_code != 200:
            return articles

        items = re.findall(r'<item>(.*?)</item>', resp.text, re.DOTALL | re.IGNORECASE)
        for item in items[:max_items]:
            def extract(tag):
                m = re.search(f'<{tag}>(.*?)</{tag}>', item, re.DOTALL | re.IGNORECASE)
                if not m:
                    return ''
                raw = m.group(1).strip()
                raw = re.sub(r'<!\[CDATA\[(.*?)\]\]>', r'\1', raw, flags=re.DOTALL)
                return raw.strip()

            title = extract('title')
            link = extract('link')
            desc = extract('description')
            pubdate = extract('pubDate')
            # v1.1.0: the real outlet (Google News carries it in <source>)
            _sm = re.search(r'<source[^>]*>(.*?)</source>', item, re.DOTALL | re.IGNORECASE)
            outlet = ''
            if _sm:
                outlet = re.sub(r'<!\[CDATA\[(.*?)\]\]>', r'\1', _sm.group(1), flags=re.DOTALL).strip()
            if not title:
                continue
            articles.append({
                'outlet':                outlet,
                'title':                 title,
                'description':           desc,
                'content':               title,
                'url':                   link,
                'publishedAt':           pubdate,
                'language':              lang,
                'feed_type':             'rss',
                'source':                {'name': source_name},
                'source_weight_override': weight,
            })
    except Exception as e:
        print(f"[VZ Rhetoric] RSS fetch failed ({source_name}): {type(e).__name__}: {str(e)[:80]}")
    return articles


def _fetch_gdelt(query, language='eng', days=3, max_records=25):
    """GDELT Doc API -- routed through the shared gateway.

    v1.1.0 (Jul 23 2026): the 8s timeout here was failing on essentially every
    call because this backend fires GDELT requests from seven trackers at once.
    The gateway serialises them and waits 25s, which is what GDELT actually
    needs under load. Direct path kept as fallback; article shape unchanged
    (`source` is a dict, carrying the domain).
    """
    if _GDELT_GATEWAY:
        raw = _gw_fetch(query, language=language, timespan=f'{days}d',
                        maxrecords=max_records, label=f'venezuela/{language}')
        return [{
            'title':       a.get('title', ''),
            'description': a.get('published', ''),
            'content':     a.get('title', ''),
            'url':         a.get('url', ''),
            'publishedAt': a.get('published', ''),
            'language':    language,
            'feed_type':   'gdelt',
            'source':      {'name': a.get('source') or 'GDELT'},
        } for a in raw]

    try:
        url = (
            f"https://api.gdeltproject.org/api/v2/doc/doc?query={quote_plus(query)}"
            f"&mode=ArtList&format=json&maxrecords={max_records}"
            f"&sourcelang={language}&timespan={days}d"
        )
        resp = requests.get(
            url,
            headers={'User-Agent': 'Mozilla/5.0 Asifah-Analytics-VZ-Tracker'},
            timeout=8
        )
        if resp.status_code == 429:
            print(f"[VZ Rhetoric] GDELT 429 — short-circuit")
            return []
        if resp.status_code != 200:
            return []
        try:
            data = resp.json()
        except ValueError:
            return []
        out = []
        for art in data.get('articles', []):
            out.append({
                'title':                 art.get('title', ''),
                'description':           art.get('seendate', ''),
                'content':               art.get('title', ''),
                'url':                   art.get('url', ''),
                'publishedAt':           art.get('seendate', ''),
                'language':              language,
                'feed_type':             'gdelt',
                'source':                {'name': art.get('domain', 'GDELT')},
            })
        return out
    except Exception as e:
        print(f"[VZ Rhetoric] GDELT fetch failed: {type(e).__name__}: {str(e)[:80]}")
        return []


def _fetch_newsapi(query='Venezuela', days=3, max_records=30, language='en'):
    """NewsAPI fetcher with quota guard."""
    if not NEWSAPI_KEY:
        return []
    try:
        from_date = (datetime.now(timezone.utc) - timedelta(days=days)).strftime('%Y-%m-%d')
        url = (
            f"https://newsapi.org/v2/everything?q={quote_plus(query)}"
            f"&from={from_date}&sortBy=publishedAt&pageSize={max_records}"
            f"&language={language}&apiKey={NEWSAPI_KEY}"
        )
        resp = requests.get(url, timeout=8)
        if resp.status_code != 200:
            return []
        try:
            data = resp.json()
        except ValueError:
            return []
        out = []
        for art in data.get('articles', []):
            out.append({
                'title':                 art.get('title', ''),
                'description':           art.get('description', ''),
                'content':               (art.get('title', '') or '') + ' ' + (art.get('description', '') or ''),
                'url':                   art.get('url', ''),
                'publishedAt':           art.get('publishedAt', ''),
                'language':              language,
                'feed_type':             'newsapi',
                'source':                art.get('source', {'name': 'NewsAPI'}),
            })
        return out
    except Exception as e:
        print(f"[VZ Rhetoric] NewsAPI fetch failed: {type(e).__name__}: {str(e)[:80]}")
        return []


def _fetch_brave(query='Venezuela', max_records=15):
    """Brave Search API fallback (tertiary)."""
    if not BRAVE_API_KEY:
        return []
    try:
        resp = requests.get(
            f"https://api.search.brave.com/res/v1/news/search?q={quote_plus(query)}&count={max_records}",
            headers={
                'X-Subscription-Token': BRAVE_API_KEY,
                'Accept': 'application/json',
            },
            timeout=8
        )
        if resp.status_code != 200:
            return []
        try:
            data = resp.json()
        except ValueError:
            return []
        out = []
        for art in data.get('results', []):
            out.append({
                'title':                 art.get('title', ''),
                'description':           art.get('description', ''),
                'content':               (art.get('title', '') or '') + ' ' + (art.get('description', '') or ''),
                'url':                   art.get('url', ''),
                'publishedAt':           art.get('age', ''),
                'language':              'en',
                'feed_type':             'brave',
                'source':                {'name': art.get('source', 'Brave')},
            })
        return out
    except Exception as e:
        print(f"[VZ Rhetoric] Brave fetch failed: {type(e).__name__}: {str(e)[:80]}")
        return []


def _fetch_all_articles():
    """Aggregate articles from all sources. Uses circuit breaker on GDELT."""
    all_articles = []
    source_counts = {'rss': 0, 'gdelt': 0, 'newsapi': 0, 'brave': 0,
                     'telegram': 0, 'reddit': 0, 'bluesky': 0}

    # ── RSS feeds ──
    feed_counts = {}
    for url, name, weight, lang in RSS_SOURCES:
        items = _fetch_rss(url, name, weight=weight, lang=lang)
        all_articles.extend(items)
        source_counts['rss'] += len(items)
        feed_counts[name] = len(items)
        time.sleep(0.2)
    source_counts['feeds'] = feed_counts

    # ── GDELT (with circuit breaker) ──
    # v1.1.0: an empty answer can just mean no matches, so the breaker trips
    # on two consecutive empties rather than the first one.
    gdelt_empty_run = 0
    for query_name, (query, lang) in GDELT_QUERIES.items():
        if gdelt_empty_run >= 2:
            break
        items = _fetch_gdelt(query, language=lang)
        gdelt_empty_run = 0 if items else gdelt_empty_run + 1
        all_articles.extend(items)
        source_counts['gdelt'] += len(items)
        time.sleep(0.5)  # rate limit

    # ── NewsAPI (only if GDELT+RSS < 20) ──
    article_count_so_far = len(all_articles)
    if article_count_so_far < 20:
        for q in ['Venezuela Delcy', 'Maduro court', 'PDVSA Chevron', 'Essequibo Guyana']:
            items = _fetch_newsapi(query=q)
            all_articles.extend(items)
            source_counts['newsapi'] += len(items)

    # ── Brave (tertiary fallback if STILL < 10) ──
    if len(all_articles) < 10:
        items = _fetch_brave(query='Venezuela Delcy Rodriguez')
        all_articles.extend(items)
        source_counts['brave'] += len(items)

    # Dedupe by URL
    seen_urls = set()
    deduped = []
    for art in all_articles:
        u = art.get('url', '')
        if u and u not in seen_urls:
            seen_urls.add(u)
            deduped.append(art)
        elif not u:
            deduped.append(art)  # keep articles with no URL (RSS sometimes)

    print(f"[VZ Rhetoric] Fetched {len(deduped)} unique articles "
          f"(rss={source_counts['rss']}, gdelt={source_counts['gdelt']}, "
          f"newsapi={source_counts['newsapi']}, brave={source_counts['brave']})")
    return deduped, source_counts


# ════════════════════════════════════════════════════════════════════
# ARTICLE CLASSIFIER + SCORER (Cuba pattern)
# ════════════════════════════════════════════════════════════════════

def _article_text(article):
    return ((article.get('title', '') or '') + ' ' +
            (article.get('description', '') or '') + ' ' +
            (article.get('content', '') or '')).lower()


def _score_article_for_actor(article, actor_key, actor_def):
    """
    Score one article against one actor's keywords + tripwires.
    Returns (score 0-4, matched_phrase or None, kind).

    kind is 'tripwire', 'hedged_tripwire', 'keyword' or None. A tripwire's
    FINAL weight is decided per actor in _classify_articles, once we know how
    many distinct outlets carried it -- one headline is not an event.
    """
    text = _article_text(article)
    if not text.strip():
        return 0, None, None

    for tw in actor_def.get('tripwires', []):
        if tw.lower() in text:
            if _is_hedged(text):
                # A possibility, not an event: falls through to keyword scoring.
                kw_score, kw = _keyword_score(article, actor_def)
                return max(kw_score, 1), (kw or tw), 'hedged_tripwire'
            return 4, tw, 'tripwire'

    kw_score, kw = _keyword_score(article, actor_def)
    if not kw:
        return 0, None, None
    return kw_score, kw, 'keyword'


def _keyword_score(article, actor_def):
    text = _article_text(article)
    matched_kw = None
    for kw in actor_def.get('keywords', []):
        if kw.lower() in text:
            matched_kw = kw
            break
    if not matched_kw:
        return 0, None
    feed_type = article.get('feed_type', 'rss')
    base_weight = article.get('source_weight_override',
                              SOURCE_WEIGHTS.get(feed_type, 0.85))
    # high-credibility = warning level; standard = rhetoric level
    return (2 if base_weight >= 0.95 else 1), matched_kw


def _classify_articles(articles):
    """
    Classify articles against all actors. Returns actor_results dict.
    Each entry has: actor_score (max severity), statement_count,
    escalation_level, escalation_label, top_articles, evidence, etc.

    v1.1.0 evidence rule for tripwires (per actor):
      2+ distinct non-social outlets -> L4  (corroborated)
      1 outlet                       -> L2  (single source -- approaching)
      social feeds only              -> L2  (rumour lane)
    Hedged tripwire text never counts as a tripwire.
    """
    actor_results = {}
    tw_hits = {}
    for actor_key, actor_def in ACTORS.items():
        actor_results[actor_key] = {
            'name':                 actor_def['name'],
            'flag':                 actor_def['flag'],
            'icon':                 actor_def['icon'],
            'color':                actor_def['color'],
            'role':                 actor_def['role'],
            'description':          actor_def['description'],
            'butterfly_boost':      actor_def.get('butterfly_boost'),
            'actor_score':          0,
            'statement_count':      0,
            'escalation_level':     0,
            'escalation_label':     'Stable',
            'escalation_color':     '#6b7280',
            'escalation_phrase':    None,
            'silence_alert':        True,
            'top_articles':         [],
            'articles':             [],
            'outlets':              [],
        }
        tw_hits[actor_key] = {'outlets': set(), 'social': set(), 'phrases': [],
                              'hedged': 0}

    for art in articles:
        outlet = _outlet_of(art)
        is_social = art.get('feed_type') in SOCIAL_FEED_TYPES
        for actor_key, actor_def in ACTORS.items():
            score, phrase, kind = _score_article_for_actor(art, actor_key, actor_def)
            if score == 0:
                continue
            result = actor_results[actor_key]
            result['statement_count'] += 1
            if outlet not in result['outlets']:
                result['outlets'].append(outlet)
            hits = tw_hits[actor_key]
            if kind == 'tripwire':
                (hits['social'] if is_social else hits['outlets']).add(outlet)
                if phrase not in hits['phrases']:
                    hits['phrases'].append(phrase)
            elif kind == 'hedged_tripwire':
                hits['hedged'] += 1
            if kind != 'tripwire' and score > result['actor_score']:
                result['actor_score'] = score
                result['escalation_phrase'] = phrase
            art_record = dict(art)
            art_record['escalation_level'] = score
            art_record['trigger_phrase'] = phrase
            art_record['match_kind'] = kind
            art_record['outlet'] = outlet
            result['articles'].append(art_record)

    # Finalize per actor: grade the tripwire evidence, then set the level.
    for actor_key, result in actor_results.items():
        hits = tw_hits[actor_key]
        n_out = len(hits['outlets'])
        if n_out >= TRIPWIRE_CORROBORATION:
            tw_level, grade = 4, 'corroborated'
        elif n_out == 1:
            # v1.1.1 (Nov 4 pm): L3+ needs 2+ outlets -- one outlet is L2 (approaching)
            tw_level, grade = 2, 'single_source'
        elif hits['social']:
            tw_level, grade = 2, 'rumint'
        else:
            tw_level, grade = 0, 'none'
        if tw_level > result['actor_score']:
            result['actor_score'] = tw_level
            result['escalation_phrase'] = hits['phrases'][0] if hits['phrases'] else result['escalation_phrase']
        # Tripwire articles carry the graded weight, not a flat 4.
        for a in result['articles']:
            if a.get('match_kind') == 'tripwire':
                a['escalation_level'] = tw_level
        result['articles'].sort(key=lambda a: -int(a.get('escalation_level') or 0))
        result['top_articles'] = result['articles'][:5]
        result['evidence'] = {
            'tripwire_grade':    grade,
            'tripwire_phrases':  hits['phrases'][:4],
            'tripwire_outlets':  sorted(hits['outlets'])[:6],
            'social_only':       bool(hits['social']) and not hits['outlets'],
            'hedged_skipped':    hits['hedged'],
            'outlet_count':      len(result['outlets']),
        }
        lvl = result['actor_score']
        result['escalation_level'] = lvl
        meta = ESCALATION_LEVELS.get(lvl, ESCALATION_LEVELS[0])
        result['escalation_label'] = meta['label']
        result['escalation_color'] = meta['color']
        if result['statement_count'] > 0:
            result['silence_alert'] = False
        result['outlets'] = result['outlets'][:12]

    return actor_results


# ════════════════════════════════════════════════════════════════════
# VECTOR COMPUTERS (6 vectors)
# ════════════════════════════════════════════════════════════════════

def _ladder_detect(articles, ladder, max_signals=10):
    """Shared ladder reader for every vector (v1.1.0).

    Old behaviour: the highest phrase found in ANY single headline set the
    level -- so one story containing 'caribbean war' made Essequibo L5.
    New behaviour, per platform ruling (L3+ needs 2+ outlets):
      * hedged text counts only toward L1-L2
      * a rung at L3+ needs TRIPWIRE_CORROBORATION distinct outlets
      * a rung at L3+ with one outlet reads as L2 and is flagged
        'uncorroborated' in its signal, so the reader can still see it
    Returns (level, signals). Signals carry outlet + evidence grade.
    """
    rung_outlets = {}     # lvl -> set(outlets) (unhedged)
    rung_hedged = {}      # lvl -> set(outlets) (hedged)
    first_hit = {}        # (lvl, outlet) -> signal dict
    for lvl in sorted(ladder.keys(), reverse=True):
        for phrase in ladder[lvl]:
            ph = phrase.lower()
            for art in articles:
                text = ((art.get('title', '') or '') + ' ' +
                        (art.get('description', '') or '')).lower()
                if ph not in text:
                    continue
                outlet = _outlet_of(art)
                hedged = _is_hedged(text)
                (rung_hedged if hedged else rung_outlets).setdefault(lvl, set()).add(outlet)
                key = (lvl, outlet)
                if key not in first_hit:
                    first_hit[key] = {
                        'article':   art.get('title', ''),
                        'level':     lvl,
                        'phrase':    phrase,
                        'published': art.get('publishedAt', ''),
                        'outlet':    outlet,
                        'url':       art.get('url', ''),
                        'hedged':    hedged,
                    }

    level = 0
    for lvl in sorted(ladder.keys(), reverse=True):
        n = len(rung_outlets.get(lvl, ()))
        if lvl >= 3 and n >= TRIPWIRE_CORROBORATION:
            level = lvl
            break
        if lvl >= 3 and n == 1:
            level = max(level, 2)
        elif lvl <= 2 and (n or rung_hedged.get(lvl)):
            level = max(level, lvl)
    # Hedged L3+ mentions are visible but only lift the reading to L1.
    if level == 0 and any(l >= 3 for l in rung_hedged):
        level = 1

    signals = []
    for (lvl, outlet), sig in first_hit.items():
        n = len(rung_outlets.get(lvl, ()))
        if sig['hedged']:
            sig['evidence'] = 'hedged'
        elif lvl >= 3:
            sig['evidence'] = 'corroborated' if n >= TRIPWIRE_CORROBORATION else 'uncorroborated'
        else:
            sig['evidence'] = 'reported'
        sig['outlets_at_level'] = n
        signals.append(sig)
    signals.sort(key=lambda x: (-x['level'], x['evidence'] != 'corroborated'))
    return level, signals[:max_signals]


def _detect_civilian_pressure(articles):
    """Civilian pressure: blackouts, scarcity, hyperinflation, healthcare."""
    return _ladder_detect(articles, CIVILIAN_PRESSURE_TRIGGERS, 10)


def _detect_earthquake_political(articles):
    """
    Legitimacy-under-strain from the disaster -- POLITICAL signals ONLY
    (government response capacity, aid bottlenecks, relief-failure unrest).
    Raw counts (magnitude / casualties / displaced) are SENSOR data and live
    in venezuela_humanitarian.py, NOT here.
    """
    return _ladder_detect(articles, EARTHQUAKE_POLITICAL_TRIGGERS, 10)


def _detect_relief_foothold(articles):
    """
    Relief-as-foothold: external sponsors (Iran / Russia / China) offering
    "disaster relief" as a Coalition ACCESS pretext into a weak transitional
    government. Each hit feeds that hub's presence read -- the earthquake
    becomes a Coalition VECTOR, not just a humanitarian fact.
    Returns {hub: [signal dicts]} (only hubs with hits appear).
    """
    foothold = {}
    for hub, phrases in RELIEF_FOOTHOLD_KEYWORDS.items():
        for phrase in phrases:
            for art in articles:
                text = ((art.get('title', '') or '') + ' ' +
                        (art.get('description', '') or '')).lower()
                if phrase.lower() in text and not _is_hedged(text):
                    foothold.setdefault(hub, []).append({
                        'article':   art.get('title', ''),
                        'phrase':    phrase,
                        'published': art.get('publishedAt', ''),
                        'outlet':    _outlet_of(art),
                    })
                    break  # one hit per phrase is enough
    return foothold


def _detect_migration(articles):
    """Bidirectional migration: out + return. Returns net modifier."""
    out_max, out_signals = _ladder_detect(articles, MIGRATION_OUT_TRIGGERS, 10)
    return_max, return_signals = _ladder_detect(articles, MIGRATION_RETURN_TRIGGERS, 10)
    out_mod_map = {0: 0, 1: 1, 2: 3, 3: 5, 4: 7, 5: 8}
    ret_mod_map = {0: 0, 1: -1, 2: -3, 3: -5, 4: -7, 5: -8}
    net_mod = out_mod_map[out_max] + ret_mod_map[return_max]
    return out_max, out_signals, return_max, return_signals, net_mod


def _detect_oil_extraction(articles):
    """PDVSA / Chevron / dark fleet detection."""
    return _ladder_detect(articles, OIL_EXTRACTION_TRIGGERS, 8)


def _detect_essequibo(articles):
    """Territorial dispute escalation."""
    return _ladder_detect(articles, ESSEQUIBO_TRIGGERS, 6)


def _detect_diplomatic_track(articles):
    """
    US-VZ détente / diplomatic track detection.
    Canonical pattern from Iran/Israel/Lebanon trackers.
    Returns (max_level, signals, modifier).
    """
    max_level, signals = _ladder_detect(articles, DIPLOMATIC_TRIGGERS, 6)
    modifier = DIPLOMATIC_MODIFIER_MAP.get(max_level, 0)
    return max_level, signals, modifier


def _detect_transition_track(articles):
    """Where the election/transition process has got to, plus spoilers.

    Stage is read with the same ladder rule (stage 3+ needs two outlets) --
    a single outlet saying 'election date set' is a claim, not a calendar.
    Spoilers are unhedged mentions only, graded by outlet count.
    Returns a dict ready for the payload.
    """
    stage, stage_signals = _ladder_detect(articles, TRANSITION_STAGES, 8)
    spoiler_outlets, spoiler_social, spoiler_hits = set(), set(), []
    for art in articles:
        text = _article_text(art)
        for ph in TRANSITION_SPOILERS:
            if ph in text and not _is_hedged(text):
                o = _outlet_of(art)
                if art.get('feed_type') in SOCIAL_FEED_TYPES:
                    spoiler_social.add(o)
                else:
                    spoiler_outlets.add(o)
                if len(spoiler_hits) < 6:
                    spoiler_hits.append({'article': art.get('title', ''), 'phrase': ph,
                                         'outlet': o, 'url': art.get('url', '')})
                break
    spoiler_grade = _grade_evidence(spoiler_outlets or spoiler_social,
                                    social_only=bool(spoiler_social) and not spoiler_outlets)
    spoiler_level = {'corroborated': 3, 'single_source': 2, 'rumint': 1}.get(spoiler_grade, 0)
    return {
        'stage':          stage,
        'stage_text':     TRANSITION_STAGE_TEXT.get(stage, ''),
        'stage_signals':  stage_signals,
        'spoiler_level':  spoiler_level,
        'spoiler_grade':  spoiler_grade,
        'spoiler_signals': spoiler_hits,
    }


def _compute_vectors(actor_results, civ_press_lvl, oil_lvl, essequibo_lvl,
                     migration_net_mod):
    """
    Compute 6 composite vectors from actor scores + signal levels.
    Returns dict with us_pressure, regime_legitimacy, adversary_access,
    oil_extraction, migration_outflow, essequibo_dispute.
    """
    def max_score(*actor_keys):
        return max((actor_results.get(k, {}).get('actor_score', 0)
                    for k in actor_keys), default=0)

    us_pressure = max_score('us_government', 'us_sanctions_regulatory',
                            'us_military_posture', 'us_vz_envoys')

    # Regime legitimacy: opposition strength INVERSE + government fracture
    opp = actor_results.get('vz_opposition', {}).get('actor_score', 0)
    govt_int = max_score('vz_delcy_rodriguez', 'vz_jorge_rodriguez',
                         'vz_yvan_gil', 'vz_internal_security')
    # If opposition is high AND govt cohesion is low → high fracture
    regime_legitimacy = max(opp, max(0, 4 - govt_int) if opp >= 3 else opp)

    adversary_access = max_score('russia_vz_axis', 'china_vz_axis', 'iran_vz_axis',
                                 'hizballah_vz_signals')

    oil_extraction = oil_lvl
    migration_outflow_lvl = min(5, max(0, migration_net_mod // 2 + 1))
    essequibo_dispute = essequibo_lvl

    return {
        'us_pressure':         us_pressure,
        'regime_legitimacy':   regime_legitimacy,
        'adversary_access':    adversary_access,
        'oil_extraction':      oil_extraction,
        'migration_outflow':   migration_outflow_lvl,
        'essequibo_dispute':   essequibo_dispute,
    }


# ════════════════════════════════════════════════════════════════════
# CROSS-THEATER FINGERPRINT READS
# Reads US, Cuba, Iran, Russia, China fingerprints from Redis.
# ════════════════════════════════════════════════════════════════════

CROSS_THEATER_KEYS = [
    'us', 'cuba', 'iran', 'russia', 'china',
]

def _read_crosstheater_fingerprints():
    """
    Read cross-theater fingerprints. Tries multiple key conventions
    (canonical platform pattern). Returns dict by source theater.
    """
    out = {}
    for theater in CROSS_THEATER_KEYS:
        keys_to_try = [
            f'fingerprint:{theater}:current',
            f'fingerprint:{theater}',
            f'rhetoric:{theater}:latest',
        ]
        for key in keys_to_try:
            fp = _redis_get(key)
            if fp:
                # If it's the full latest payload, extract fingerprint-like fields
                if isinstance(fp, dict):
                    out[theater] = fp
                    break
    return out


# ════════════════════════════════════════════════════════════════════
# FINGERPRINT WRITER
# Writes VZ fingerprint with canonical schema (diplomatic_active /
# ceasefire_level / diplomatic_modifier) so other trackers can read.
# ════════════════════════════════════════════════════════════════════

def _write_vz_fingerprint(actor_results, vectors, civ_press_lvl,
                          migration_net_mod, diplomatic_lvl,
                          diplomatic_mod, essequibo_lvl):
    """
    Write VZ cross-theater fingerprint to Redis. Canonical schema.
    """
    actors_compact = {k: {kk: v[kk] for kk in v if kk not in ('articles', 'top_articles')}
                      for k, v in actor_results.items()}
    fingerprint = {
        'theater':                 'venezuela',
        'theatre_label':           THEATRE_LABELS.get(vectors.get('us_pressure', 0), 'Stable'),
        'theatre_band':            THEATRE_BANDS.get(vectors.get('us_pressure', 0), 'STABLE'),
        'actor_scores':            {k: v.get('actor_score', 0) for k, v in actor_results.items()},
        'vectors':                 vectors,
        'civilian_pressure_level': civ_press_lvl,
        'migration_net_modifier':  migration_net_mod,
        'essequibo_level':         essequibo_lvl,

        # ── Canonical diplomatic schema (mirrors Iran/Israel/Lebanon) ──
        'diplomatic_active':       diplomatic_lvl >= 2,
        'ceasefire_level':         diplomatic_lvl,
        'diplomatic_modifier':     diplomatic_mod,

        'updated_at':              datetime.now(timezone.utc).isoformat(),
    }
    _redis_set(FINGERPRINT_KEY, fingerprint, ttl=86400)

    # ── Rim Emission Pass (Jul 2026): canonical hub-agnostic key ──
    # The Russia wheel's _read_spoke_fingerprints() reads
    # crosstheater:venezuela:fingerprint -- the legacy
    # fingerprint:venezuela:current naming predates the canonical schema
    # (same key-name gremlin as Azerbaijan). node_class = contested_node:
    # VZ is a spoke on THREE wheels at once (Iran/Russia/China) + US pressure.
    try:
        _us = vectors.get('us_pressure', 0)
        _ru = (actor_results.get('russia_vz_axis', {}) or {}).get('actor_score', 0)
        _ir = (actor_results.get('iran_vz_axis', {}) or {}).get('actor_score', 0)
        _cn = (actor_results.get('china_vz_axis', {}) or {}).get('actor_score', 0)
        _redis_set('crosstheater:venezuela:fingerprint', {
            'ts':         datetime.now(timezone.utc).isoformat(),
            'country':    'venezuela',
            'node_class': 'contested_node',
            'level':      max(_us, _ru, _ir, _cn),
            'score':      fingerprint.get('actor_scores', {}).get('us_pressure', 0),
            'inbound': {
                'us_level': _us, 'russia_level': _ru,
                'iran_level': _ir, 'china_level': _cn,
                'dual_meddle': _us >= 2 and _ru >= 2,
                'hubs_active': [h for h, l in
                                [('russia', _ru), ('iran', _ir), ('china', _cn)] if l >= 2],
            },
            'civilian_pressure': civ_press_lvl,
            'essequibo_level':   essequibo_lvl,
        })
        print('[Venezuela Rhetoric] Canonical spoke fingerprint written (crosstheater:venezuela:fingerprint)')
    except Exception as _ce:
        print(f'[Venezuela Rhetoric] Canonical fingerprint write failed: {_ce}')

    return fingerprint


# --------------------------------------------------------------------
# MULTI-HUB NODE EMIT (canonical, reusable)
# Venezuela is a spoke on THREE wheels at once (Iran / Russia / China) --
# an EXPEDITIONARY node, not a regional proxy. It emits a hub_presence slice
# into the shared cross-theater dict; each hub's wheel reads its own slice and
# the GPI synthesizes each hub's worldwide footprint. REUSABLE CONTRACT: any
# multi-wheel node (Azerbaijan, Cuba, ...) clones this exact shape.
# --------------------------------------------------------------------

HUB_AXIS_MAP = {
    'iran':   {'actor': 'iran_vz_axis',   'role': 'IRGC / gasoline / gold-for-fuel'},
    'russia': {'actor': 'russia_vz_axis', 'role': 'Rosneft / debt / military advisors'},
    'china':  {'actor': 'china_vz_axis',  'role': 'BRI / CNPC / CITIC'},
}


HUB_PLAIN = {
    'iran':   'Iran',
    'russia': 'Russia',
    'china':  'China',
}


def _hub_reading(hub, lvl, ar, feed_n, relief):
    """One plain sentence on what this hub's reading means this cycle."""
    name = HUB_PLAIN.get(hub, hub.title())
    n = ar.get('statement_count', 0) or 0
    ev = (ar.get('evidence') or {})
    grade = ev.get('tripwire_grade', 'none')
    outlets = ev.get('outlet_count', 0)
    if n == 0 and not feed_n:
        return (f'No {name}-Venezuela reporting reached the scanners this cycle, '
                f'so this reading is unread, not calm.')
    if n == 0:
        return (f'The {name}-Venezuela feed returned {feed_n} items but none matched '
                f'this axis -- a measured quiet.')
    if grade == 'corroborated':
        return (f'{name}: a high-impact development is reported by {len(ev.get("tripwire_outlets", []))} '
                f'separate outlets ("{(ev.get("tripwire_phrases") or [""])[0]}").')
    if grade == 'single_source':
        return (f'{name}: one outlet reports a high-impact development '
                f'("{(ev.get("tripwire_phrases") or [""])[0]}") -- not yet corroborated.')
    if grade == 'rumint':
        return f'{name}: a high-impact claim is circulating on social media only (rumour lane).'
    tail = ' Relief offers since the earthquake count as access.' if relief else ''
    return (f'{name}: routine coverage -- {n} item{"s" if n != 1 else ""} from '
            f'{outlets} outlet{"s" if outlets != 1 else ""}, nothing high-impact.{tail}')


def _build_hub_presence(actor_results, prior_hubs, relief_foothold=None, feed_counts=None):
    """
    Re-project the existing sponsor-axis scores into the canonical multi-hub
    presence schema -- NO new scanning, a new SHAPE over data already computed.
    Each hub: {level, role, trajectory, signals, relief_foothold}. Trajectory
    compares against the prior fingerprint slice (absence-honest: no prior ->
    'steady').

    relief_foothold (from _detect_relief_foothold) makes the earthquake a
    Coalition VECTOR: a sponsor delivering disaster relief into a weak
    transitional government IS establishing access -- it annotates the hub's
    signals and floors presence at L2 (foothold present). Modest by design:
    relief alone does not push a hub above L2; combined with axis signals it
    contributes to the coalition read.
    """
    relief_foothold = relief_foothold or {}
    hub_presence = {}
    for hub, spec in HUB_AXIS_MAP.items():
        ar = actor_results.get(spec['actor'], {}) or {}
        lvl = ar.get('actor_score', 0)
        signals = []
        for art in ar.get('top_articles', [])[:3]:
            title = (art.get('title') or art.get('trigger_phrase') or '').strip()
            if title:
                signals.append(title[:80])
        # Relief-as-foothold: annotate the hub + floor presence at L2 (access present)
        rf = relief_foothold.get(hub, [])
        if rf:
            for r in rf[:2]:
                tag = 'relief-as-access: ' + (r.get('article') or r.get('phrase') or '')[:64]
                if tag not in signals:
                    signals.append(tag)
            if lvl < 2:
                lvl = 2
        prior_lvl = (prior_hubs.get(hub, {}) or {}).get('level')
        if prior_lvl is None:
            trajectory = 'steady'
        elif lvl > prior_lvl:
            trajectory = 'rising'
        elif lvl < prior_lvl:
            trajectory = 'receding'
        else:
            trajectory = 'steady'
        feed_n = (feed_counts or {}).get(AXIS_FEEDS.get(hub, ''), 0) if feed_counts is not None else None
        n_items = ar.get('statement_count', 0) or 0
        hub_presence[hub] = {
            'level':           lvl,
            'role':            spec['role'],
            'trajectory':      trajectory,
            'signals':         signals,
            'relief_foothold': bool(rf),
            # v1.1.0 -- what the number means, and whether it was read at all
            'reading':         _hub_reading(hub, lvl, ar, feed_n or 0, bool(rf)),
            'items':           n_items,
            'axis_feed_items': feed_n,
            'evidence':        (ar.get('evidence') or {}).get('tripwire_grade', 'none'),
            'coverage':        ('unread' if (n_items == 0 and not feed_n) else
                                'quiet' if n_items == 0 else 'reporting'),
        }
    return hub_presence


def _compute_coalition(hub_presence):
    """
    Local Coalition convergence read -- the INVERSE of Iran Unity-of-Fronts:
    many external sponsors converging on ONE foothold (not one hub coordinating
    many spokes). Non-linear ladder:
      0 hubs -> 0 (no coalition)   1 hub -> 1 (single-patron access)
      2 hubs -> 3 (hedging coalition -- non-linear jump)
      3 hubs -> 4 (full multipolar Caribbean foothold)
      + shared anti-US frame across >=2 hubs -> +1 (max 5)
    Absence-honest: under US-VZ detente the sponsors recede -> low/no coalition.
    """
    ACTIVE = 2
    elevated = {h: d for h, d in hub_presence.items() if d.get('level', 0) >= ACTIVE}
    n = len(elevated)
    if n <= 1:
        level = n
    elif n == 2:
        level = 3
    else:
        level = 4
    frame_hits = {}
    for h, d in elevated.items():
        for s in d.get('signals', []):
            frame_hits.setdefault(s[:30].lower(), []).append(h)
    shared_frame = {k: v for k, v in frame_hits.items() if len(v) >= 2}
    boosted = bool(shared_frame and n >= 2)
    if boosted and level < 5:
        level = min(level + 1, 5)
    # Reading is keyed to the ACTUAL sponsor count (n), NOT the boosted level --
    # a boosted 2-hub read is still "two sponsors," just with synchronized framing.
    reading = {
        0: 'no sponsor coalition -- single-patron access at most',
        1: 'single-patron access',
        2: 'hedging coalition -- two sponsors converging on the foothold',
        3: 'full multipolar Caribbean foothold -- three sponsors converging',
    }.get(n, 'sponsor access')
    if boosted:
        reading += ' with synchronized anti-US framing'
    return {
        'level': level,
        'detail': {
            'elevated_hubs': {h: d.get('level', 0) for h, d in elevated.items()},
            'hub_count':     n,
            'shared_frame':  list(shared_frame.keys())[:5],
            'reading':       reading,
        },
    }


def _emit_vz_multihub(actor_results, vectors, theatre_level, hub_presence=None, coalition=None):
    """
    STEP 1 -- Multi-hub emit. Write Venezuela's slice into the SHARED
    cross-theater fingerprint dict (rhetoric:crosstheater:fingerprints) -- the
    wheel-readable location that Yemen/Lebanon/Iraq/Syria already use.

    VZ is an EXPEDITIONARY node (node_class), NOT a regional proxy: any hub's
    wheel reads hub_presence[<hub>]; the GPI synthesizes each hub's worldwide
    footprint. Read-merge-write so ME slices are never clobbered.

    hub_presence/coalition may be passed in precomputed (single source of truth
    shared with the interpreter); computed here only if not supplied.
    """
    try:
        existing = _redis_get(CROSSTHEATER_KEY) or {}
        if hub_presence is None:
            prior = existing.get('venezuela') if isinstance(existing.get('venezuela'), dict) else {}
            prior_hubs = prior.get('hub_presence', {}) if isinstance(prior, dict) else {}
            hub_presence = _build_hub_presence(actor_results, prior_hubs)
        if coalition is None:
            coalition = _compute_coalition(hub_presence)

        # Generic spoke fields (any wheel's generic read works off these)
        top_phrases = []
        for hub, d in hub_presence.items():
            for s in d.get('signals', [])[:2]:
                if s and s not in top_phrases:
                    top_phrases.append(s)
        named_targets = list(hub_presence.keys())

        existing['venezuela'] = {
            'ts':               datetime.now(timezone.utc).isoformat(),
            'theatre':          'Venezuela',
            'node_class':       'expeditionary',   # far node -- wheels must NOT fold into regional proxy counts
            'level':            theatre_level,
            'top_phrases':      top_phrases[:5],
            'named_targets':    named_targets[:8],
            'hub_presence':     hub_presence,        # {iran,russia,china}: {level, role, trajectory, signals}
            'coalition_level':  coalition['level'],
            'coalition_detail': coalition['detail'],
        }
        _redis_set(CROSSTHEATER_KEY, existing, ttl=8 * 3600)
        print(f"[VZ Rhetoric] Multi-hub slice written: coalition L{coalition['level']} "
              f"({coalition['detail']['hub_count']} hubs elevated)")
        return existing['venezuela']
    except Exception as e:
        print(f"[VZ Rhetoric] Multi-hub emit failed: {type(e).__name__}: {e}")
        return {}


# ════════════════════════════════════════════════════════════════════
# SPOKE KEYS  (v1.1.0 -- Nov 4 2026)
# spoke:{hub}:venezuela is the first, richest convention spoke_wheel_reader
# resolves. Writing it gives each wheel a plain top_signal and a trajectory
# instead of a bare number inferred from the hub-agnostic fingerprint.
# ════════════════════════════════════════════════════════════════════
SPOKE_TTL = 30 * 3600         # outlasts the 12h scan; the reader's 24h freshness gate judges staleness
_TRAJ_MAP = {'rising': 'expanding', 'receding': 'contracting', 'steady': 'holding'}



# v1.2.0 (Dec 6 2026): the new plumbing -- Russian, Chinese and Iranian state media
# are listed, never scored (Venezuela's own state media is untouched: it IS the
# government's rhetoric this tracker reads); ripple chains and the standing
# unasked question ride on the payload.
try:
    from wha_discipline import split_voice, attach as _attach_discipline
    from wha_ripples import RIPPLES as _RIPPLES, UNASKED as _UNASKED, RIPPLES_AS_OF as _RIPPLES_AS_OF
except ImportError:                                   # pragma: no cover
    def split_voice(a): return list(a), []
    def _attach_discipline(result, **kw): return result
    _RIPPLES, _UNASKED, _RIPPLES_AS_OF = {}, {}, ''

def _write_hub_spokes(hub_presence, us_level, us_sentence, articles=None):
    written = []
    now = datetime.now(timezone.utc).isoformat()
    for hub, d in (hub_presence or {}).items():
        conf = {'corroborated': 'corroborated', 'single_source': 'single_source',
                'rumint': 'rumour'}.get(d.get('evidence'), 'reported' if d.get('items') else 'no_evidence')
        payload = {
            'ts':          now,
            'hub':         hub,
            'country':     'venezuela',
            'level':       int(d.get('level', 0) or 0),
            'role':        d.get('role', ''),
            'top_signal':  d.get('reading', ''),
            'coverage':    d.get('coverage', ''),
            'items':       d.get('items', 0),
            'relationship': 'sponsor_access',
            'trajectory':  {'direction': _TRAJ_MAP.get(d.get('trajectory'), 'holding'),
                            'level': int(d.get('level', 0) or 0),
                            'confidence': conf},
            'source':      'rhetoric_tracker_venezuela v1.1.0',
        }
        if _redis_set(f'spoke:{hub}:venezuela', payload, ttl=SPOKE_TTL):
            written.append(hub)
    # The US side: Washington is the dominant outside actor in Venezuela now.
    # Dec 24 2026: read from headlines that name both sides (us_spokes.py), so
    # the line says whether it is support, talks or pressure. The old sentence
    # ("US pressure on Venezuela is quiet") is kept only as the fallback.
    us_done = None
    if articles is not None:
        try:
            import us_spoke_countries
            us_done = us_spoke_countries.run('venezuela', articles)
        except Exception as e:
            print(f'[VZ Rhetoric] US spoke fell back to the older read: {str(e)[:80]}')
    if us_done:
        written.append('us')
    elif _redis_set('spoke:us:venezuela', {
            'ts': now, 'hub': 'us', 'country': 'venezuela',
            'level': int(us_level or 0), 'top_signal': us_sentence,
            'relationship': 'transition_sponsor',
            'source': 'rhetoric_tracker_venezuela v1.1.0'}, ttl=SPOKE_TTL):
        written.append('us')
    print(f'[VZ Rhetoric] Spoke keys written: {written}')
    return written


# ════════════════════════════════════════════════════════════════════
# HIZBALLAH NODE  (v1.1.0 -- Nov 4 2026)
# Margarita Island hook for the coming shared Latin America Hizballah module
# (Tri-Border Area + Margarita). Two lanes, never merged:
#   corroborated -- 2+ distinct outlets, unhedged
#   rumint       -- one outlet, hedged wording, or social-only. In scope,
#                   labelled, and graduates when a second outlet confirms.
# Written to hizballah_latam:venezuela for that module (and ME Hizballah)
# to read. It is deliberately NOT a spoke:* key -- Hizballah is not a hub
# wheel, and a spoke key would make spoke_wheel_reader invent one.
# ════════════════════════════════════════════════════════════════════
HIZBALLAH_NODE_KEY = 'hizballah_latam:venezuela'
MARGARITA_TERMS = ('margarita', 'nueva esparta', 'porlamar', 'isla margarita')
HIZBALLAH_TERMS = ('hezbollah', 'hizballah', 'hizbollah', 'hezbolá', 'hizbulá', 'hizbolá')


def _build_hizballah_node(articles):
    corro_outlets, rum_outlets, items = set(), set(), []
    margarita_hits = 0
    for art in articles:
        text = _article_text(art)
        if not any(t in text for t in HIZBALLAH_TERMS):
            continue
        if 'venezuel' not in text and not any(m in text for m in MARGARITA_TERMS):
            continue
        outlet = _outlet_of(art)
        margarita = any(m in text for m in MARGARITA_TERMS)
        margarita_hits += 1 if margarita else 0
        rumour = _is_hedged(text) or art.get('feed_type') in SOCIAL_FEED_TYPES
        (rum_outlets if rumour else corro_outlets).add(outlet)
        if len(items) < 6:
            items.append({'title': art.get('title', ''), 'outlet': outlet,
                          'url': art.get('url', ''), 'margarita': margarita,
                          'lane': 'rumint' if rumour else 'reported',
                          'published': art.get('publishedAt', '')})
    if len(corro_outlets) >= TRIPWIRE_CORROBORATION:
        lane, level = 'corroborated', 3
    elif corro_outlets:
        lane, level = 'single_source', 2
    elif rum_outlets:
        lane, level = 'rumint', 1
    else:
        lane, level = 'none', 0
    if lane == 'none':
        sentence = ('No Hizballah-Venezuela reporting this cycle. Absence of reporting '
                    'is not evidence of absence -- this network is built to be quiet.')
    elif lane == 'rumint':
        sentence = ('Hizballah-Venezuela claims are circulating but only as rumour or '
                    'hedged reporting -- held in the rumour lane until a second outlet confirms.')
    elif lane == 'single_source':
        sentence = ('One outlet reports Hizballah activity tied to Venezuela'
                    + (' (Margarita Island)' if margarita_hits else '') +
                    ' -- not yet corroborated.')
    else:
        sentence = (f'{len(corro_outlets)} separate outlets report Hizballah activity tied to Venezuela'
                    + (' including Margarita Island' if margarita_hits else '') +
                    '. Read it with the Tri-Border Area: the question is whether this is one network.')
    node = {
        'ts':              datetime.now(timezone.utc).isoformat(),
        'country':         'venezuela',
        'level':           level,
        'lane':            lane,
        'sentence':        sentence,
        'margarita_items': margarita_hits,
        'reported_outlets': sorted(corro_outlets)[:8],
        'rumint_outlets':  sorted(rum_outlets)[:8],
        'items':           items,
        'local_read':      ('Local: a confirmed cell or financier on Margarita would test the '
                            'interim government\'s promise to Washington to end Hizballah/Iran activity.'),
        'regional_read':   ('Regional: links Venezuela to the Tri-Border Area (Argentina, Brazil, '
                            'Paraguay) finance network.'),
        'source':          'rhetoric_tracker_venezuela v1.1.0',
    }
    _redis_set(HIZBALLAH_NODE_KEY, node, ttl=SPOKE_TTL)
    return node


# ════════════════════════════════════════════════════════════════════
# DISASTER SENSOR CROSS-READ (venezuela_humanitarian.py -- Jul 2026)
# Sensor below, analyst above: the sensor publishes raw seismic facts to
# humanitarian:venezuela:latest; this tracker READS them and assigns meaning
# (gate + capped composite strain + top_signal). Absence-honest: missing or
# stale sensor -> empty dict -> every consumer no-ops.
# ════════════════════════════════════════════════════════════════════

DISASTER_SENSOR_KEY = 'humanitarian:venezuela:latest'

def _read_disaster_sensor():
    """Read the VZ humanitarian sensor's disaster_state. {} when absent."""
    try:
        payload = _redis_get(DISASTER_SENSOR_KEY)
        if isinstance(payload, dict):
            state = payload.get('disaster_state')
            if isinstance(state, dict):
                return state
    except Exception as e:
        print(f'[VZ Rhetoric] Disaster sensor read error: {str(e)[:100]}')
    return {}


# ════════════════════════════════════════════════════════════════════
# L5 RESERVATION CONTRACT — GATE LOGIC
# Real triggers for kinetic / humanitarian / economic.
# Diplomatic = scaffold (audit weekend).
# Kinetic = ceasefire-aware via US-VZ détente (mirrors US tracker).
# ════════════════════════════════════════════════════════════════════

def _compute_vz_l5_gate(actor_results, vectors, civ_press_lvl, oil_lvl,
                        migration_out_max, diplomatic_lvl, essequibo_lvl,
                        cross_theater_fps, disaster_state=None):
    """
    Per L5 Reservation Contract: VZ L5 "Active Crisis" requires
    explicit axis trigger.

    KINETIC: REAL — fires if us_military_posture L4+ OR essequibo L4+ AND
             US-VZ détente NOT active (ceasefire-aware).
    HUMANITARIAN: REAL — fires if civilian pressure L5 OR migration out L5.
    ECONOMIC: REAL — fires if oil_extraction L5.
    DIPLOMATIC: SCAFFOLD — weekend audit.

    Returns dict with axis flags + reasons + transparency.
    """
    gate = {
        'kinetic':                         False,
        'humanitarian':                    False,
        'economic':                        False,
        'diplomatic':                      False,
        'any':                             False,
        'reason':                          '',
        'l5_ceasefire_suppressed_sources': [],
    }
    reasons = []

    # ── KINETIC L5 (REAL, ceasefire-aware via US-VZ détente) ──
    us_mil = actor_results.get('us_military_posture', {}).get('actor_score', 0)
    essequibo_kinetic = essequibo_lvl >= 4

    if us_mil >= 4 or essequibo_kinetic:
        # Check for active US-VZ détente (ceasefire-analog)
        us_fp = cross_theater_fps.get('us', {}) if isinstance(cross_theater_fps, dict) else {}
        # Also check VZ's own diplomatic level
        vz_detente_active = diplomatic_lvl >= CEASEFIRE_THRESHOLD
        # AND the US side must reciprocate via lifted sanctions / embassy etc.
        us_partner_detente = (us_fp.get('diplomatic_active') and
                              us_fp.get('ceasefire_level', 0) >= CEASEFIRE_THRESHOLD)

        if vz_detente_active and us_partner_detente:
            # Kinetic L5 suppressed by US-VZ détente
            gate['l5_ceasefire_suppressed_sources'].append({
                'source':           'us',
                'reason':           f'us_military_posture L{us_mil} + essequibo L{essequibo_lvl}',
                'ceasefire_level':  diplomatic_lvl,
                'note':             f'Kinetic L5 conditions present but suppressed by active US-VZ détente (level {diplomatic_lvl})',
            })
        else:
            gate['kinetic'] = True
            sources = []
            if us_mil >= 4:
                sources.append(f'us_military L{us_mil}')
            if essequibo_kinetic:
                sources.append(f'essequibo L{essequibo_lvl}')
            reasons.append(f'Kinetic: {", ".join(sources)} without active détente')

    # ── HUMANITARIAN L5 (REAL) ──
    if civ_press_lvl >= 5:
        gate['humanitarian'] = True
        reasons.append(f'Humanitarian: civilian pressure L5 (famine/grid collapse/currency total collapse)')
    elif migration_out_max >= 5:
        gate['humanitarian'] = True
        reasons.append(f'Humanitarian: migration outflow L5 (mass exodus crisis)')
    elif (isinstance(disaster_state, dict)
          and disaster_state.get('severity_band') == 'catastrophic'
          and float(disaster_state.get('recency_weight', 0) or 0) > 0
          and (disaster_state.get('days_since_peak_event') or 999) <= 14):
        # Sensor-armed: a catastrophic natural disaster within 14 days IS a
        # humanitarian crisis regardless of rhetoric vocabulary (Jul 2026).
        gate['humanitarian'] = True
        reasons.append(
            f"Humanitarian: catastrophic natural disaster "
            f"(M{disaster_state.get('peak_magnitude_30d')}, "
            f"{disaster_state.get('days_since_peak_event')}d ago) -- "
            f"state-capacity strain (sensor: venezuela_humanitarian)")

    # ── ECONOMIC L5 (REAL) ──
    if oil_lvl >= 5:
        gate['economic'] = True
        reasons.append(f'Economic: PDVSA/oil sector collapse L5 (total halt or sovereign default)')

    # ── DIPLOMATIC L5 (SCAFFOLD — weekend audit) ──
    # Would fire on: full normalization OR full rupture. Not yet detected.

    gate['any'] = any(gate[k] for k in ('kinetic', 'humanitarian', 'economic', 'diplomatic'))
    if reasons:
        gate['reason'] = '; '.join(reasons)
    elif gate['l5_ceasefire_suppressed_sources']:
        gate['reason'] = f"L5 conditions suppressed by active US-VZ détente"
    else:
        gate['reason'] = 'No L5 axis trigger fired'

    return gate


# ════════════════════════════════════════════════════════════════════
# SIGNAL TEXT BUILDER (theatre_high for WHA BLUF)
# ════════════════════════════════════════════════════════════════════

VECTOR_PLAIN = {
    'us_pressure':       'US pressure',
    'regime_legitimacy': 'pressure on the interim government',
    'adversary_access':  'Russia / China / Iran activity',
    'oil_extraction':    'oil-sector stress',
    'migration_outflow': 'migration outflow',
    'essequibo_dispute': 'the Essequibo dispute with Guyana',
}
LEVEL_WORDS = {0: 'quiet', 1: 'low', 2: 'elevated', 3: 'high', 4: 'very high', 5: 'at crisis level'}


def _plain_vectors(vectors, min_level=2, n=3):
    top = sorted(((k, v) for k, v in (vectors or {}).items() if v >= min_level),
                 key=lambda kv: -kv[1])[:n]
    return [f'{VECTOR_PLAIN.get(k, k.replace("_", " "))} is {LEVEL_WORDS.get(v, "elevated")}'
            for k, v in top]


def _build_vz_signal_text(theatre_level, theatre_score, vectors, civ_press_lvl,
                          oil_lvl, migration_net_mod, diplomatic_lvl,
                          essequibo_lvl, l5_gate, l5_capped=False):
    """Plain-language short_text + long_text for VZ's theatre signal (v1.1.0).

    Written for a reader who has never seen the level scale: what is
    happening, how strong it is, and what is NOT happening.
    """
    label = THEATRE_LABELS.get(theatre_level, 'Stable')
    suppressed = l5_gate.get('l5_ceasefire_suppressed_sources', []) if isinstance(l5_gate, dict) else []
    drivers = _plain_vectors(vectors)

    if l5_gate.get('any'):
        short = 'Venezuela: crisis conditions -- ' + _plain_l5_reason(l5_gate)
    elif suppressed:
        short = ('Venezuela: serious military or border pressure is being reported, but the '
                 'US-Venezuela cooperation track is holding it back')
    elif drivers:
        short = 'Venezuela: ' + '; '.join(drivers[:2])
    else:
        short = 'Venezuela: no strong pressure signal this cycle'
    if len(short) > 230:
        short = short[:227] + '...'

    long_parts = [f'Venezuela reads "{label}" (L{theatre_level}) this cycle.']
    if drivers:
        long_parts.append('What is driving it: ' + '; '.join(drivers) + '.')
    if diplomatic_lvl >= 2:
        long_parts.append('The US-Venezuela cooperation track is active, which pulls the reading down.')
    if civ_press_lvl >= 3:
        long_parts.append('Everyday hardship (power cuts, shortages, prices) is being widely reported.')
    if oil_lvl >= 3:
        long_parts.append('The oil sector, which funds the state, is under strain.')
    if essequibo_lvl >= 2:
        long_parts.append('The Essequibo dispute with Guyana is active, with an ICJ ruling expected.')
    if migration_net_mod >= 5:
        long_parts.append('More reporting of people leaving than returning.')
    elif migration_net_mod <= -3:
        long_parts.append('More reporting of people returning than leaving.')
    for s_ in suppressed:
        long_parts.append('Serious military or border pressure is in the reporting, but the cooperation '
                          'track is holding it back -- if that track breaks, this reading jumps.')
        break
    if l5_capped:
        long_parts.append('The raw score reached crisis range, but no crisis condition is confirmed, '
                          'so the reading is held one step below crisis.')
    return {'short': short, 'long': ' '.join(long_parts)}


def _plain_l5_reason(l5_gate):
    bits = []
    if l5_gate.get('kinetic'):
        bits.append('military or border conflict without a working cooperation track')
    if l5_gate.get('humanitarian'):
        bits.append('a humanitarian emergency')
    if l5_gate.get('economic'):
        bits.append('collapse of the oil economy')
    if l5_gate.get('diplomatic'):
        bits.append('a diplomatic rupture')
    return ', '.join(bits) or 'confirmed by more than one outlet'


def _build_top_indicator(theatre_level, vectors, l5_gate, red_lines, transition,
                         essequibo_lvl, disaster_state, articles_scanned,
                         hizballah_node=None, hub_presence=None):
    """The one plain sentence a reader should leave with (v1.1.0).

    Ordered by what changes the picture most. Always answers 'so what', and
    says what is NOT happening where that matters.
    """
    breached = [r for r in (red_lines or []) if r.get('status') == 'breached']
    approaching = [r for r in (red_lines or []) if r.get('status') == 'approaching']
    tr = transition or {}
    stage = tr.get('stage', 0)
    thin = (articles_scanned or 0) < 25
    tail = (' Coverage is thin this cycle, so quiet here may be unread rather than calm.'
            if thin else '')

    if l5_gate.get('any'):
        main = ('Venezuela is in crisis conditions: ' + _plain_l5_reason(l5_gate) + '.')
    elif breached:
        main = (f'A red line is confirmed by more than one outlet: {breached[0].get("name")}. '
                f'{breached[0].get("plain", "")}').strip()
    elif tr.get('spoiler_grade') == 'corroborated':
        main = ('The transition is under strain: more than one outlet reports a move against '
                'the election process. That is the signal to watch, not the daily headlines.')
    elif essequibo_lvl >= 3:
        main = ('The Essequibo dispute with Guyana is escalating beyond the courtroom, '
                'confirmed by more than one outlet.')
    elif stage >= 2:
        main = ('The main story is the US-backed transition toward elections: '
                + tr.get('stage_text', '') + '.')
        if tr.get('spoiler_grade') == 'single_source':
            main += ' One outlet reports a move against the process -- not yet corroborated.'
        else:
            main += ' No move to derail it is corroborated.'
    elif disaster_state and (disaster_state.get('severity_band') in ('catastrophic', 'major'))             and float(disaster_state.get('recency_weight', 0) or 0) > 0:
        main = ('The earthquake aftermath is the main pressure: a disaster of this size '
                'strains a new government\'s capacity to deliver.')
    else:
        drivers = _plain_vectors(vectors)
        if drivers:
            main = ('No single development dominates this cycle; '
                    + '; '.join(drivers[:2]) + '.')
        else:
            main = 'Nothing is pushing Venezuela hard this cycle.'
    if approaching and not breached:
        main += (f' Watching: {approaching[0].get("name")}, so far reported by one outlet only.')
    return main + tail
# ════════════════════════════════════════════════════════════════════
# COMPOSITE SCORE
# ════════════════════════════════════════════════════════════════════

def _compute_composite_score(actor_results, vectors, civ_press_lvl,
                             oil_lvl, essequibo_lvl, diplomatic_mod,
                             migration_net_mod, commodity_pressure=None,
                             disaster_state=None):
    """
    Weighted composite for theatre_score (0-100).
    Includes diplomatic_mod as DOWNWARD pressure (canonical pattern).

    May 22 2026: now also reads commodity_pressure (commodity tracker SURGE/elevated)
    so that external commodity dynamics (oil-recovery, food shortages, gold sanctions
    flows) feed into the composite. This catches scenarios where Venezuela's commodity
    posture is reshaping rapidly even when domestic rhetoric volume stays low.
    """
    # Actor-driven baseline
    actor_avg = sum(v.get('actor_score', 0) for v in actor_results.values()) / max(1, len(actor_results))
    actor_component = actor_avg * 10  # 0-50

    # Vector-driven
    vector_max = max(vectors.values()) if vectors else 0
    vector_component = vector_max * 8  # 0-40

    # Signal-level adjusters
    civ_component = civ_press_lvl * 3   # 0-15
    oil_component = oil_lvl * 2          # 0-10
    essequibo_component = essequibo_lvl * 2  # 0-10

    # ── Commodity pressure component (May 22 2026 — VZ baseline calibration) ──
    # commodity_pressure dict has 'alert_level': 'normal'|'low'|'elevated'|'high'|'surge'
    # Translates external commodity reality (oil-major activity, food prices, gold flows)
    # into VZ composite. Conservative weighting: SURGE = +8, elevated = +4, else 0.
    commodity_component = 0
    if commodity_pressure and isinstance(commodity_pressure, dict):
        alert = (commodity_pressure.get('alert_level') or '').lower()
        if alert == 'surge':
            commodity_component = 8
        elif alert == 'high':
            commodity_component = 6
        elif alert == 'elevated':
            commodity_component = 4
        # 'normal' and 'low' contribute 0

    # ── Disaster strain component (Jul 2026 -- sensor cross-read) ──
    # Mirrors the commodity precedent: capped, recency-decayed, sensor-fed.
    # A catastrophic disaster degrades state capacity in a state already under
    # pressure. catastrophic caps at +12; major at +6; decays to 0 over 30 days.
    disaster_component = 0
    if disaster_state and isinstance(disaster_state, dict):
        _band = (disaster_state.get('severity_band') or 'none').lower()
        _rw   = float(disaster_state.get('recency_weight', 0) or 0)
        _cap  = 12 if _band == 'catastrophic' else (6 if _band == 'major' else 0)
        disaster_component = int(round(_cap * _rw))

    raw = (actor_component + vector_component + civ_component +
           oil_component + essequibo_component + commodity_component +
           disaster_component)
    raw += migration_net_mod  # +8 to -8 range
    raw += diplomatic_mod      # 0 to -15 (de-escalator)

    return max(0, min(100, int(raw)))


def _composite_to_theatre_level(composite):
    """Map 0-100 composite to L0-L5 theatre_level."""
    if composite >= 80: return 5
    if composite >= 65: return 4
    if composite >= 50: return 3
    if composite >= 35: return 2
    if composite >= 20: return 1
    return 0


# ════════════════════════════════════════════════════════════════════
# TOP SIGNALS BUILDER
# Emits theatre_high signal for WHA BLUF consumption.
# ════════════════════════════════════════════════════════════════════

def _build_top_signals(theatre_level, theatre_score, signal_text, vectors,
                       civ_press_lvl, oil_lvl, essequibo_lvl, l5_gate,
                       eq_political_lvl=0, disaster_state=None, transition=None,
                       hizballah_node=None):
    """Build top_signals[] for BLUF consumption (v1.1.0 plain language).

    Every signal carries level / priority / theatre / pressure_type (the
    canonical shape). short_text reads as a sentence, never as a code.
    """
    signals = []

    # ── Natural-disaster strain (sensor cross-read -- Jul 2026) ──
    if disaster_state and isinstance(disaster_state, dict):
        _band = (disaster_state.get('severity_band') or 'none').lower()
        _rw   = float(disaster_state.get('recency_weight', 0) or 0)
        if _band in ('catastrophic', 'major') and _rw > 0:
            _peak = disaster_state.get('peak_magnitude_30d')
            _n    = disaster_state.get('event_count_30d', 0)
            _days = disaster_state.get('days_since_peak_event')
            _cat  = (_band == 'catastrophic')
            signals.append({
                'priority':      11 if _cat else 8,
                'category':      'natural_disaster_strain',
                'theatre':       'venezuela',
                'level':         5 if (_cat and l5_gate.get('humanitarian')) else (4 if _cat else 3),
                'icon':          '\U0001f30b',
                'color':         '#dc2626' if _cat else '#f97316',
                'pressure_type': 'humanitarian',
                'short_text':    (f'Venezuela: a magnitude {_peak} earthquake {_days} day(s) ago is '
                                  f'straining the government\'s capacity to respond'),
                'long_text':     (f'Venezuela natural-disaster strain: peak magnitude {_peak}, {_days} day(s) ago '
                                  f'({_n} qualifying quakes in 30 days; source: USGS via the humanitarian sensor). '
                                  f'A disaster this size strains a new government\'s ability to deliver, and '
                                  f'relief politics -- who helps, who gets credit -- becomes part of the '
                                  f'transition. Convergence read, not a prediction of outcome.'),
            })

    # ── Theatre read -- always emitted (v1.1.0): a quiet Venezuela is a finding too ──
    signals.append({
        'category':      'theatre_high' if theatre_level >= 2 else 'theatre_read',
        'theatre':       'venezuela',
        'level':         theatre_level,
        'score':         theatre_score,
        'short_text':    signal_text['short'],
        'long_text':     signal_text['long'],
        'icon':          ESCALATION_LEVELS.get(theatre_level, ESCALATION_LEVELS[0])['icon'],
        'color':         ESCALATION_LEVELS.get(theatre_level, ESCALATION_LEVELS[0])['color'],
        'priority':      11 if theatre_level >= 2 else 4,
        'pressure_type': 'composite',
        'l5_gate':       l5_gate,
    })

    # ── Transition track (v1.1.0) -- the governance story ──
    tr = transition or {}
    if tr.get('stage', 0) >= 2 or tr.get('spoiler_level', 0) >= 2:
        spoil = tr.get('spoiler_grade')
        lvl = 3 if spoil == 'corroborated' else (2 if spoil == 'single_source' else 1)
        if spoil == 'corroborated':
            short = 'Venezuela: more than one outlet reports a move against the election process'
        elif spoil == 'single_source':
            short = ('Venezuela: transition under way (' + tr.get('stage_text', '') +
                     '); one outlet reports a move against it, not yet corroborated')
        else:
            short = ('Venezuela: the transition toward elections is moving -- ' +
                     tr.get('stage_text', '') + '; no move to derail it is corroborated')
        signals.append({
            'category':      'transition_track',
            'theatre':       'venezuela',
            'level':         lvl,
            'short_text':    short[:230],
            'long_text':     ('Transition stage: ' + tr.get('stage_text', '') + '. The reading measures how '
                              'far the process has got (commitments, then binding steps such as a vacancy '
                              'declaration, a new electoral council and a calendar, then the campaign). '
                              'Pressure comes from spoilers: a postponement, a court blocking the vote, or an '
                              'attack on a candidate. Binding steps count only when two outlets report them.'),
            'icon':          '🗳️',
            'color':         '#f97316' if lvl >= 3 else '#38bdf8',
            'priority':      9 if lvl >= 2 else 6,
            'pressure_type': 'governance',
        })

    if essequibo_lvl >= 3:
        signals.append({
            'category':      'essequibo_dispute',
            'theatre':       'venezuela',
            'level':         essequibo_lvl,
            'short_text':    'Venezuela: the Essequibo dispute with Guyana is escalating, confirmed by 2+ outlets',
            'long_text':     ('The Venezuela-Guyana dispute over Essequibo (two-thirds of Guyana, and the '
                              'ExxonMobil Stabroek oil blocks) is escalating beyond the ICJ case. A ruling is '
                              'expected soon; the key test is whether Caracas says it will respect it.'),
            'icon':          '🗺️',
            'color':         '#16a34a',
            'priority':      9,
            'pressure_type': 'kinetic',
        })

    if civ_press_lvl >= 3:
        signals.append({
            'category':      'civilian_pressure',
            'theatre':       'venezuela',
            'level':         civ_press_lvl,
            'short_text':    'Venezuela: power cuts, shortages or price spikes are widely reported',
            'long_text':     ('Everyday hardship is reported by more than one outlet. In Venezuela this is '
                              'the classic protest trigger, and it lands on an interim government asking '
                              'people to trust a transition.'),
            'icon':          '⚡',
            'color':         '#f97316',
            'priority':      8,
            'pressure_type': 'humanitarian',
        })

    if oil_lvl >= 3:
        signals.append({
            'category':      'oil_extraction',
            'theatre':       'venezuela',
            'level':         oil_lvl,
            'short_text':    'Venezuela: the oil sector, which funds the state, is under strain',
            'long_text':     ('Oil-sector stress is reported by more than one outlet. Oil pays for the '
                              'Venezuelan state and is the core of the US arrangement, so stress here '
                              'is both an economic and a political signal.'),
            'icon':          '🛢️',
            'color':         '#71717a',
            'priority':      7,
            'pressure_type': 'economic',
        })

    if eq_political_lvl >= 2:
        signals.append({
            'category':      'earthquake_legitimacy_strain',
            'theatre':       'venezuela',
            'level':         eq_political_lvl,
            'short_text':    'Venezuela: anger or delays over earthquake relief are being reported',
            'long_text':     ('Political strain from the earthquake response: aid bottlenecks or relief '
                              'complaints. A badly handled disaster can drain a new government\'s '
                              'legitimacy. Casualty and damage counts are on the stability page.'),
            'icon':          '🏚️',
            'color':         '#dc2626',
            'priority':      8,
            'pressure_type': 'governance',
        })

    hz = hizballah_node or {}
    if hz.get('lane') in ('corroborated', 'single_source'):
        signals.append({
            'category':      'hizballah_node',
            'theatre':       'venezuela',
            'level':         hz.get('level', 0),
            'short_text':    'Venezuela: ' + hz.get('sentence', '')[:200],
            'long_text':     hz.get('sentence', '') + ' ' + hz.get('local_read', '') + ' ' + hz.get('regional_read', ''),
            'icon':          '🕵️',
            'color':         '#facc15',
            'priority':      8 if hz.get('lane') == 'corroborated' else 5,
            'pressure_type': 'kinetic',
        })

    return signals


# ════════════════════════════════════════════════════════════════════
# SOURCE COUNTS HELPER
# ════════════════════════════════════════════════════════════════════

def _compute_source_counts(articles):
    """Tally articles per source type."""
    counts = {'rss': 0, 'gdelt': 0, 'newsapi': 0, 'brave': 0,
              'telegram': 0, 'reddit': 0, 'bluesky': 0}
    for art in articles:
        ft = art.get('feed_type', 'rss')
        if ft in counts:
            counts[ft] += 1
    return counts


# ════════════════════════════════════════════════════════════════════
# MAIN SCAN ORCHESTRATOR
# ════════════════════════════════════════════════════════════════════

_scan_lock = threading.Lock()
_scan_running = False


def run_venezuela_rhetoric_scan(force=False):
    """Run a full Venezuela rhetoric scan. Returns the result dict."""
    global _scan_running
    with _scan_lock:
        if _scan_running and not force:
            print('[VZ Rhetoric] Scan already running, skipping')
            return None
        _scan_running = True

    start_time = time.time()
    print(f'[VZ Rhetoric] === Starting scan at {datetime.now(timezone.utc).isoformat()} ===')

    try:
        # Phase 1: fetch articles
        print('[VZ Rhetoric] Phase 1: fetching articles...')
        articles, source_counts = _fetch_all_articles()
        feed_counts = source_counts.get('feeds', {}) if isinstance(source_counts, dict) else {}
        # v1.1.0: stale evidence out before anything is scored
        articles, stale_dropped = _drop_stale(articles)
        articles, _voice_items = split_voice(articles)      # v1.2.0
        if stale_dropped:
            print(f'[VZ Rhetoric] Dropped {stale_dropped} items older than {MAX_ARTICLE_AGE_DAYS} days')

        # Phase 2: classify by actor
        print('[VZ Rhetoric] Phase 2: classifying by actor...')
        actor_results = _classify_articles(articles)

        # Phase 3: detect signals
        print('[VZ Rhetoric] Phase 3: detecting signals...')
        civ_press_lvl, civ_signals = _detect_civilian_pressure(articles)
        mig_out_max, mig_out_signals, mig_ret_max, mig_ret_signals, mig_net_mod = _detect_migration(articles)
        oil_lvl, oil_signals = _detect_oil_extraction(articles)
        essequibo_lvl, essequibo_signals = _detect_essequibo(articles)
        diplomatic_lvl, diplomatic_signals, diplomatic_mod = _detect_diplomatic_track(articles)
        eq_political_lvl, eq_political_signals = _detect_earthquake_political(articles)
        relief_foothold = _detect_relief_foothold(articles)
        transition = _detect_transition_track(articles)
        hizballah_node = _build_hizballah_node(articles)

        # Phase 4: cross-theater reads
        print('[VZ Rhetoric] Phase 4: reading cross-theater fingerprints...')
        cross_theater_fps = _read_crosstheater_fingerprints()
        print(f'[VZ Rhetoric] Read fingerprints from {len(cross_theater_fps)} theaters: {list(cross_theater_fps.keys())}')

        # Phase 4.5: commodity pull (VZ-specific: oil + gold + wheat pressure from ME backend)
        commodity_pressure = {}
        commodity_fingerprints = {}
        if COMMODITY_PROXY_AVAILABLE:
            try:
                print('[VZ Rhetoric] Phase 4.5: pulling commodity pressure...')
                commodity_pressure = get_commodity_pressure('venezuela') or {}
                commodity_fingerprints = get_commodity_fingerprints_for_country('venezuela') or {}
                print(f"[VZ Rhetoric] Commodity pressure: {commodity_pressure.get('commodity_pressure', 0)}, "
                      f"alert: {commodity_pressure.get('alert_level', 'unknown')}, "
                      f"fingerprints: {list(commodity_fingerprints.get('fingerprints', {}).keys())}")
            except Exception as e:
                print(f'[VZ Rhetoric] Commodity pull failed: {type(e).__name__}: {e}')
                commodity_pressure = {}
                commodity_fingerprints = {}
        else:
            print('[VZ Rhetoric] Phase 4.5: commodity proxy unavailable, skipping')

        # Phase 5: vectors
        vectors = _compute_vectors(actor_results, civ_press_lvl, oil_lvl,
                                   essequibo_lvl, mig_net_mod)

        # Phase 6: composite + theatre_level
        # (May 22 2026: commodity_pressure now feeds composite for VZ baseline calibration)
        # Phase 6.9: disaster sensor cross-read (venezuela_humanitarian.py)
        disaster_state = _read_disaster_sensor()
        if disaster_state.get('active_disaster'):
            print(f"[VZ Rhetoric] Disaster sensor: band={disaster_state.get('severity_band')}, "
                  f"peak=M{disaster_state.get('peak_magnitude_30d')}, "
                  f"recency={disaster_state.get('recency_weight')}")

        composite = _compute_composite_score(actor_results, vectors, civ_press_lvl,
                                             oil_lvl, essequibo_lvl, diplomatic_mod,
                                             mig_net_mod, commodity_pressure=commodity_pressure,
                                             disaster_state=disaster_state)
        raw_theatre_level = _composite_to_theatre_level(composite)
        # Dec 24 2026: prices and an old disaster are background. They can bring the level
        # to L2, never higher; a threat or an act has to do the rest.
        _own = _composite_to_theatre_level(_compute_composite_score(
            actor_results, vectors, civ_press_lvl, oil_lvl, essequibo_lvl, diplomatic_mod, mig_net_mod))
        raw_theatre_level = min(raw_theatre_level, max(2, _own))
        print(f'[VZ Rhetoric] Composite: {composite}, raw_theatre_level: L{raw_theatre_level}')

        # Phase 7: L5 Reservation Contract gate
        l5_gate = _compute_vz_l5_gate(actor_results, vectors, civ_press_lvl, oil_lvl,
                                      mig_out_max, diplomatic_lvl, essequibo_lvl,
                                      cross_theater_fps, disaster_state=disaster_state)
        if raw_theatre_level >= 5 and not l5_gate['any']:
            theatre_level = 4
            l5_capped = True
            print(f"[VZ Rhetoric] L5 gate enforced: raw=L5 capped at L4 (reason: {l5_gate['reason']})")
        else:
            theatre_level = raw_theatre_level
            l5_capped = False

        theatre_label = THEATRE_LABELS.get(theatre_level, 'Stable')

        # Phase 8: signal text
        signal_text = _build_vz_signal_text(theatre_level, composite, vectors,
                                            civ_press_lvl, oil_lvl, mig_net_mod,
                                            diplomatic_lvl, essequibo_lvl,
                                            l5_gate, l5_capped)

        # Phase 9: top_signals
        top_signals = _build_top_signals(theatre_level, composite, signal_text,
                                         vectors, civ_press_lvl, oil_lvl,
                                         essequibo_lvl, l5_gate, eq_political_lvl,
                                         disaster_state=disaster_state,
                                         transition=transition,
                                         hizballah_node=hizballah_node)

        # Phase 9.4: multi-hub compute (ONCE) -- single source of truth feeding
        # BOTH the interpreter (local coalition surfacing) and the crosstheater
        # emit below. Computed here so it's always defined even if the
        # interpreter is unavailable.
        _ct_prior = _redis_get(CROSSTHEATER_KEY) or {}
        _vz_prior = _ct_prior.get('venezuela') if isinstance(_ct_prior.get('venezuela'), dict) else {}
        hub_presence = _build_hub_presence(actor_results, (_vz_prior or {}).get('hub_presence', {}),
                                           relief_foothold=relief_foothold,
                                           feed_counts=feed_counts)
        coalition    = _compute_coalition(hub_presence)

        # Phase 9.5: signal interpreter (red lines + executive summary + so-what)
        # Mid-scan call so we can include outputs in the result dict.
        # We pass a PRELIM scan_data snapshot containing what's been computed.
        interpreter_output = {}
        if INTERPRETER_AVAILABLE:
            try:
                prelim_scan_data = {
                    'theatre_level':            theatre_level,
                    'theatre_label':            theatre_label,
                    'theatre_score':            composite,
                    'vectors':                  vectors,
                    'civilian_pressure_level':  civ_press_lvl,
                    'civilian_pressure_signals': civ_signals,
                    'oil_extraction_level':     oil_lvl,
                    'oil_extraction_signals':   oil_signals,
                    'essequibo_level':          essequibo_lvl,
                    'essequibo_signals':        essequibo_signals,
                    'migration_out_signals':    mig_out_signals,
                    'migration_net_modifier':   mig_net_mod,
                    'diplomatic_level':         diplomatic_lvl,
                    'l5_gate':                  l5_gate,
                    'actors':                   {k: {kk: v[kk] for kk in v if kk != 'articles'}
                                                 for k, v in actor_results.items()},
                    'commodity_pressure':       commodity_pressure,
                    'commodity_fingerprints':   commodity_fingerprints,
                    'hub_presence':             hub_presence,
                    'coalition':                coalition,
                    'earthquake_political_level':   eq_political_lvl,
                    'earthquake_political_signals': eq_political_signals,
                    # v1.1.0: red lines need every item (with its outlet) to grade evidence
                    'articles':                 [{'title': a.get('title', ''),
                                                  'description': a.get('description', ''),
                                                  'url': a.get('url', ''),
                                                  'outlet': _outlet_of(a),
                                                  'feed_type': a.get('feed_type', ''),
                                                  'publishedAt': a.get('publishedAt', '')}
                                                 for a in articles],
                    'transition':               transition,
                    'hizballah_node':           hizballah_node,
                    'articles_scanned':         len(articles),
                }
                interpreter_output = interpret_venezuela_signals(prelim_scan_data)
                print(f"[VZ Rhetoric] Interpreter: {interpreter_output.get('red_lines_count', 0)} red lines, "
                      f"scenario: {interpreter_output.get('so_what', {}).get('scenario', 'unknown')}")

                # Merge commodity-driven top_signals from interpreter into our top_signals
                commodity_top_signals = interpreter_output.get('commodity_top_signals', [])
                if commodity_top_signals:
                    top_signals.extend(commodity_top_signals)
                    # Resort by priority
                    top_signals.sort(key=lambda s: -s.get('priority', 0))

                # Merge coalition top_signals from interpreter (fires only at >=2 sponsor hubs)
                coalition_top_signals = interpreter_output.get('coalition_top_signals', [])
                if coalition_top_signals:
                    top_signals.extend(coalition_top_signals)
                    top_signals.sort(key=lambda s: -s.get('priority', 0))
            except Exception as e:
                print(f'[VZ Rhetoric] Interpreter failed: {type(e).__name__}: {e}')
                interpreter_output = {}

        # Strongest signal first, always (the pages show the first one or two).
        top_signals.sort(key=lambda s_: -s_.get('priority', 0))

        # Phase 9.6 (v1.1.0): the one plain sentence
        red_lines_all = interpreter_output.get('red_lines_all', []) if interpreter_output else []
        top_indicator = _build_top_indicator(theatre_level, vectors, l5_gate, red_lines_all,
                                             transition, essequibo_lvl, disaster_state,
                                             len(articles), hizballah_node, hub_presence)

        # Phase 10: fingerprint write
        fingerprint = _write_vz_fingerprint(actor_results, vectors, civ_press_lvl,
                                            mig_net_mod, diplomatic_lvl,
                                            diplomatic_mod, essequibo_lvl)

        # Phase 10b: multi-hub emit -- VZ writes its slice into the SHARED
        # cross-theater dict so the Iran / Russia / China wheels (and the GPI)
        # can read hub_presence. Expeditionary node, not a regional proxy.
        vz_multihub_slice = _emit_vz_multihub(actor_results, vectors, theatre_level,
                                              hub_presence=hub_presence, coalition=coalition)

        # Phase 10c (v1.1.0): explicit spoke keys for every wheel that reads Venezuela
        _us_lvl = vectors.get('us_pressure', 0)
        _us_sentence = ('US: ' + ('the transition plan is the frame -- '
                                  if transition.get('stage', 0) >= 2 else '')
                        + f'US pressure on Venezuela is {LEVEL_WORDS.get(_us_lvl, "quiet")} this cycle.')
        spokes_written = _write_hub_spokes(hub_presence, _us_lvl, _us_sentence, articles)

        # Phase 11: build full result
        elapsed = round(time.time() - start_time, 1)
        result = {
            # ── L5 Reservation Contract fields (v1.0.0 May 21 2026, contract-native) ──
            'theatre':                  'venezuela',
            'theatre_level':            theatre_level,
            'theatre_score':            composite,
            'theatre_label':            theatre_label,
            'theatre_band':             THEATRE_BANDS.get(theatre_level, 'STABLE'),
            'theatre_color':            ESCALATION_LEVELS.get(theatre_level, ESCALATION_LEVELS[0])['color'],
            'theatre_escalation_label': theatre_label,
            # ── v1.1.0 plain-language layer ──
            'top_indicator':            top_indicator,
            'bluf':                     top_indicator,
            'transition':               transition,
            'hizballah_node':           hizballah_node,
            'spokes_written':           spokes_written,
            'evidence_rules':           {
                'max_article_age_days':   MAX_ARTICLE_AGE_DAYS,
                'tripwire_outlets_needed': TRIPWIRE_CORROBORATION,
                'stale_dropped':          stale_dropped,
                'note': ('A high-impact phrase needs two separate outlets to count in full; one '
                         'outlet reads as "approaching"; social-only or hedged wording is the '
                         'rumour lane.'),
            },
            'feed_counts':              feed_counts,
            'signal_text_short':        signal_text['short'],
            'signal_text_long':         signal_text['long'],
            'l5_gate':                  l5_gate,
            'raw_theatre_level':        raw_theatre_level,
            'l5_capped':                l5_capped,
            'source_class':             SOURCE_CLASS,

            # ── Actor results ──
            'actors':                   {k: {kk: v[kk] for kk in v if kk != 'articles'}
                                         for k, v in actor_results.items()},
            'actor_display_order':      ACTOR_DISPLAY_ORDER,

            # ── Composite vectors ──
            'vectors':                  vectors,
            'vector_descriptions':      VECTOR_DESCRIPTIONS,

            # ── Civilian pressure ──
            'civilian_pressure_level':  civ_press_lvl,
            'civilian_pressure_label':  ESCALATION_LEVELS.get(civ_press_lvl, ESCALATION_LEVELS[0])['label'],
            'civilian_pressure_signals': civ_signals[:10],

            # ── Migration ──
            'migration_out_level':      mig_out_max,
            'migration_out_label':      ESCALATION_LEVELS.get(mig_out_max, ESCALATION_LEVELS[0])['label'],
            'migration_out_signals':    mig_out_signals[:5],
            'migration_return_level':   mig_ret_max,
            'migration_return_label':   ESCALATION_LEVELS.get(mig_ret_max, ESCALATION_LEVELS[0])['label'],
            'migration_return_signals': mig_ret_signals[:5],
            'migration_net_modifier':   mig_net_mod,
            'migration_net_label':      'Surge' if mig_net_mod >= 5 else 'Quiet' if abs(mig_net_mod) < 3 else 'Mixed' if mig_net_mod > 0 else 'Return',

            # ── Oil ──
            'oil_extraction_level':     oil_lvl,
            'oil_extraction_label':     ESCALATION_LEVELS.get(oil_lvl, ESCALATION_LEVELS[0])['label'],
            'oil_extraction_signals':   oil_signals[:6],

            # ── Essequibo ──
            'essequibo_level':          essequibo_lvl,
            'essequibo_label':          ESCALATION_LEVELS.get(essequibo_lvl, ESCALATION_LEVELS[0])['label'],
            'essequibo_signals':        essequibo_signals[:6],

            # ── Diplomatic (US-VZ détente) ──
            'diplomatic_level':         diplomatic_lvl,
            'diplomatic_label':         ESCALATION_LEVELS.get(diplomatic_lvl, ESCALATION_LEVELS[0])['label'],
            'diplomatic_signals':       diplomatic_signals[:6],
            'diplomatic_modifier':      diplomatic_mod,
            'diplomatic_track_active':  diplomatic_lvl >= 2,

            # ── Top signals ──
            'top_signals':              top_signals,

            # ── Cross-theater ──
            'cross_theater_fps_keys':   list(cross_theater_fps.keys()),

            # ── Commodity pressure (from commodity_proxy_wha) ──
            'commodity_pressure':       commodity_pressure,
            'commodity_fingerprints':   commodity_fingerprints,

            # ── Signal interpreter output ──
            'red_lines':                interpreter_output.get('red_lines', []) if interpreter_output else [],
            'red_lines_watch':          interpreter_output.get('red_lines_watch', []) if interpreter_output else [],
            'milestones':               interpreter_output.get('milestones', []) if interpreter_output else [],
            'red_lines_count':          interpreter_output.get('red_lines_count', 0) if interpreter_output else 0,
            'executive_summary':        interpreter_output.get('executive_summary', {}) if interpreter_output else {},
            'so_what':                  interpreter_output.get('so_what', {}) if interpreter_output else {},

            # ── Coalition Threat Framework (multi-hub node) ──
            'hub_presence':             hub_presence,
            'coalition':                coalition,
            'disaster_state':           disaster_state,
            'earthquake_political_level':   eq_political_lvl,
            'earthquake_political_signals': eq_political_signals[:6],

            # ── Fingerprint ──
            'fingerprint':              fingerprint,

            # ── Meta ──
            'success':                  True,
            'articles_scanned':         len(articles),
            'articles_classified':      sum(v.get('statement_count', 0) for v in actor_results.values()),
            'scan_time_seconds':        elapsed,
            'source_counts':            _compute_source_counts(articles),
            'scanned_at':               datetime.now(timezone.utc).isoformat(),
            'timestamp':                datetime.now(timezone.utc).isoformat(),
            'version':                  '1.2.0 - Dec 6 2026 (voice-of lane, ripple chains, unasked question)',
        }
        _attach_discipline(result, ripples=_RIPPLES.get('venezuela'), actors=actor_results,
                           unasked_question=_UNASKED.get('venezuela'), voice_items=_voice_items,
                           ripples_as_of=_RIPPLES_AS_OF)

        # Dec 23 2026: the shared level rule (level_gate.py) has the last word on
        # the theatre level, before anything is cached: volume reaches L2; L3
        # needs changing rhetoric or converging threads; L4+ needs two kinds of
        # support. The raw level stays in result['level_gate'].
        try:
            import level_gate
            result = level_gate.apply(result, 'venezuela', ladder=ESCALATION_LEVELS, articles=articles)
            # Threats aimed at the country (SCORING_NOTES.md): a flag first, and L3 at most from a pattern.
            import threat_pairs
            result = threat_pairs.apply(result, 'venezuela', articles, ladder=ESCALATION_LEVELS)
            theatre_level = result.get('theatre_level', theatre_level)
            theatre_label = result.get('theatre_label', theatre_label)
            result['theatre_band'] = THEATRE_BANDS.get(theatre_level, result.get('theatre_band', 'STABLE'))
        except Exception as _lg_err:
            print(f"[VZ Rhetoric] level gate skipped: {str(_lg_err)[:80]}")

        # Phase 12: cache writes
        _redis_set(RHETORIC_CACHE_KEY, result, ttl=CACHE_TTL)
        compact = {k: result.get(k) for k in (
            'theatre_level', 'theatre_score', 'theatre_label',
            'signal_text_short', 'signal_text_long', 'l5_gate',
            'top_signals', 'civilian_pressure_level',
            'oil_extraction_level', 'essequibo_level',
            'diplomatic_level', 'scanned_at', 'top_indicator', 'transition',
        )}
        _redis_set(SUMMARY_CACHE_KEY, compact, ttl=CACHE_TTL)

        # ── Phase 13: canonical history snapshot (May 22 2026 reconciled schema) ──
        # Universal fields read by wha_regional_bluf.prose_v2:
        #   theatre_level, theatre_score, scanned_at, red_lines_count
        # Plus VZ-specific vector levels.
        snapshot = {
            'theatre_level':     theatre_level,
            'theatre_score':     composite,
            'scanned_at':        result.get('scanned_at') or datetime.now(timezone.utc).isoformat(),
            'red_lines_count':   len(interpreter_output.get('red_lines', [])) if interpreter_output else 0,
            'civilian_pressure': civ_press_lvl,
            'oil_extraction':    oil_lvl,
            'essequibo':         essequibo_lvl,
            'diplomatic':        diplomatic_lvl,
            'transition_stage':  transition.get('stage', 0),
        }
        _redis_lpush_trim(HISTORY_KEY, snapshot, max_len=336)

        print(f'[VZ Rhetoric] === Scan complete in {elapsed}s — L{theatre_level} {theatre_label} (score {composite}) ===')
        return result

    except Exception as e:
        import traceback
        print(f'[VZ Rhetoric] ❌ Scan failed: {type(e).__name__}: {e}')
        traceback.print_exc()
        return {'success': False, 'error': str(e)[:200]}
    finally:
        _scan_running = False


# ════════════════════════════════════════════════════════════════════
# CACHE / BACKGROUND REFRESH HELPERS
# ════════════════════════════════════════════════════════════════════

def get_venezuela_rhetoric_cache():
    """Return cached result or None."""
    return _redis_get(RHETORIC_CACHE_KEY)


def _background_refresh():
    """
    Background thread: refresh VZ scan every SCAN_INTERVAL_HOURS hours.
    Boot delay lets Render warm up before first scan kicks off.
    Pattern mirrors Cuba/Chile/Peru/US — canonical platform behavior.
    """
    time.sleep(90)  # Boot delay — let Render warm up
    while True:
        try:
            print(f'[VZ Rhetoric] Background refresh starting...')
            run_venezuela_rhetoric_scan(force=True)
        except Exception as e:
            print(f'[VZ Rhetoric] Background refresh error: {str(e)[:120]}')
        # Sleep until next scheduled refresh
        time.sleep(SCAN_INTERVAL_HOURS * 3600)


_bg_thread = None


def start_background_refresh():
    """Start the persistent background refresh thread (12hr cadence).

    v1.1.0: idempotent. It used to start a NEW infinite loop on every call,
    and the public /refresh route called it -- so each visit to that URL
    added another thread that re-ran the paid NewsAPI / Brave fallbacks
    forever. Now there is only ever one.
    """
    global _bg_thread
    if _bg_thread is not None and _bg_thread.is_alive():
        return _bg_thread
    _bg_thread = threading.Thread(target=_background_refresh, daemon=True)
    _bg_thread.start()
    print(f'[VZ Rhetoric] Background refresh thread started — every {SCAN_INTERVAL_HOURS}hr')
    return _bg_thread


# ── Public force gate (v1.1.0) ──
# Same rule as the WHA app's _public_force_allowed: one forced rescan per
# 15 minutes, however many people press the button. A forced scan can reach
# the NewsAPI / Brave fallbacks, so this is a cost guard, not just politeness.
FORCE_MIN_GAP_SECONDS = 15 * 60
_last_forced_scan = 0.0
_force_lock = threading.Lock()


def _force_allowed():
    global _last_forced_scan
    with _force_lock:
        now = time.time()
        if now - _last_forced_scan < FORCE_MIN_GAP_SECONDS:
            return False
        _last_forced_scan = now
        return True


# ════════════════════════════════════════════════════════════════════
# ENDPOINT REGISTRATION
# ════════════════════════════════════════════════════════════════════

def _without_posted_news(read):
    """Dec 24 2026: Google News also returns Instagram posts, and the page listed
    them as news. They leave the reply only: the level still counts them, and
    posts from the Bluesky and Telegram accounts we chose keep their own tab."""
    actors = read.get('actors')
    if not isinstance(actors, dict):
        return read
    def keep(a):
        return not (isinstance(a, dict) and a.get('feed_type') not in ('bluesky', 'telegram')
                    and is_social_item(a))
    return dict(read, actors={
        name: dict(actor, **{k: [a for a in actor[k] if keep(a)]
                             for k in ('articles', 'top_articles') if isinstance(actor.get(k), list)})
        if isinstance(actor, dict) else actor
        for name, actor in actors.items()})


def register_venezuela_rhetoric_endpoints(app):
    """Register /api/rhetoric/venezuela endpoints on the Flask app."""

    @app.route('/api/rhetoric/venezuela', methods=['GET'])
    def venezuela_rhetoric():
        force = request.args.get('force', '').lower() in ('true', '1', 'yes')
        if force and not _force_allowed():
            force = False   # rate-limited: serve the cache instead

        if not force:
            cached = _redis_get(RHETORIC_CACHE_KEY)
            if cached:
                cached['from_cache'] = True
                return jsonify(_without_posted_news(cached))

        # Non-blocking scan with 25s timeout; fall back to cache if scan exceeds
        executor = ThreadPoolExecutor(max_workers=1)
        future = executor.submit(run_venezuela_rhetoric_scan, True)
        executor.shutdown(wait=False)

        try:
            result = future.result(timeout=25)
            if result:
                result['from_cache'] = False
                return jsonify(_without_posted_news(result))
            # Scan in progress; fall through to cache
            cached = _redis_get(RHETORIC_CACHE_KEY)
            if cached:
                cached['from_cache'] = True
                cached['scan_triggered'] = True
                return jsonify(_without_posted_news(cached))
            return jsonify({'success': False, 'error': 'Scan in progress, no cache yet'}), 503
        except Exception:
            cached = _redis_get(RHETORIC_CACHE_KEY)
            if cached:
                cached['from_cache'] = True
                cached['scan_triggered'] = True
                return jsonify(_without_posted_news(cached))
            return jsonify({'success': False, 'error': 'Scan timeout, no cache available'}), 503

    @app.route('/api/rhetoric/venezuela/summary', methods=['GET'])
    def venezuela_rhetoric_summary():
        cached = _redis_get(SUMMARY_CACHE_KEY)
        if not cached:
            return jsonify({'success': False, 'error': 'No data yet — trigger a scan first'}), 404
        return jsonify({'success': True, **cached, 'from_cache': True})

    @app.route('/api/rhetoric/venezuela/history', methods=['GET'])
    def venezuela_rhetoric_history():
        # Fetch list from Redis
        try:
            resp = requests.get(
                f"{UPSTASH_URL}/lrange/{HISTORY_KEY}/0/-1",
                headers={'Authorization': f'Bearer {UPSTASH_TOKEN}'},
                timeout=5,
            )
            if resp.status_code != 200:
                return jsonify({'success': False, 'error': 'Redis fetch failed'}), 500
            raw = resp.json().get('result', [])
            history = []
            for entry in raw:
                try:
                    history.append(json.loads(entry))
                except (TypeError, ValueError):
                    continue
            return jsonify({'success': True, 'history': history, 'count': len(history)})
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)[:120]}), 500

    @app.route('/api/rhetoric/venezuela/refresh', methods=['POST', 'GET'])
    def venezuela_rhetoric_refresh():
        """Trigger ONE background scan (rate-limited); returns immediately."""
        if not _force_allowed():
            return jsonify({'success': False,
                            'message': 'A scan ran in the last 15 minutes -- serving cache.'}), 429
        if _scan_running:
            return jsonify({'success': True, 'message': 'Scan already running'})
        threading.Thread(target=run_venezuela_rhetoric_scan, kwargs={'force': True},
                         daemon=True).start()
        return jsonify({'success': True, 'message': 'Background scan triggered'})

    print('[VZ Rhetoric] Endpoints registered: /api/rhetoric/venezuela, /summary, /history, /refresh')


# ════════════════════════════════════════════════════════════════════
# MODULE LOAD BANNER
# ════════════════════════════════════════════════════════════════════
print(f'[VZ Rhetoric] Module loaded — {len(ACTORS)} actors, 6 vectors + transition track, '
      f'evidence layer on (v1.1.0 Nov 4 2026)')
