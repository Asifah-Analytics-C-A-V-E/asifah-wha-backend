"""
rhetoric_tracker_chile.py
=========================================================
Chile Rhetoric Tracker v1.3.0 — Asifah Analytics
Built: May 9, 2026 · v1.2.0 Nov 4, 2026 · v1.3.0 Dec 6, 2026

v1.3.0 (Dec 6 2026) -- the new plumbing (wha_discipline + wha_ripples):
  * VOICE-OF: Russian, Chinese and Iranian state media are listed in
    voice_of_lane, never scored.
  * HISTORY: a story naming 2024 or earlier cannot fire a severity 3+ trigger.
  * RIPPLES + UNASKED: ripple_map / ripples_lit / unasked_question on the payload.

v1.2.0 (Nov 4 2026) -- WHA Phase 2 refresh (same pass as Peru 1.1.0 / Cuba 1.4.0)
  * GEOGRAPHY FILTER. An article counts for Chile only if it is about Chile:
    it names Chile (or a Chilean place, institution or company), or it comes
    from a Chilean outlet AND names no other country. Mapuche items also need
    Chilean geography -- the Mapuche signal was being fed by an Argentine
    Bariloche story. The China actor carried 'neuquén' (an Argentine
    province, home of China's Argentine space station); removed.
  * WORD BOUNDARIES. Keywords match whole words on accent-folded text:
    'andina' matched Peru's Andina news agency, 'kast' would match
    'broadcast', 'gabinete' matched any country's cabinet.
  * EVIDENCE (shared evidence_gate). A tripwire counts at full severity only
    with 2+ separate outlets; one outlet = elevated ("approaching"); hedged
    or social = rumour. Volume alone tops out at 'elevated'. Items older than
    10 days are dropped. Routine 30-day renewals of the southern state of
    exception are excluded (it has been renewed since Oct 2021).
  * CURRENT FACTS. Kast has been president since Mar 11 2026; the
    presidency actor reads Kast, not Boric. "Boric resignation" ->
    president_resignation; the approval-cliff tripwire removed
    ('aprobación 20' matched "aprobación 2026").
  * BUGS. _write_chile_fingerprints indexed dict tripwires as tuples
    (t[1]) and crashed every scan, so chile_copper_disruption /
    chile_lithium_disruption were never written. red_lines_count counted
    every tripwire hit. Both fixed.
  * Plain top_indicator; spoke:china:chile and spoke:us:chile (30h TTL);
    ?refresh gated to one forced scan per 15 minutes.

7-actor rhetoric and pressure tracker for Chile, modeled on the Peru
tracker pattern (Apr 2026) but tuned to Chile's analytical distinctions:

  • More institutionally stable than Peru — `constitutional_politics`
    actor takes the structural-stability slot Peru's FFAA + VRAEM occupied
  • China posture is *cautious* (no Chancay-equivalent flagship); lithium
    dependency is structural — expect lower volume but more economically-
    loaded signals than Peru's Chancay/BRI tempo
  • Mapuche conflict has narrower geographic footprint (Araucanía /
    Biobío) but recurring violent incidents — analytically equivalent
    to Peru's VRAEM in salience but politically/legally distinct
    (autonomy-claim politics, not narco-insurgency)

ACTORS (7 total):
  1. presidency             — Boric admin / 2026 election context
  2. cancilleria             — MINREL / Pacific Alliance / regional posture
  3. mining_sector           — Codelco state + private (BHP, Anglo, Antofagasta)
                                + SQM / Albemarle lithium politics
  4. mapuche_conflict        — Araucanía / Biobío conflict zone
  5. constitutional_politics — post-2022/2023 referendum aftermath,
                                institutional drift, Congressional dynamics
  6. us_chile                — Embassy Santiago / SOUTHCOM / Pacific
                                Council / lithium strategic-minerals dialog / FTA
  7. china_chile             — lithium / copper investment / FTA review /
                                BRI ambivalence

ANALYTICAL VECTORS (4):
  • domestic_stability  = presidency + constitutional_politics + mapuche_conflict
  • resource_sector     = mining_sector
  • us_alignment        = us_chile
  • china_alignment     = china_chile

CROSS-TRACKER ARCHITECTURE:
  • READS  /api/wha/commodity-fingerprint/chile (copper + lithium supply-risk
    fingerprints, via WHA-local proxy with 1h TTL)
  • READS  rhetoric:china:latest, rhetoric:iran:latest, rhetoric:russia:latest
    sibling fingerprints from Asia / ME backends (China LAC, Iran LatAm,
    Hezbollah TBA — quiet tripwires, armed-and-watching by design)
  • WRITES chile_china_axis_active, chile_lithium_disruption,
    chile_copper_disruption, chile_constitutional_pressure for downstream
    consumers (regional BLUF, GPI)

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

import os
import re
import json
import time
import threading
import requests
from datetime import datetime, timezone, timedelta
from flask import jsonify, request

# Optional dependencies — degrade gracefully if missing (mirrors Peru pattern)
try:
    import feedparser
    FEEDPARSER_AVAILABLE = True
except ImportError:
    FEEDPARSER_AVAILABLE = False
    print("[Chile Rhetoric] ⚠️  feedparser unavailable — RSS disabled")

print("[Chile Rhetoric] Module loading...")


# v1.3.0 (Dec 6 2026): the new plumbing -- foreign state media listed, never scored;
# a story naming 2024 or earlier cannot fire a serious trigger; ripple chains and
# the standing unasked question ride on the payload.
try:
    from wha_discipline import split_voice, historical, attach as _attach_discipline
    from wha_ripples import RIPPLES as _RIPPLES, UNASKED as _UNASKED, RIPPLES_AS_OF as _RIPPLES_AS_OF
    _DISCIPLINE = True
except ImportError:                                   # pragma: no cover
    _DISCIPLINE = False
    def split_voice(a): return list(a), []
    def historical(t): return False
    def _attach_discipline(result, **kw): return result
    _RIPPLES, _UNASKED, _RIPPLES_AS_OF = {}, {}, ''

# Shared evidence rules (v1.2.0). Fallbacks keep the tracker running if the
# module is missing -- but without the filters, so deploy it.
try:
    from evidence_gate import (TripwireLedger, drop_stale, outlet_of, is_hedged,
                               MAX_ARTICLE_AGE_DAYS)
    EVIDENCE_GATE_AVAILABLE = True
except ImportError:
    print("[Chile Rhetoric] ⚠️  evidence_gate unavailable -- evidence filters OFF")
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

# ============================================
# CONFIGURATION
# ============================================
UPSTASH_REDIS_URL   = os.environ.get('UPSTASH_REDIS_URL')
UPSTASH_REDIS_TOKEN = os.environ.get('UPSTASH_REDIS_TOKEN')
NEWSAPI_KEY         = os.environ.get('NEWSAPI_KEY')
BRAVE_API_KEY       = os.environ.get('BRAVE_API_KEY')

CACHE_KEY           = 'rhetoric:chile:latest'
HISTORY_KEY         = 'rhetoric:chile:history'  # canonical snapshot index (May 22 2026 — read by wha_regional_bluf.prose_v2)
CACHE_TTL_HOURS     = 13          # 12h refresh + 1h buffer
SCAN_INTERVAL_HOURS = 12

# WHA-local self URL — for reading commodity fingerprints from the WHA proxy
WHA_BACKEND_SELF_URL = os.environ.get(
    'WHA_BACKEND_SELF_URL',
    'http://localhost:10000'
)
COMMODITY_FINGERPRINT_AVAILABLE = True

# Cross-theater amplifier sibling tracker keys (Redis)
SIBLING_TRACKER_KEYS = {
    'china':    'rhetoric:china:latest',
    'iran':     'rhetoric:iran:latest',
    'russia':   'rhetoric:russia:latest',
}

# Optional signal interpreter (loaded lazily — if absent, tracker still works)
try:
    from chile_signal_interpreter import (
        build_top_signals as _interp_top_signals,
        build_executive_summary as _interp_exec_summary,
        build_so_what_factor as _interp_so_what,
        score_alignment_drift as _interp_alignment_drift,
        build_alignment_drift_top_signal as _interp_drift_signal,
    )
    try:
        from chile_signal_interpreter import build_top_indicator as _interp_top_indicator
    except ImportError:
        _interp_top_indicator = None
    INTERPRETER_AVAILABLE = True
    print("[Chile Rhetoric] ✅ Signal interpreter loaded")
except ImportError:
    INTERPRETER_AVAILABLE = False
    print("[Chile Rhetoric] ⚠️  Signal interpreter unavailable — tracker will emit raw fields only")


# ============================================
# ACTOR DEFINITIONS
# ============================================
# Each actor:
#   - name, flag, icon, role (for UI)
#   - vector (for 4-vector composite)
#   - keywords (mix of EN + ES for matching across feed languages)
#   - tripwires (low-base-rate high-impact patterns; severity 0-4)
#   - baseline (expected signal volume per week — used for level calibration)

ACTORS = {
    'presidency': {
        'name':     'Presidency',
        'flag':     '🇨🇱',
        'icon':     '🏛️',
        'role':     'Executive Branch / Kast Government (since Mar 11 2026)',
        'vector':   'domestic_stability',
        'baseline': 14,
        'keywords': [
            # English
            'kast', 'jose antonio kast', 'chilean president', 'chile president', 'la moneda',
            'chilean government', 'kast administration', 'kast government',
            'chile cabinet', 'chilean cabinet',
            # Spanish
            'presidente kast', 'gobierno de kast', 'gobierno kast', 'la moneda',
            'gobierno de chile', 'gobierno chileno', 'ejecutivo chileno',
            'palacio de la moneda', 'gabinete', 'cambio de gabinete',
            'ministro del interior', 'ministro de seguridad', 'ministro de hacienda',
            # Approval / polls
            'aprobacion de kast', 'kast approval', 'cadem', 'encuesta cep', 'criteria',
        ],
        'tripwires': [
            # Dec 27 2026, the ripple sets the level (leader_exit.py): a lawful exit hands power over, so it stays at L2.
            ('president_resignation', 2, ['renuncia kast', 'kast resigns', 'dimision de kast',
                                          'renuncia del presidente kast']),
            ('cabinet_collapse',     2, ['renuncia masiva de ministros', 'cabinet collapses',
                                          'ministers resign en masse', 'crisis de gabinete']),
        ],
    },
    'cancilleria': {
        'name':     'Cancillería (MINREL)',
        'flag':     '🇨🇱',
        'icon':     '🤝',
        'role':     'Foreign Ministry / Regional Posture',
        'vector':   'domestic_stability',
        'baseline': 8,
        'keywords': [
            # English
            'chilean foreign ministry', 'chile foreign minister',
            'minrel', 'pacific alliance chile', 'chilean diplomacy',
            'chile-bolivia relations', 'chile-peru relations',
            'chile-argentina relations', 'mercosur chile',
            # Spanish
            'cancillería chile', 'minrel', 'alberto van klaveren',
            'política exterior chile', 'alianza del pacífico',
            'relaciones bolivia chile', 'relaciones peru chile',
            'mercosur chile', 'unasur', 'celac',
            # Maritime / territorial
            'salida al mar bolivia', 'mar territorial chile',
            'demarcación', 'la haya chile', 'icj chile',
        ],
        'tripwires': [
            ('boundary_crisis',      3, ['crisis fronteriza', 'border crisis chile', 'incidente fronterizo']),
            ('icj_filing',           3, ['icj chile filing', 'la haya nuevo caso', 'corte internacional chile']),
        ],
    },
    'fisheries_sector': {
        'name':     'Fisheries Sector',
        'flag':     '\U0001F1E8\U0001F1F1',
        'icon':     '\U0001F41F',
        'role':     'Anchoveta quota + salmon farming + fishmeal (secondary resource axis; Humboldt sibling to Peru)',
        'vector':   'resource_sector',
        'baseline': 4,   # LOW — Chile fisheries is a minor political signal vs. copper/lithium; dormant convergence scaffolding
        'keywords': [
            # English — anchoveta / fishmeal / quota
            'chile anchoveta', 'chile fishmeal', 'chile fishing quota',
            'sernapesca', 'subpesca chile', 'chile fishing law',
            'chile industrial fishing', 'chile fishing ban',
            'humboldt current chile', 'chile fisheries collapse',
            # English — salmon (Chile is world #2 salmon farmer; consumes fishmeal)
            'chile salmon farming', 'salmon chile', 'salmonicultura',
            'chile salmon exports', 'aysen salmon', 'los lagos salmon',
            # Spanish — anchoveta / pesca
            'anchoveta chile', 'cuota pesquera', 'ley de pesca chile',
            'pesca industrial chile', 'harina de pescado',
            'jibia chile', 'merluza chile', 'sardina chile',
            'sernapesca', 'subpesca', 'veda pesca chile',
            'colapso pesquero', 'sobreexplotación pesca',
            # Spanish — salmon
            'salmón chile', 'salmonicultura chile', 'exportación salmón',
        ],
        'tripwires': [
            ('fishing_quota_cut',      3, ['cuota pesquera', 'fishing quota cut chile', 'recorte cuota', 'veda anchoveta']),
            ('fishing_law_reform',     3, ['ley de pesca', 'chile fishing law reform', 'reforma ley pesca']),
            ('salmon_disruption',      2, ['salmon disease chile', 'salmón mortandad', 'salmon algal bloom', 'floración algas salmón']),
            ('fisheries_collapse',     3, ['colapso pesquero', 'fisheries collapse chile', 'anchoveta collapse']),
        ],
    },
    'mining_sector': {
        'name':     'Mining Sector',
        'flag':     '🇨🇱',
        'icon':     '⛏️',
        'role':     'Codelco + Private (BHP / Anglo / Antofagasta) + SQM/Albemarle Lithium',
        'vector':   'resource_sector',
        'baseline': 18,
        'keywords': [
            # English — copper anchors
            'codelco', 'chuquicamata', 'el teniente', 'division andina', 'codelco andina',
            'salvador mine', 'gabriela mistral mine',
            'escondida', 'bhp escondida', 'minera escondida',
            'collahuasi', 'los pelambres', 'antofagasta minerals',
            'quebrada blanca', 'minera spence', 'centinela',
            'anglo american chile', 'sur andes', 'los bronces',
            # English — lithium anchors
            'sqm chile', 'sociedad quimica minera',
            'albemarle chile', 'salar de atacama lithium',
            'codelco lithium', 'chile lithium nationalization',
            'national lithium strategy chile',
            # Spanish — copper
            'cobre chile', 'producción cobre chile',
            'codelco chuquicamata', 'mineros chile', 'sindicato cobre',
            'huelga minera chile', 'paralización minera',
            'precio cobre', 'cobre lme', 'comisión chilena del cobre', 'cochilco',
            # Spanish — lithium
            'litio chile', 'litio salar de atacama',
            'sociedad química y minera', 'sqm tianqi',
            'estrategia nacional litio', 'codelco litio',
            'corfo litio', 'royalty litio',
            # Strikes / labor
            'huelga codelco', 'huelga escondida', 'huelga el teniente',
            'paralización minera chile', 'strike codelco', 'strike escondida',
        ],
        'tripwires': [
            ('escondida_strike',          3, ['escondida strike', 'huelga escondida', 'paralización escondida']),
            ('codelco_strike',            3, ['codelco strike', 'huelga codelco', 'paralización codelco']),
            ('chuquicamata_disruption',   3, ['chuquicamata cierre', 'chuquicamata closure', 'chuquicamata suspension']),
            ('lithium_nationalization',   3, ['lithium nationalization', 'nacionalización litio', 'estatización litio']),
            ('mining_fatality',           3, ['minero muerto', 'mining fatality chile', 'accidente fatal mina']),
        ],
    },
    'mapuche_conflict': {
        'name':     'Mapuche Conflict',
        'flag':     '🇨🇱',
        'icon':     '🔥',
        'role':     'Araucanía / Biobío Conflict Zone',
        'vector':   'domestic_stability',
        'baseline': 9,
        'keywords': [
            # English
            'mapuche', 'araucania', 'wallmapu', 'cam mapuche',
            'arauco malleco', 'coordinadora arauco malleco',
            'temuco violence', 'biobio violence',
            'mapuche autonomy', 'mapuche territory claim',
            'chile indigenous conflict',
            # Spanish — direct
            'conflicto mapuche', 'pueblo mapuche', 'wallmapu',
            'cam coordinadora', 'cam arauco malleco',
            'estado de excepción araucanía', 'estado de excepción biobío',
            'macrozona sur', 'zonas conflictuadas',
            # Specific incidents / violence patterns
            'atentado mapuche', 'incendio camiones', 'quema de camiones',
            'usurpación de tierras', 'tomas de fundos',
            'helicóptero pdi', 'pdi araucanía',
            # Communities + leaders
            'temucuicui', 'lof temucuicui', 'héctor llaitul',
            'machi linconao', 'celestino córdova',
        ],
        'tripwires': [
            ('state_of_exception',    3, ['estado de excepción araucanía', 'state of exception araucania', 'estado de excepción macrozona']),
            ('mass_arson',            3, ['quema masiva', 'incendios coordinados', 'mass arson araucania']),
            ('mapuche_fatality',      3, ['mapuche muerto', 'comunero muerto', 'mapuche killed']),
            ('cam_attack',            3, ['atentado cam', 'cam attack', 'coordinadora atentado']),
        ],
    },
    'constitutional_politics': {
        'name':     'Constitutional Politics',
        'flag':     '🇨🇱',
        'icon':     '⚖️',
        'role':     'Post-Referendum Aftermath / Congressional Dynamics',
        'vector':   'domestic_stability',
        'baseline': 11,
        'keywords': [
            # English
            'chilean constitution', 'chile constitution', 'constitutional referendum chile',
            'constitutional convention chile', 'rejection vote 2022',
            'constitutional council chile', 'rejection 2023',
            'chile congressional dynamics', 'chilean senate',
            'chile chamber of deputies', 'chile congress',
            'chile pension reform', 'chile pension afp',
            'chile tax reform', 'chile fiscal pact',
            # Spanish
            'constitución chile', 'nueva constitución chile',
            'plebiscito constitucional', 'rechazo plebiscito',
            'consejo constitucional', 'comisión experta',
            'cámara de diputados', 'senado chile', 'congreso chile',
            'reforma de pensiones', 'reforma previsional chile',
            'afp chile', 'reforma tributaria', 'pacto fiscal',
            # Constitutional crisis / executive-legislative friction
            'acusación constitucional', 'impeachment chile',
            'censura ministro', 'destitución ministro',
            'oposición chilena', 'partidos oposición',
        ],
        'tripwires': [
            ('impeachment_vote',         2, ['acusación constitucional aprobada', 'impeachment passed chile']),
            ('cabinet_minister_ousted',  1, ['ministro destituido', 'minister ousted chile', 'censura ministro aprobada']),
            ('major_reform_collapse',    2, ['reforma previsional rechazada', 'pension reform rejected', 'reforma tributaria rechazada']),
        ],
    },
    'us_chile': {
        'name':     'US-Chile Bilateral',
        'flag':     '🇺🇸',
        'icon':     '🤝',
        'role':     'Embassy Santiago / SOUTHCOM / Strategic Minerals / FTA',
        'vector':   'us_alignment',
        'baseline': 7,
        'keywords': [
            # English
            'us chile relations', 'embassy santiago', 'us embassy chile',
            'southcom chile', 'pacific council chile',
            'chile fta', 'us chile free trade agreement',
            'strategic minerals dialogue', 'chile lithium united states',
            'chile critical minerals', 'irna chile',
            'usaid chile', 'us state department chile',
            'antofagasta basing', 'us military chile',
            # Spanish
            'relaciones eeuu chile', 'embajada eeuu chile',
            'embajador eeuu chile', 'tlc estados unidos chile',
            'minerales críticos chile', 'minerales estratégicos',
            'ejercicios conjuntos chile', 'unitas chile', 'pacific dragon',
            'cooperación bilateral chile estados unidos',
            # USAID — historical context only (dissolved 2025)
            'usaid chile historical', 'former usaid chile',
            # NEW (Jun 2026) -- US counter-pressure / China-displacement contest layer
            'monroe doctrine', 'doctrina monroe', 'updated monroe doctrine',
            'better partner', 'better trade partner',
            'limit china', 'select committee', 'house select committee',
            'brandon judd', 'us pressure chile', 'eeuu presiona chile',
            'us warns chile', 'eeuu advierte chile',
            'pushes back against chinese',
            'suspending the project', 'suspende proyecto', 'observatory suspended',
            'china dual use concern', 'pulling latin america',
        ],
        'tripwires': [
            ('strategic_minerals_pact', 3, ['us chile critical minerals agreement', 'pacto minerales críticos chile estados unidos']),
            ('ambassador_recall',       4, ['embajador retirado', 'ambassador recalled chile']),
            ('joint_exercise_friction', 2, ['ejercicio conjunto cancelado', 'joint exercise canceled chile']),
            ('project_contestation',    3, ['suspending the project', 'suspende proyecto', 'blocked the observatory', 'stopped a chinese', 'observatory suspended', 'pushes back against chinese']),
            ('monroe_doctrine_invoked', 2, ['monroe doctrine', 'doctrina monroe']),
            ('us_displacement_push',    2, ['better partner', 'limit china', 'select committee']),
        ],
    },
    'china_chile': {
        'name':     'China-Chile Bilateral',
        'flag':     '🇨🇳',
        'icon':     '🐉',
        'role':     'Lithium / Copper Investment / FTA Review / BRI Ambivalence',
        'vector':   'china_alignment',
        'baseline': 9,
        'keywords': [
            # English
            'china chile relations', 'chile china fta',
            'tianqi sqm', 'tianqi chile', 'tianqi lithium',
            'ganfeng lithium chile', 'byd chile',
            'china investment chile', 'huawei chile',
            'china belt and road chile', 'chile bri',
            'beijing chile bilateral', 'xi jinping chile',
            'china strait of magellan', 'china magellan',
            # Spanish
            'relaciones china chile', 'tlc china chile',
            'tianqi sqm', 'inversión china chile',
            'huawei chile', 'belt and road chile',
            'cumbre china chile', 'embajador china chile',
            'cooperación china chile', 'comercio china chile',
            # Strategic infrastructure
            'cable submarino transpacific', 'humboldt cable',
            'puerto san antonio china', 'puerto valparaíso china',
            'observatorio chino chile', 'estación espacial china',
            # Lithium specifically
            'tianqi sqm 24%', 'china lithium chile',
            'ganfeng codelco', 'byd salar maricunga',
            # NEW (Jun 2026) -- Scientific / space dual-use inroad layer
            'observatorio atacama', 'telescopio chino', 'observatorio chino',
            'radio telescope china', 'chinese radio telescope',
            'astronomical observatory china', 'national astronomical observatory',
            'universidad católica del norte', 'catholic university of the north',
            'near-earth', 'objetos cercanos a la tierra',
            # v1.2.0: 'neuquén' / 'cesco' / 'deep space station' removed -- China's
            # deep-space station is in Neuquén, ARGENTINA. It fed China-Chile.
            'dual-use observatory', 'satellite tracking china',
            # NEW -- Diplomatic anti-US alignment layer
            'sovereign right', 'derecho soberano', 'elegir socios',
            'multipolar', 'injerencia estadounidense', 'niu qingbao',
            'desinformación china', 'china lashes out',
            # NEW -- Security-cooperation / presence-by-invitation rung
            'china police training', 'cooperación policial china',
            'safe city china', 'ciudad segura china', 'china surveillance chile',
            # NEW -- Economic-capture depth (structural dependency)
            'largest trading partner', 'mayor socio comercial',
            'lithium offtake', 'codelco china',
        ],
        'tripwires': [
            ('chinese_naval_visit',     3, ['china naval chile', 'pla navy chile', 'buque chino chile']),
            ('major_infra_milestone',   3, ['china port chile groundbreaking', 'cable transpacífico inauguración']),
            ('fta_renegotiation',       2, ['fta china chile renegotiation', 'tlc china chile renegociación']),
            ('dual_use_facility',       3, ['telescopio chino', 'radio telescope', 'observatorio atacama', 'chinese observatory']),
            ('diplomatic_anti_us',      2, ['sovereign right', 'derecho soberano', 'injerencia estadounidense', 'lashes out at us']),
            ('security_cooperation',    3, ['china police training', 'cooperación policial china', 'ciudad segura china']),
        ],
    },
}

# ============================================
# VECTOR DEFINITIONS
# ============================================
VECTORS = {
    'domestic_stability': {
        'name': 'Domestic Stability',
        'actors': ['presidency', 'cancilleria', 'mapuche_conflict', 'constitutional_politics'],
    },
    'resource_sector': {
        'name': 'Resource-Sector Politics',
        'actors': ['mining_sector', 'fisheries_sector'],
    },
    'us_alignment': {
        'name': 'US Alignment',
        'actors': ['us_chile'],
    },
    'china_alignment': {
        'name': 'China Alignment',
        'actors': ['china_chile'],
    },
}


# ============================================
# RSS FEEDS — Native Chilean Spanish + regional
# ============================================
RSS_FEEDS = {
    'la_tercera':  {'url': 'https://www.latercera.com/feed/',                            'name': 'La Tercera',         'language': 'es'},
    'el_mercurio': {'url': 'https://www.emol.com/sindicacion/rss.asp?canal=44',          'name': 'El Mercurio (Emol)', 'language': 'es'},
    'biobio':      {'url': 'https://www.biobiochile.cl/lista_de_noticias.rss',           'name': 'BioBioChile',        'language': 'es'},
    'cooperativa': {'url': 'https://www.cooperativa.cl/noticias/site/tax/port/all/rss_2-1.xml', 'name': 'Cooperativa',  'language': 'es'},
    'reuters_la':  {'url': 'https://www.reutersagency.com/feed/?best-regions=latin-america&post_type=best',
                    'name': 'Reuters LatAm', 'language': 'en'},
}


# ============================================
# GDELT QUERIES — English + Spanish
# ============================================
GDELT_QUERIES_EN = [
    'Chile Boric',                    'Chile cabinet reshuffle',
    'Codelco strike',                 'Escondida strike',
    'Chile mining sector',            'Chile lithium nationalization',
    'SQM Tianqi',                     'Albemarle Chile',
    'Mapuche Araucania',              'Chile state of exception',
    'Chile constitutional reform',    'Chile pension reform',
    'US Chile critical minerals',     'Chile FTA review',
    'China Chile investment',         'Tianqi SQM stake',
    'Chile fishing quota',            'Chile anchoveta salmon',  # fisheries (dormant convergence scaffold)
]

GDELT_QUERIES_ES = [
    'Boric gabinete',                 'cambio gabinete Chile',
    'huelga Codelco',                 'huelga Escondida',
    'litio Chile nacionalización',    'estrategia nacional litio',
    'mapuche Araucanía',              'estado excepción Araucanía',
    'reforma previsional Chile',      'reforma constitucional',
    'acusación constitucional',       'cancillería Chile',
    'inversión china Chile',          'tianqi SQM',
    'minerales críticos Chile',
    'cuota pesquera Chile',           'ley de pesca Chile',  # fisheries (dormant convergence scaffold)
]


# ============================================
# ALERT-LEVEL CALIBRATION
# ============================================
LEVEL_NAMES = ['low', 'normal', 'elevated', 'high', 'surge']


def actor_alert_level(score, baseline):
    """Map a weighted score to a categorical alert level."""
    if baseline <= 0: baseline = 1
    ratio = score / baseline
    if ratio >= 2.5:  return 'surge'
    if ratio >= 1.7:  return 'high'
    if ratio >= 1.1:  return 'elevated'
    if ratio >= 0.4:  return 'normal'
    return 'low'


# ============================================
# REDIS HELPERS
# ============================================
def _redis_get(key):
    if not (UPSTASH_REDIS_URL and UPSTASH_REDIS_TOKEN):
        return None
    try:
        resp = requests.get(
            f"{UPSTASH_REDIS_URL}/get/{key}",
            headers={'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}'},
            timeout=5,
        )
        body = resp.json()
        if body.get('result'):
            return json.loads(body['result'])
    except Exception as e:
        print(f"[Chile Rhetoric] Redis get error ({key}): {str(e)[:120]}")
    return None


def _redis_set(key, value, ttl_hours=CACHE_TTL_HOURS):
    if not (UPSTASH_REDIS_URL and UPSTASH_REDIS_TOKEN):
        return False
    try:
        url = f"{UPSTASH_REDIS_URL}/setex/{key}/{int(ttl_hours * 3600)}"
        resp = requests.post(
            url,
            headers={'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}'},
            data=json.dumps(value, default=str),
            timeout=8,
        )
        return resp.status_code == 200
    except Exception as e:
        print(f"[Chile Rhetoric] Redis set error ({key}): {str(e)[:120]}")
        return False


def _redis_lpush_trim(key, value, max_len=336):
    """LPUSH + LTRIM to keep rolling history (336 = 14 days × 24 hourly entries).
    Canonical helper added May 22 2026 — mirrors Cuba pattern, read by wha_regional_bluf.prose_v2."""
    if not UPSTASH_REDIS_URL or not UPSTASH_REDIS_TOKEN:
        return False
    try:
        resp = requests.post(
            f"{UPSTASH_REDIS_URL}/lpush/{key}",
            headers={'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}'},
            data=json.dumps(value, default=str),
            timeout=8,
        )
        if resp.status_code != 200:
            return False
        requests.post(
            f"{UPSTASH_REDIS_URL}/ltrim/{key}/0/{max_len - 1}",
            headers={'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}'},
            timeout=8,
        )
        return True
    except Exception as e:
        print(f"[Chile Rhetoric] Redis LPUSH error ({key}): {str(e)[:120]}")
        return False


def load_cache():
    return _redis_get(CACHE_KEY)


def save_cache(data):
    return _redis_set(CACHE_KEY, data, ttl_hours=CACHE_TTL_HOURS)


def is_cache_fresh(data):
    if not data or 'scanned_at' not in data:
        return False
    try:
        scanned = datetime.fromisoformat(data['scanned_at'])
        age_hours = (datetime.now(timezone.utc) - scanned).total_seconds() / 3600
        return age_hours < SCAN_INTERVAL_HOURS
    except Exception:
        return False


# ============================================
# SIGNAL FETCHERS — RSS / GDELT / NewsAPI / Brave
# ============================================
def fetch_rss_articles(feed_id, feed_config, max_articles=30):
    """Fetch + parse one RSS feed."""
    out = []
    if not FEEDPARSER_AVAILABLE:
        return out
    try:
        parsed = feedparser.parse(feed_config['url'])
        for entry in parsed.entries[:max_articles]:
            out.append({
                'title':    entry.get('title', '')[:300],
                'url':      entry.get('link', ''),
                'source':   feed_config['name'],
                'language': feed_config['language'],
                'published': entry.get('published', ''),
                'feed_type': 'rss',
            })
    except Exception as e:
        print(f"[Chile Rhetoric] RSS error ({feed_id}): {str(e)[:120]}")
    return out


def fetch_all_rss():
    if not FEEDPARSER_AVAILABLE:
        print("[Chile Rhetoric] RSS: skipped (feedparser unavailable)")
        return []
    all_articles = []
    for feed_id, cfg in RSS_FEEDS.items():
        all_articles.extend(fetch_rss_articles(feed_id, cfg))
    print(f"[Chile Rhetoric] RSS: {len(all_articles)} articles")
    return all_articles


# Shared GDELT gateway (Jul 23 2026) -- one paced, serialised path to GDELT for
# every tracker on this backend. A live scan showed seven WHA trackers calling
# api.gdeltproject.org concurrently from one process; GDELT throttled and every
# caller timed out, contributing ZERO articles backend-wide.
try:
    from gdelt_gateway import gdelt_fetch as _gw_fetch
    _GDELT_GATEWAY = True
except ImportError:
    print("[Chile Rhetoric] gdelt_gateway not available -- using direct GDELT calls")
    _GDELT_GATEWAY = False

def fetch_gdelt_query(query, language='eng', days=7, max_articles=50):
    """Routed through the shared GDELT gateway; direct path kept as fallback.

    Article shape preserved exactly -- note `source` is a plain STRING here
    (the domain), unlike the Cuba/Venezuela trackers which use a dict.
    """
    if _GDELT_GATEWAY:
        raw = _gw_fetch(query, language=language, timespan=f'{days}d',
                        maxrecords=max_articles, label=f'chile/{language}')
        return [{
            'title':     (a.get('title') or '')[:300],
            'url':       a.get('url', ''),
            'source':    a.get('source') or 'GDELT',
            'language':  language[:2] if language else 'en',
            'published': a.get('published', ''),
            'feed_type': 'gdelt',
        } for a in raw]

    out = []
    try:
        url = (
            "https://api.gdeltproject.org/api/v2/doc/doc"
            f"?query={requests.utils.quote(query)}"
            f"&mode=ArtList&format=json&maxrecords={max_articles}"
            f"&timespan={days}d&sourcelang={language}"
        )
        resp = requests.get(url, timeout=(5, 15))
        if resp.status_code == 429:
            return []
        if resp.status_code != 200:
            return []
        body = resp.json()
        for art in body.get('articles', []):
            out.append({
                'title':     (art.get('title') or '')[:300],
                'url':       art.get('url', ''),
                'source':    art.get('domain', 'GDELT'),
                'language':  language[:2] if language else 'en',
                'published': art.get('seendate', ''),
                'feed_type': 'gdelt',
            })
    except Exception:
        pass
    return out


def fetch_all_gdelt(days=7):
    out = []
    for q in GDELT_QUERIES_EN:
        out.extend(fetch_gdelt_query(q, language='eng', days=days))
        time.sleep(0.5)
    for q in GDELT_QUERIES_ES:
        out.extend(fetch_gdelt_query(q, language='spa', days=days))
        time.sleep(0.5)
    print(f"[Chile Rhetoric] GDELT: {len(out)} articles")
    return out


def fetch_newsapi(query, days=7):
    if not NEWSAPI_KEY:
        return []
    try:
        from_date = (datetime.now(timezone.utc) - timedelta(days=days)).strftime('%Y-%m-%d')
        resp = requests.get(
            'https://newsapi.org/v2/everything',
            params={
                'q': query, 'from': from_date, 'sortBy': 'relevancy',
                'pageSize': 50, 'apiKey': NEWSAPI_KEY,
            },
            timeout=10,
        )
        if resp.status_code != 200:
            return []
        body = resp.json()
        out = []
        for art in body.get('articles', []):
            out.append({
                'title':     (art.get('title') or '')[:300],
                'url':       art.get('url', ''),
                'source':    (art.get('source') or {}).get('name', 'NewsAPI'),
                'language':  'en',
                'published': art.get('publishedAt', ''),
                'feed_type': 'newsapi',
            })
        return out
    except Exception:
        return []


def fetch_all_newsapi(days=7):
    out = []
    for q in ['Chile mining', 'Boric Chile', 'Mapuche Chile', 'Codelco', 'SQM lithium', 'Chile constitutional', 'Chile fishing quota']:
        out.extend(fetch_newsapi(q, days=days))
        time.sleep(0.3)
    print(f"[Chile Rhetoric] NewsAPI: {len(out)} articles")
    return out


def fetch_brave(query, days=7):
    if not BRAVE_API_KEY:
        return []
    try:
        resp = requests.get(
            'https://api.search.brave.com/res/v1/news/search',
            params={'q': query, 'count': 20, 'freshness': 'pw'},
            headers={'X-Subscription-Token': BRAVE_API_KEY},
            timeout=8,
        )
        if resp.status_code != 200:
            return []
        body = resp.json()
        out = []
        for art in body.get('results', []):
            out.append({
                'title':     (art.get('title') or '')[:300],
                'url':       art.get('url', ''),
                'source':    (art.get('meta_url') or {}).get('hostname', 'Brave'),
                'language':  'en',
                'published': art.get('age', ''),
                'feed_type': 'brave',
            })
        return out
    except Exception:
        return []


def fetch_all_brave(days=7, gdelt_count=0, newsapi_count=0):
    """Brave fires only as fallback when GDELT + NewsAPI are weak."""
    if (gdelt_count + newsapi_count) >= 30:
        return []
    out = []
    for q in ['Chile mining strike', 'Boric Chile politics', 'Mapuche Araucania', 'Chile lithium SQM', 'Chile fishing quota']:
        out.extend(fetch_brave(q, days=days))
        time.sleep(0.5)
    print(f"[Chile Rhetoric] Brave: {len(out)} articles")
    return out


# ============================================
# ARTICLE → ACTOR CLASSIFICATION
# ============================================
import unicodedata


def _fold(text):
    """Lower-case and strip accents, so 'excepción' matches 'excepcion'."""
    return ''.join(c for c in unicodedata.normalize('NFKD', text or '')
                   if not unicodedata.combining(c)).lower()


def _normalize_text(text):
    return _fold(text)


def _article_text(article):
    """Title + description, folded. The SOURCE NAME is deliberately excluded:
    'BioBioChile' in the source field used to satisfy Chile keywords."""
    return _fold(' '.join(str(article.get(k) or '') for k in ('title', 'description', 'snippet')))


_RX_CACHE = {}


def _has_phrase(text, phrase):
    """Whole-word match on folded text: 'kast' no longer matches 'broadcast'.
    Whole words alone cannot tell Codelco's Andina division from Peru's Andina
    news agency -- that is what the Chile-context gate below is for."""
    rx = _RX_CACHE.get(phrase)
    if rx is None:
        rx = re.compile(r'(?<![a-z0-9])' + re.escape(_fold(phrase)) + r'(?![a-z0-9])')
        _RX_CACHE[phrase] = rx
    return bool(rx.search(text))


# ── v1.2.0 GEOGRAPHY GATE ────────────────────────────────────────────────
# Chilean outlets carry world news, and several actors share vocabulary with
# neighbours (Mapuche communities live on both sides of the Andes; 'gabinete'
# is every country's cabinet). An article counts for Chile when:
#   * it names Chile or a Chilean place / institution / company, OR
#   * it comes from a Chilean outlet AND names no other country.
CHILE_CONTEXT = (
    'chile', 'chileno', 'chilena', 'chilenos', 'chilenas', 'la moneda', 'santiago de chile',
    'codelco', 'enami', 'cochilco', 'corfo', 'sqm', 'escondida', 'chuquicamata', 'el teniente',
    'collahuasi', 'los pelambres', 'quebrada blanca', 'salar de atacama', 'antofagasta',
    'atacama', 'tarapaca', 'iquique', 'arica', 'valparaiso', 'vina del mar', 'biobio', 'bio bio',
    'araucania', 'temuco', 'malleco', 'arauco', 'macrozona sur', 'los lagos', 'aysen', 'magallanes',
    'punta arenas', 'carabineros', 'kast', 'boric', 'van klaveren', 'camara de diputados',
    'senado chileno', 'temucuicui', 'llaitul', 'coordinadora arauco malleco', 'sernapesca',
    'subpesca', 'novaandino',
)
CHILEAN_OUTLETS = ('la tercera', 'el mercurio (emol)', 'biobiochile', 'cooperativa', 'emol',
                   'latercera.com', 'biobiochile.cl', 'cooperativa.cl', 'emol.com',
                   'df.cl', 'elmostrador.cl', 'cnnchile.com', 't13.cl', '24horas.cl',
                   'theclinic.cl', 'ciperchile.cl', 'radioagricultura.cl', 'adnradio.cl')
FOREIGN_MARKERS = (
    'argentina', 'argentino', 'milei', 'buenos aires', 'bariloche', 'neuquen',
    'rio negro', 'chubut', 'mendoza', 'peru', 'peruano', 'lima', 'bolivia', 'boliviano', 'la paz',
    'colombia', 'petro', 'venezuela', 'maduro', 'ecuador', 'noboa', 'mexico', 'sheinbaum',
    'brasil', 'brazil', 'lula', 'uruguay', 'paraguay', 'cuba', 'espana', 'spain',
)
# Mapuche items additionally need CHILEAN geography -- the Bariloche fix.
CHILE_SOUTH = ('chile', 'chileno', 'chilena', 'araucania', 'biobio', 'bio bio', 'temuco', 'malleco',
               'arauco', 'macrozona', 'carabineros', 'la moneda', 'kast', 'temucuicui', 'llaitul',
               'coordinadora arauco malleco', 'ercilla', 'collipulli', 'tirua', 'canete', 'lumaco',
               'traiguen', 'victoria', 'angol', 'los alamos', 'curacautin')
ARGENTINE_SOUTH = ('bariloche', 'neuquen', 'rio negro', 'chubut', 'villa mascardi', 'lafken winkul',
                   'cushamen', 'esquel', 'el bolson', 'san martin de los andes', 'argentina',
                   'patagonia argentina', 'milei')


def _is_chile_article(article, text=None):
    text = text if text is not None else _article_text(article)
    if any(_has_phrase(text, t) for t in CHILE_CONTEXT):
        return True
    src = str(article.get('source') or '').lower()
    url = str(article.get('url') or '').lower()
    chilean_outlet = any(o in src or o in url for o in CHILEAN_OUTLETS) or '.cl/' in url
    return chilean_outlet and not any(_has_phrase(text, f) for f in FOREIGN_MARKERS)


def _mapuche_in_chile(text):
    if any(_has_phrase(text, t) for t in ARGENTINE_SOUTH) and not any(_has_phrase(text, t) for t in CHILE_SOUTH):
        return False
    return True


def _classify_article_actor(article, text=None):
    """Match article against actor keywords; return list of matched actors.
    Caller has already applied the Chile-context gate."""
    text = text if text is not None else _article_text(article)
    matches = []
    for actor_id, cfg in ACTORS.items():
        if actor_id == 'mapuche_conflict' and not _mapuche_in_chile(text):
            continue
        for kw in cfg['keywords']:
            if _has_phrase(text, kw):
                matches.append(actor_id)
                break
    return matches


# Routine items that share tripwire words but are not the event.
TRIPWIRE_EXCLUSIONS = {
    # The southern state of exception has been renewed every 30 days since
    # Oct 2021. A renewal is routine; only a new or wider declaration is news.
    # v1.2.0 severities: a strike at Escondida/Codelco is a real economic event
    # (L3, 'high') but not a stability crisis in a stable democracy -- it was 4,
    # which read "Imminent Crisis" on the WHA scale. Same for a new state of
    # exception layered on one that has run since 2021.
    'state_of_exception': ('prorroga', 'prorrogar', 'prorrogo', 'extension', 'extiende', 'renueva',
                           'renovacion', 'extends', 'extended', 'renewal', 'renews', 'vigente'),
    'escondida_strike': ('evita huelga', 'averts strike', 'acuerdo', 'agreement', 'deal reached',
                         'votacion', 'vote on', 'strike vote', 'could strike', 'amenaza'),
    'codelco_strike': ('evita huelga', 'averts strike', 'acuerdo', 'agreement', 'deal reached'),
    # The post of party chair is not the presidency.
    'president_resignation': ('party leader', 'party chair', 'party president', 'party chief', 'party leadership', 'presidencia del partido', 'presidente del partido'),
}


def _check_tripwires(text):
    """Return list of (actor_id, tripwire_id, severity) for any pattern match.
    `text` must already be folded."""
    fired = []
    for actor_id, cfg in ACTORS.items():
        if actor_id == 'mapuche_conflict' and not _mapuche_in_chile(text):
            continue
        for tw in cfg.get('tripwires', []):
            tw_id, severity, patterns = tw
            if any(_has_phrase(text, x) for x in TRIPWIRE_EXCLUSIONS.get(tw_id, ())):
                continue
            for pat in patterns:
                if _has_phrase(text, pat):
                    fired.append((actor_id, tw_id, severity))
                    break
    return fired


def _score_actor_articles(articles_for_actor, actor_id):
    """Compute a simple weighted score for an actor's article batch."""
    if not articles_for_actor:
        return 0.0
    score = 0.0
    seen_urls = set()
    for art in articles_for_actor:
        url = art.get('url', '')
        if url in seen_urls:
            continue
        seen_urls.add(url)
        # Weight by source type
        ft = art.get('feed_type', '')
        if ft == 'rss':
            score += 1.5
        elif ft == 'gdelt':
            score += 1.0
        elif ft == 'newsapi':
            score += 1.2
        elif ft == 'brave':
            score += 1.0
        else:
            score += 1.0
    return round(score, 2)


# ============================================
# CROSS-TRACKER READS
# ============================================
def _read_commodity_pressure_for_chile():
    """Read commodity supply-risk fingerprints for Chile (copper + lithium)
    via WHA-local commodity proxy. 1h-cached. Graceful degrade on error."""
    try:
        url = f"{WHA_BACKEND_SELF_URL}/api/wha/commodity-fingerprint/chile"
        resp = requests.get(url, timeout=5)
        if resp.status_code != 200:
            return {}
        data = resp.json()
        return data.get('fingerprints', {}) or {}
    except Exception as e:
        print(f"[Chile Rhetoric] commodity proxy read error: {str(e)[:120]}")
        return {}


def _read_crosstheater_amplifiers():
    """Read sibling-tracker fingerprints from Asia/ME/Russia trackers.
    These trigger cross-theater amplification when active."""
    amplifiers = {}
    for theatre, key in SIBLING_TRACKER_KEYS.items():
        sibling = _redis_get(key)
        if not sibling:
            continue
        # Generic amplifier extraction — looks for known keys
        if theatre == 'china':
            if sibling.get('china_lac_active') or sibling.get('china_bri_latam'):
                amplifiers['china_lac_active'] = {'active': True, 'level': 'elevated'}
            if sibling.get('china_bri_latam'):
                amplifiers['china_bri_latam'] = {'active': True, 'level': 'elevated'}
        if theatre == 'iran':
            if sibling.get('iran_latam_active') or sibling.get('iran_hezbollah_tba'):
                amplifiers['iran_latam_active'] = {'active': True, 'level': 'elevated'}
            if sibling.get('iran_hezbollah_tba'):
                amplifiers['iran_hezbollah_tba'] = {'active': True, 'level': 'elevated'}
    return amplifiers


def _write_chile_fingerprints(actor_levels, vector_scores, tripwires_global):
    """Write Chile-side fingerprints to Redis for downstream consumers."""
    try:
        china_lvl = actor_levels.get('china_chile', 'low')
        if china_lvl in ('elevated', 'high', 'surge'):
            _redis_set('chile_china_axis_active',
                       {'active': True, 'level': china_lvl,
                        'scanned_at': datetime.now(timezone.utc).isoformat()},
                       ttl_hours=CACHE_TTL_HOURS)

        # v1.2.0: tripwires are dicts (they were indexed as tuples -- t[1] --
        # and crashed here every scan). Only CORROBORATED tripwires arrive.
        ids = [t.get('id') for t in tripwires_global]
        now_iso = datetime.now(timezone.utc).isoformat()
        if 'lithium_nationalization' in ids:
            _redis_set('chile_lithium_disruption',
                       {'active': True, 'tripwires': ['lithium_nationalization'], 'scanned_at': now_iso},
                       ttl_hours=CACHE_TTL_HOURS)
        cu = [i for i in ids if i in ('codelco_strike', 'escondida_strike', 'chuquicamata_disruption')]
        if cu:
            _redis_set('chile_copper_disruption',
                       {'active': True, 'tripwires': cu, 'scanned_at': now_iso},
                       ttl_hours=CACHE_TTL_HOURS)

        cp = [i for i in ids if i in ('impeachment_vote', 'cabinet_minister_ousted', 'major_reform_collapse')]
        if cp:
            _redis_set('chile_constitutional_pressure',
                       {'active': True, 'tripwires': cp, 'scanned_at': now_iso},
                       ttl_hours=CACHE_TTL_HOURS)

        # Fisheries disruption fingerprint (convergence hook -- feeds the
        # fertilizer/food-input convergence read via the feed-protein axis;
        # Humboldt sibling to Peru anchoveta). Dormant until a tripwire fires.
        fish = [i for i in ids if i in ('fishing_quota_cut', 'fishing_law_reform',
                                         'fisheries_collapse', 'salmon_disruption')]
        if fish:
            _redis_set('chile_fishmeal_disruption',
                       {'active': True, 'tripwires': fish,
                        'note': 'Chile Humboldt fisheries -- secondary anchoveta/fishmeal + salmon axis; '
                                'feeds fertilizer/food-input convergence (feed-protein pillar)',
                        'scanned_at': datetime.now(timezone.utc).isoformat()},
                       ttl_hours=CACHE_TTL_HOURS)
    except Exception as e:
        print(f"[Chile Rhetoric] fingerprint write error: {str(e)[:120]}")


# ════════════════════════════════════════════════════════════════════
# SPOKES (v1.2.0) -- spoke:china:chile and spoke:us:chile for
# spoke_wheel_reader. 30h TTL; the reader's 24h gate judges staleness.
# ════════════════════════════════════════════════════════════════════
SPOKE_TTL_HOURS = 30
_SPOKE_LV = {'low': 0, 'normal': 1, 'elevated': 2, 'high': 3, 'surge': 4}


def _write_chile_spokes(actor_summaries, tripwires_global, articles=None):
    written = []
    now_iso = datetime.now(timezone.utc).isoformat()
    for hub, actor, rel, why in (
            ('china', 'china_chile', 'commodity_customer',
             "China is Chile's largest trading partner and buys about half its copper; Tianqi owns about a fifth of SQM."),
            ('us', 'us_chile', 'hemispheric_partner',
             'The Kast government (since Mar 2026) leans toward Washington on security and critical minerals.')):
        if hub == 'us' and articles is not None:      # Dec 24 2026: us_spokes.py (shared)
            try:
                import us_spoke_countries
                if us_spoke_countries.run('chile', articles):
                    written.append(hub)
                    continue
            except Exception as e:
                print(f"[Chile Rhetoric] US spoke fell back to the older read: {str(e)[:80]}")
        a = actor_summaries.get(actor) or {}
        lvl = _SPOKE_LV.get(a.get('level', 'low'), 0)
        n = a.get('article_count', 0)
        corro = [t for t in tripwires_global if t.get('actor') == actor and t.get('grade') == 'corroborated']
        name = 'China' if hub == 'china' else 'US'
        if corro:
            top = f"{name}-Chile: confirmed by 2+ outlets -- {corro[0]['id'].replace('_', ' ')}."
        elif lvl >= 2:
            top = f"{name}-Chile reporting is busier than usual ({n} items)."
        elif n:
            top = f"{name}-Chile: routine coverage ({n} items)."
        else:
            top = f"No {name}-Chile reporting reached the scanners this cycle -- unread, not calm."
        prev = _redis_get(f'spoke:{hub}:chile') or {}
        try:
            p = int(prev.get('level'))
            direction = 'expanding' if lvl > p else ('contracting' if lvl < p else 'holding')
            conf = 'corroborated' if corro else ('reported' if n else 'no_evidence')
        except (TypeError, ValueError):
            direction, conf = 'holding', 'no_evidence'
        if _redis_set(f'spoke:{hub}:chile', {
                'ts': now_iso, 'hub': hub, 'country': 'chile', 'level': lvl,
                'top_signal': top, 'why': why, 'items': n, 'relationship': rel,
                'trajectory': {'direction': direction, 'level': lvl, 'confidence': conf},
                'source': 'rhetoric_tracker_chile v1.2.0'}, ttl_hours=SPOKE_TTL_HOURS):
            written.append(hub)
    print(f"[Chile Rhetoric] Spoke keys written: {written}")
    return written


# ============================================
# MAIN SCAN
# ============================================
# ============================================================
# L5 RESERVATION CONTRACT (v1.0.0 — May 21 2026)
# ============================================================
# Per platform-wide L5 Reservation Contract: L5 "Active Crisis" requires
# an explicit kinetic / humanitarian / economic / diplomatic L5 trigger.
# Chile is a stable democracy; absent crisis-class events (currency collapse,
# armed conflict surge with casualties, mass displacement, diplomatic
# rupture) Chile correctly caps at L4 "Imminent Crisis" ceiling.
#
# AXIS MAPPING: Each ACTORS entry has a 'vector' field. Tripwires of
# severity >= 5 from each vector activate the corresponding L5 axis.
# When the weekend audit adds severity-5 tripwires to ACTORS, the gate
# auto-activates without requiring code changes here.

VECTOR_TO_L5_AXIS = {
    'domestic_stability':  'kinetic',       # Mapuche armed conflict, state-of-emergency events
    'cancilleria':         'diplomatic',    # boundary crises, ICJ filings, PNG events
    'mining_sector':       'economic',      # Las Bambas-scale shutdowns, codelco collapse
    'resource_sector':     'economic',      # commodity collapse, sovereign default
    'us_alignment':        'diplomatic',    # US sanctions, embassy actions
    'china_alignment':     'diplomatic',    # China rupture events
    # New vectors added in weekend audit can append here.
}

WHA_LABEL_VOCAB = {
    0: 'Monitoring',
    1: 'Rhetoric',
    2: 'Warning',
    3: 'Direct Threat',
    4: 'Imminent Crisis',
    5: 'Active Crisis',
}


def _compute_chile_l5_gate(tripwires_global, actor_summaries, vector_scores):
    """
    Per platform L5 Reservation Contract: Chile L5 "Active Crisis" requires
    an explicit axis trigger. Scans fired tripwires for severity >= 5 and
    maps each one's actor->vector->axis to set the corresponding gate flag.

    Today: no Chile tripwires defined at severity 5 — gate returns any=False.
    When tripwires of severity 5 are added in weekend audit, the gate
    auto-activates without further code changes.

    Returns dict: {kinetic, humanitarian, economic, diplomatic, reason, any}
    """
    gate = {
        'kinetic':      False,
        'humanitarian': False,
        'economic':     False,
        'diplomatic':   False,
        'reason':       '',
        'any':          False,
    }
    reasons = []

    # tripwires_global format: list of (actor_id, tw_id, severity) tuples
    for entry in tripwires_global or []:
        if not (isinstance(entry, (list, tuple)) and len(entry) >= 3):
            continue
        actor_id, tw_id, severity = entry[0], entry[1], entry[2]
        try:
            sev_int = int(severity)
        except (TypeError, ValueError):
            continue
        if sev_int < 5:
            continue

        # Look up actor's vector to determine which axis to flag
        actor_cfg = ACTORS.get(actor_id, {})
        vector    = actor_cfg.get('vector', '')
        axis      = VECTOR_TO_L5_AXIS.get(vector)
        if axis and not gate[axis]:
            gate[axis] = True
            reasons.append(f"{axis.title()}: {actor_id}:{tw_id} (sev {sev_int})")

    gate['any']    = any(gate[k] for k in ('kinetic', 'humanitarian', 'economic', 'diplomatic'))
    gate['reason'] = '; '.join(reasons) if reasons else 'No L5 axis trigger fired'
    return gate


VECTOR_PLAIN = {
    'domestic_stability': 'politics and security',
    'resource_sector':    'mining and fisheries',
    'us_alignment':       'US-Chile relations',
    'china_alignment':    'China-Chile relations',
}


def _build_chile_signal_text(theatre_level, theatre_score, vector_levels, actor_summaries, l5_capped=False):
    """Plain short_text + long_text for Chile's theatre signal (v1.2.0)."""
    busy = [VECTOR_PLAIN.get(v, v.replace('_', ' ')) for v, lvl in (vector_levels or {}).items()
            if lvl in ('elevated', 'high', 'surge')]
    hot = [VECTOR_PLAIN.get(v, v.replace('_', ' ')) for v, lvl in (vector_levels or {}).items()
           if lvl in ('high', 'surge')]
    if hot:
        short = 'Chile: confirmed high-impact reporting on ' + ' and '.join(hot[:2])
    elif busy:
        short = 'Chile: busier than usual on ' + ' and '.join(busy[:2]) + ' -- more news, nothing high-impact confirmed'
    else:
        short = 'Chile: quiet -- nothing high-impact confirmed'
    long_parts = []   # Nov 11 2026: was 'Chile reads level N this cycle.' -- it only repeated the chip
    if busy:
        long_parts.append('Reporting is above its usual level on ' + ', '.join(busy) + '.')
    if hot:
        long_parts.append('At least one high-impact event is confirmed by more than one outlet.')
    else:
        long_parts.append('Volume alone never lifts Chile above "elevated"; nothing high-impact is confirmed.')
    if l5_capped:
        long_parts.append('The raw reading reached crisis range without a confirmed crisis event, so it is held one step below.')
    return {'short': short[:230], 'long': ' '.join(long_parts)}


def scan_chile_rhetoric(force=False, days=7):
    """Full scan: fetch → classify → score → tripwires → interpret → cache."""
    if not force:
        cached = load_cache()
        if cached and is_cache_fresh(cached):
            cached['cached'] = True
            return cached

    scan_start = time.time()
    print(f"[Chile Rhetoric] Scan starting (force={force}, days={days})")

    # ── Fetch all signal sources ──
    rss_articles      = fetch_all_rss()
    gdelt_articles    = fetch_all_gdelt(days=days)
    newsapi_articles  = fetch_all_newsapi(days=days)
    brave_articles    = fetch_all_brave(
        days=days,
        gdelt_count=len(gdelt_articles),
        newsapi_count=len(newsapi_articles)
    )
    all_articles = rss_articles + gdelt_articles + newsapi_articles + brave_articles

    # ── v1.2.0: dedupe, drop stale, keep only articles about Chile ──
    _seen, _dedup = set(), []
    for a in all_articles:
        u = a.get('url') or a.get('title')
        if u and u not in _seen:
            _seen.add(u)
            _dedup.append(a)
    all_articles, stale_dropped = drop_stale(_dedup, MAX_ARTICLE_AGE_DAYS)
    all_articles, _voice_items = split_voice(all_articles)      # v1.3.0
    _chile, off_country = [], 0
    for a in all_articles:
        a['_text'] = _article_text(a)
        if _is_chile_article(a, a['_text']):
            a['outlet'] = outlet_of(a)
            _chile.append(a)
        else:
            off_country += 1
    print(f"[Chile Rhetoric] Evidence filters: {stale_dropped} stale, {off_country} not about Chile, "
          f"{len(_chile)} kept")

    # ── Classify articles by actor; collect tripwire hits per (actor, tripwire) ──
    articles_by_actor = {a: [] for a in ACTORS}
    ledgers = {a: TripwireLedger() for a in ACTORS}
    tw_severity = {}
    for art in _chile:
        text = art['_text']
        for actor_id in _classify_article_actor(art, text):
            articles_by_actor[actor_id].append(art)
        _hist = historical(text)
        for actor_id, tw_id, sev in _check_tripwires(text):
            if sev >= 3 and _hist:          # v1.3.0: an anniversary is not an event
                continue
            ledgers[actor_id].add(tw_id, art, text)
            tw_severity[(actor_id, tw_id)] = sev

    # Graded tripwires: corroborated (2+ outlets) / single_source / rumint
    tripwires_global = []
    for actor_id, led in ledgers.items():
        for tw_id in led.ids():
            r = led.result(tw_id)
            if r['grade'] == 'none':
                continue
            sev = tw_severity.get((actor_id, tw_id), 3)
            tripwires_global.append({
                'id':         tw_id,
                'actor':      actor_id,
                'severity':   LEVEL_NAMES[max(0, min(4, sev))],
                'grade':      r['grade'],
                'grade_text': r.get('grade_text', ''),
                'outlets':    r.get('outlets', []),
                'rumint_outlets': r.get('rumint_outlets', []),
                'items':      r.get('items', []),
            })

    # ── Score actors + compute levels ──
    # v1.2.0: volume alone tops out at 'elevated'. Above that needs a
    # corroborated tripwire; one outlet lifts to 'elevated' at most.
    actor_summaries = {}
    for actor_id, cfg in ACTORS.items():
        arts  = articles_by_actor[actor_id]
        score = _score_actor_articles(arts, actor_id)
        volume_level = actor_alert_level(score, cfg['baseline'])
        level = LEVEL_NAMES[min(LEVEL_NAMES.index(volume_level), 2)]
        actor_tripwires = [tw for tw in tripwires_global if tw['actor'] == actor_id]
        for tw in actor_tripwires:
            if tw['grade'] == 'corroborated':
                level = LEVEL_NAMES[max(LEVEL_NAMES.index(level), LEVEL_NAMES.index(tw['severity']))]
            elif tw['grade'] == 'single_source':
                level = LEVEL_NAMES[max(LEVEL_NAMES.index(level), min(2, LEVEL_NAMES.index(tw['severity'])))]
        # Top 8 articles per actor for UI display
        sorted_arts = [{k: v for k, v in a.items() if k != '_text'}
                       for a in sorted(arts, key=lambda a: a.get('feed_type') == 'rss', reverse=True)[:8]]
        actor_summaries[actor_id] = {
            'name':           cfg['name'],
            'flag':           cfg['flag'],
            'icon':           cfg['icon'],
            'role':           cfg['role'],
            'vector':         cfg['vector'],
            'score':          score,
            'baseline':       cfg['baseline'],
            'level':          level,
            'volume_level':   volume_level,
            'article_count':  len(arts),
            'outlet_count':   len({a.get('outlet') for a in arts}),
            'top_articles':   sorted_arts,
            'tripwires':      actor_tripwires,
        }

    # ── Compute vector scores ──
    vector_scores = {}
    vector_levels = {}
    for vec_id, cfg in VECTORS.items():
        member_scores = [actor_summaries[a]['score'] for a in cfg['actors'] if a in actor_summaries]
        member_levels = [actor_summaries[a]['level'] for a in cfg['actors'] if a in actor_summaries]
        vec_score = round(sum(member_scores), 2)
        vec_level = max(member_levels,
                        key=lambda lv: ['low', 'normal', 'elevated', 'high', 'surge'].index(lv),
                        default='low')
        vector_scores[vec_id] = vec_score
        vector_levels[vec_id] = vec_level

    # ── Compute composite Chile pressure score ──
    composite_score = round(sum(vector_scores.values()), 2)
    composite_level = max(
        (actor_summaries[a]['level'] for a in actor_summaries),
        key=lambda lv: ['low', 'normal', 'elevated', 'high', 'surge'].index(lv),
        default='low',
    )

    corroborated_tw = [t for t in tripwires_global if t['grade'] == 'corroborated']

    # ── BLUF compatibility shim ──
    LEVEL_TO_THEATRE_INT = {'low': 0, 'normal': 1, 'elevated': 2, 'high': 3, 'surge': 4}
    raw_theatre_level = LEVEL_TO_THEATRE_INT.get(composite_level, 0)
    theatre_score     = min(100, int(composite_score))

    # ── L5 Reservation Contract (v1.0.0 May 21 2026) ──
    # Compute L5 gate from fired tripwires. If raw_theatre_level >= 5 and no
    # axis fires, cap at L4 "Imminent Crisis" ceiling per platform contract.
    l5_gate     = _compute_chile_l5_gate(tripwires_global, actor_summaries, vector_scores)
    l5_capped   = (raw_theatre_level >= 5 and not l5_gate['any'])
    theatre_level = 4 if l5_capped else raw_theatre_level
    theatre_label = WHA_LABEL_VOCAB.get(theatre_level, 'Monitoring')

    if l5_capped:
        print(f"[Chile Rhetoric] L5 GATE CAPPED: raw={raw_theatre_level}, "
              f"no axis fired → effective L4 ceiling")

    # ── Read commodity pressure + cross-theater amplifiers ──
    commodity_pressure       = _read_commodity_pressure_for_chile()
    crosstheater_amplifiers  = _read_crosstheater_amplifiers()

    # ── Interpret signals (top_signals, executive summary, so what) ──
    if INTERPRETER_AVAILABLE:
        try:
            top_signals = _interp_top_signals(
                actor_summaries, tripwires_global,
                commodity_pressure, crosstheater_amplifiers
            )
            executive_summary = _interp_exec_summary(
                actor_summaries, vector_scores, vector_levels, tripwires_global
            )
            alignment_drift = _interp_alignment_drift(
                actor_summaries, tripwires_global,
                commodity_pressure, crosstheater_amplifiers
            )
            so_what = _interp_so_what(
                actor_summaries, vector_scores, vector_levels,
                tripwires_global, commodity_pressure,
                alignment_drift=alignment_drift
            )
        except Exception as e:
            print(f"[Chile Rhetoric] Interpreter error: {str(e)[:200]}")
            top_signals, executive_summary, so_what = [], '', []
            alignment_drift = None
    else:
        top_signals, executive_summary, so_what = [], '', []
        alignment_drift = None

    # ── L5 Reservation Contract: emit theatre_high signal in top_signals ──
    # This signal carries the composite Chile posture in the canonical schema
    # the WHA BLUF consumes. Without it, Chile's L4 composite never surfaces
    # to the regional card (only actor-specific signals do).
    signal_text = _build_chile_signal_text(
        theatre_level, theatre_score, vector_levels, actor_summaries, l5_capped
    )
    theatre_high_signal = {
        'priority':   {0: 2, 1: 4, 2: 7, 3: 10, 4: 12}.get(theatre_level, 2),
        'category':   'theatre_high',
        'type':       'theatre_read',
        'theatre':    'chile',
        'level':      theatre_level,
        'level_name': LEVEL_NAMES[max(0, min(4, theatre_level))],
        'pressure_type': 'composite',
        'icon':       '🔴' if theatre_level >= 4 else '🟠',
        'color':      '#dc2626' if theatre_level >= 5 else ('#ef4444' if theatre_level == 4 else '#f97316'),
        'short_text': signal_text['short'],
        'long_text':  signal_text['long'],
    }
    # Prepend so it ranks high in priority sort
    if not any(s.get('category') == 'theatre_high' and s.get('theatre') == 'chile' for s in top_signals):
        top_signals = [theatre_high_signal] + list(top_signals)

    # ── Alignment-drift convergence signal (BRI inroad read) -> WHA BLUF / GPI ──
    drift_sig = _interp_drift_signal(alignment_drift) if (INTERPRETER_AVAILABLE and alignment_drift) else None
    if drift_sig and not any(s.get('category') == 'alignment_drift' for s in top_signals):
        top_signals = [drift_sig] + list(top_signals)

    top_indicator = ''
    if INTERPRETER_AVAILABLE and _interp_top_indicator:
        try:
            top_indicator = _interp_top_indicator(actor_summaries, tripwires_global,
                                                  alignment_drift, len(_chile))
        except Exception as e:
            print(f"[Chile Rhetoric] top indicator error: {str(e)[:120]}")

    # ── Write Chile fingerprints + spokes for downstream consumers ──
    actor_levels = {a: s['level'] for a, s in actor_summaries.items()}
    _write_chile_fingerprints(actor_levels, vector_scores, corroborated_tw)
    spokes_written = _write_chile_spokes(actor_summaries, tripwires_global, all_articles)

    scan_time = round(time.time() - scan_start, 1)

    result = {
        'success':                  True,
        'country':                  'chile',
        'composite_score':          composite_score,
        'composite_level':          composite_level,
        'theatre_level':            theatre_level,
        'raw_theatre_level':        raw_theatre_level,           # NEW v1.1.0
        'theatre_score':            theatre_score,
        'theatre_label':            theatre_label,               # NEW v1.1.0
        'source_class':             'absorber',                  # NEW v1.1.0
        'l5_gate':                  l5_gate,                     # NEW v1.1.0
        'l5_capped':                l5_capped,                   # NEW v1.1.0
        'signal_text_short':        signal_text['short'],        # NEW v1.1.0
        'signal_text_long':         signal_text['long'],         # NEW v1.1.0
        'vector_scores':            vector_scores,
        'vector_levels':            vector_levels,
        'actor_summaries':          actor_summaries,
        'tripwires_global':         tripwires_global,
        'commodity_pressure':       commodity_pressure,
        'crosstheater_amplifiers':  crosstheater_amplifiers,
        'top_signals':              top_signals,
        'top_indicator':            top_indicator,
        'bluf':                     top_indicator,
        'evidence_rules': {
            'stale_dropped':     stale_dropped,
            'not_about_chile':   off_country,
            'articles_kept':     len(_chile),
            'corroborated_tripwires': len(corroborated_tw),
            'gate_available':    EVIDENCE_GATE_AVAILABLE,
            'note': ('Only articles about Chile count (Argentine Mapuche stories are filtered out). '
                     'Busier-than-usual reporting tops out at elevated; a high-impact event needs '
                     'two separate outlets to count in full; one outlet reads as approaching; '
                     'rumour and hedged wording do not lift the level.'),
        },
        'spokes_written':           spokes_written,
        'executive_summary':        executive_summary,
        'so_what':                  so_what,
        'alignment_drift':          alignment_drift,
        'total_articles_scanned':   len(_chile),
        'articles_fetched':         len(all_articles) + stale_dropped,
        'rss_count':                len(rss_articles),
        'gdelt_count':              len(gdelt_articles),
        'newsapi_count':            len(newsapi_articles),
        'brave_count':              len(brave_articles),
        'scan_time_seconds':        scan_time,
        'scanned_at':               datetime.now(timezone.utc).isoformat(),
        'last_updated':             datetime.now(timezone.utc).isoformat(),
        'cached':                   False,
        'version':                  '1.3.0',
    }
    _attach_discipline(result, ripples=_RIPPLES.get('chile'), actors=actor_summaries,
                       unasked_question=_UNASKED.get('chile'), voice_items=_voice_items,
                       ripples_as_of=_RIPPLES_AS_OF)

    # Dec 23 2026: the shared level rule (level_gate.py) has the last word on
    # the theatre level, before anything is cached: volume reaches L2; L3
    # needs changing rhetoric or converging threads; L4+ needs two kinds of
    # support. The raw level stays in result['level_gate'].
    try:
        import level_gate
        result = level_gate.apply(result, 'chile',
                                  ladder={k: {'label': v} for k, v in WHA_LABEL_VOCAB.items()}, articles=all_articles)
        theatre_level = result.get('theatre_level', theatre_level)
    except Exception as _lg_err:
        print(f"[Chile Rhetoric] level gate skipped: {str(_lg_err)[:80]}")

    save_cache(result)

    # ── Canonical history snapshot (May 22 2026 reconciled schema) ──
    # Universal fields read by wha_regional_bluf.prose_v2:
    #   theatre_level, theatre_score, scanned_at, red_lines_count
    # Plus Chile-specific vector levels.
    try:
        _redis_lpush_trim(HISTORY_KEY, {
            'theatre_level':       theatre_level,
            'theatre_score':       theatre_score,
            'scanned_at':          result.get('scanned_at') or datetime.now(timezone.utc).isoformat(),
            'red_lines_count':     len(corroborated_tw),
            'domestic_stability':  vector_levels.get('domestic_stability'),
            'resource_sector':     vector_levels.get('resource_sector'),
            'us_alignment':        vector_levels.get('us_alignment'),
            'china_alignment':     vector_levels.get('china_alignment'),
        }, max_len=336)
    except Exception as e:
        print(f"[Chile Rhetoric] History snapshot write failed: {e}")

    print(f"[Chile Rhetoric] ✅ Scan complete: composite={composite_score} ({composite_level}), "
          f"{len(all_articles)} articles, {scan_time}s")
    return result


# ============================================
# BACKGROUND REFRESH
# ============================================
def _background_refresh_loop():
    """Refresh every 12h. 90s warm-up so backend boot completes first."""
    time.sleep(90)
    while True:
        try:
            print("[Chile Rhetoric] Background refresh starting...")
            scan_chile_rhetoric(force=True)
        except Exception as e:
            print(f"[Chile Rhetoric] Background refresh error: {str(e)[:200]}")
        time.sleep(SCAN_INTERVAL_HOURS * 3600)


def _start_background_refresh():
    t = threading.Thread(target=_background_refresh_loop,
                         daemon=True, name='ChileRhetoricBG')
    t.start()
    print("[Chile Rhetoric] ✅ Background refresh worker started (12h cadence)")


# ============================================
# FLASK ENDPOINTS
# ============================================
_FORCE_GAP_SECONDS = 15 * 60
_last_forced = [0.0]
_force_lock = threading.Lock()


def _force_allowed():
    with _force_lock:
        now = time.time()
        if now - _last_forced[0] < _FORCE_GAP_SECONDS:
            return False
        _last_forced[0] = now
        return True


def register_chile_rhetoric_endpoints(app, start_background=True):
    """Register Chile rhetoric endpoints. Call from app.py."""

    @app.route('/api/rhetoric/chile', methods=['GET', 'OPTIONS'])
    def api_chile_rhetoric():
        if request.method == 'OPTIONS':
            return '', 200
        try:
            force = request.args.get('refresh', 'false').lower() in ('true', '1', 'yes')
            if force and not _force_allowed():
                force = False   # v1.2.0: one forced scan per 15 minutes
            data  = scan_chile_rhetoric(force=force)
            return jsonify(data)
        except Exception as e:
            return jsonify({
                'success': False,
                'error':   str(e)[:200],
                'country': 'chile',
            }), 500

    @app.route('/api/rhetoric/chile/debug', methods=['GET'])
    def api_chile_rhetoric_debug():
        cached = load_cache()
        return jsonify({
            'version':                '1.2.0',
            'cache_key':              CACHE_KEY,
            'cache_ttl_hours':        CACHE_TTL_HOURS,
            'scan_interval_hours':    SCAN_INTERVAL_HOURS,
            'actor_count':            len(ACTORS),
            'vector_count':           len(VECTORS),
            'rss_feed_count':         len(RSS_FEEDS),
            'gdelt_query_count_en':   len(GDELT_QUERIES_EN),
            'gdelt_query_count_es':   len(GDELT_QUERIES_ES),
            'newsapi_configured':     bool(NEWSAPI_KEY),
            'brave_configured':       bool(BRAVE_API_KEY),
            'redis_configured':       bool(UPSTASH_REDIS_URL and UPSTASH_REDIS_TOKEN),
            'interpreter_available':  INTERPRETER_AVAILABLE,
            'commodity_proxy_url':    f"{WHA_BACKEND_SELF_URL}/api/wha/commodity-fingerprint/chile",
            'sibling_tracker_keys':   list(SIBLING_TRACKER_KEYS.values()),
            'cache_status': {
                'has_cache':    bool(cached),
                'cache_fresh':  is_cache_fresh(cached) if cached else False,
                'last_scan':    cached.get('scanned_at') if cached else None,
                'composite':    cached.get('composite_score') if cached else None,
                'composite_lv': cached.get('composite_level') if cached else None,
            },
        })

    if start_background:
        _start_background_refresh()

    print("[Chile Rhetoric] ✅ Endpoints registered: /api/rhetoric/chile, /api/rhetoric/chile/debug")


print("[Chile Rhetoric] Module loaded.")
