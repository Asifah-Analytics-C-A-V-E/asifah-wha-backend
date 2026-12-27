"""
rhetoric_tracker_peru.py
=========================================================
Peru Rhetoric Tracker v1.2.0 — Asifah Analytics
Built: May 9, 2026 · v1.1.0 Nov 4, 2026 · v1.2.0 Dec 6, 2026

v1.2.0 (Dec 6 2026) -- the new plumbing (wha_discipline + wha_ripples):
  * VOICE-OF: Russian, Chinese and Iranian state media are listed in
    voice_of_lane, never scored.
  * HISTORY: a story naming 2024 or earlier cannot fire a high/surge trigger.
  * RIPPLES + UNASKED: ripple_map / ripples_lit / unasked_question on the payload.

v1.1.0 (Nov 4 2026) -- WHA Phase 2 refresh: EVIDENCE + PLAIN LANGUAGE
  * Peru was reading far too hot. An actor reached 'surge' purely on article
    VOLUME (Las Bambas: ~12 items in a week = surge, and it is covered
    constantly), and the word 'surge' travelled to the GPI as L5 "Economic
    Rupture". Now:
      - volume alone tops out at 'elevated' ("busier than usual");
      - 'high' / 'surge' come only from a tripwire confirmed by 2+ separate
        outlets (evidence_gate.TripwireLedger); one outlet = 'elevated' and
        flagged as approaching; hedged / social = rumour lane, no lift;
      - items older than 10 days are dropped before scoring (the 2024 Reuters
        story and the MMG homepage were feeding live reads);
      - a state-of-emergency RENEWAL is routine, not a tripwire (Lima has
        rolling crime emergencies).
  * Top signals carry integer levels, pressure_type and `what_it_means`
    (see peru_signal_interpreter 1.1.0), plus a plain top_indicator.
  * Spokes: writes spoke:china:peru (Chancay / BRI) and spoke:us:peru.
  * Force gate: ?refresh=true allows one forced scan per 15 minutes.
  * Facts dated: Keiko Fujimori president since Jul 28 2026 (Boluarte was
    removed Oct 2025; Jeri, then Balcazar served as interim presidents).

Architecture: 8-actor frame, 4-vector analytical lens, multilingual signal
collection (English + Spanish), cross-tracker fingerprint integration.

ACTORS (8 total):
─────────────────────────────────────────────────────────
Domestic:
  1. presidency           — Boluarte / successor administration rhetoric
  2. cancilleria          — Foreign Ministry / MRE statements
  3. ffaa                 — Armed Forces (broken out post-Castillo arrest era)
  4. mining_sector        — CONFIEMP, Antamina, Cerro Verde, Toromocho operators
  5. las_bambas           — Single-mine flashpoint actor (community vs. MMG)
  6. vraem_sendero        — VRAEM region + Sendero Luminoso remnants + narco
External Vectors:
  7. us_peru              — Bilateral relations: embassy, INL, DoD, FTA
                            (USAID dissolved 2025; historical context only)
  8. china_peru           — BRI axis: Chancay megaport (COSCO), FTA, lithium/copper offtake

ANALYTICAL FRAME (4-vector composite score):
  • Domestic Stability Pressure  (presidency + cancilleria + ffaa + las_bambas + vraem_sendero)
  • Resource-Sector Politics     (mining_sector + las_bambas)
  • US Alignment Vector          (us_peru)
  • China Alignment Vector       (china_peru)

CROSS-TRACKER INTEGRATION:
  • READS commodity:copper:peru_supply_risk + commodity:silver:peru_supply_risk
    (from commodity_tracker.py via read_country_supply_risk)
  • READS china_lac_active fingerprint from China rhetoric tracker (if exists)
  • READS Iran rhetoric tracker for Hezbollah/extremist-network signals
    (Tri-Border Area, Quds Force activity in LatAm)
  • WRITES peru_china_axis_active, peru_chancay_pressure, peru_mining_disruption
    fingerprints for downstream consumers (regional BLUF, GPI)

SIGNAL SOURCES:
  • RSS: El Comercio, La República, Gestión, Ojo Público, RPP (native Spanish);
         Reuters Americas, AP Peru (English aggregators)
  • GDELT: English + Spanish queries (~30 distinct queries)
  • NewsAPI: Peru-specific keyword queries (English + Spanish)
  • Brave Search: tertiary fallback when GDELT/NewsAPI return <10 articles

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

import os
import re
import json
import time
import threading
import traceback
from datetime import datetime, timezone, timedelta

import requests

# Optional dependencies — degrade gracefully if missing
try:
    import feedparser
    FEEDPARSER_AVAILABLE = True
except ImportError:
    FEEDPARSER_AVAILABLE = False
    print("[Peru Rhetoric] ⚠️  feedparser unavailable — RSS disabled")

# Cross-tracker commodity fingerprints — read via local WHA proxy.
# Architecture note: rhetoric_tracker_peru lives on the WHA backend, but
# commodity_tracker.py lives on the ME backend. We don't import across
# backends — instead, the WHA backend has commodity_proxy_wha.py which
# caches commodity fingerprints in WHA-local Redis with a 1-hour TTL.
# This tracker calls the WHA-local proxy endpoint (same Flask app —
# resolves over localhost or the public URL with negligible overhead).
WHA_BACKEND_SELF_URL = os.environ.get(
    'WHA_BACKEND_SELF_URL',
    'http://localhost:10000'  # default Render port for in-process calls
)
COMMODITY_FINGERPRINT_AVAILABLE = True  # always — we use HTTP proxy, not import

print("[Peru Rhetoric] Module loading...")


# v1.2.0 (Dec 6 2026): the new plumbing -- foreign state media listed, never scored;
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

# Shared evidence rules (v1.1.0). Fallbacks keep the tracker running if the
# module is missing -- but without the filters, so deploy it.
try:
    from evidence_gate import (TripwireLedger, drop_stale, outlet_of, is_hedged,
                               MAX_ARTICLE_AGE_DAYS)
    EVIDENCE_GATE_AVAILABLE = True
except ImportError:
    print("[Peru Rhetoric] ⚠️  evidence_gate unavailable -- evidence filters OFF")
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
                    'outlets': o, 'rumint_outlets': [], 'items': []}

# Try to import signal interpreter for prose generation
try:
    from peru_signal_interpreter import (
        build_top_signals,
        build_executive_summary,
        build_so_what_factor,
        score_alignment_drift,
        build_alignment_drift_top_signal,
        build_top_indicator,
        MEANINGS as PERU_MEANINGS,
    )
    PERU_INTERPRETER_AVAILABLE = True
    print("[Peru Rhetoric] ✅ Signal interpreter loaded")
except ImportError:
    PERU_INTERPRETER_AVAILABLE = False
    print("[Peru Rhetoric] ⚠️  peru_signal_interpreter unavailable (will ship in shipment 2)")

# ============================================
# CONFIGURATION
# ============================================
UPSTASH_REDIS_URL   = os.environ.get('UPSTASH_REDIS_URL')
UPSTASH_REDIS_TOKEN = os.environ.get('UPSTASH_REDIS_TOKEN')
NEWSAPI_KEY         = os.environ.get('NEWSAPI_KEY')
BRAVE_API_KEY       = os.environ.get('BRAVE_API_KEY')

CACHE_TTL_HOURS                = 12
BACKGROUND_REFRESH_HOURS       = 12
INITIAL_SCAN_DELAY_SECONDS     = 90
CROSSTHEATER_FINGERPRINT_TTL_HOURS = 13   # 12h refresh + 1h buffer

REDIS_KEY_LATEST       = 'rhetoric:peru:latest'
HISTORY_KEY            = 'rhetoric:peru:history'   # canonical snapshot index (May 22 2026 — read by wha_regional_bluf.prose_v2)
REDIS_KEY_FINGERPRINT_AXIS         = 'rhetoric:peru:china_axis_active'
REDIS_KEY_FINGERPRINT_CHANCAY      = 'rhetoric:peru:chancay_pressure'
REDIS_KEY_FINGERPRINT_MINING       = 'rhetoric:peru:mining_disruption'
REDIS_KEY_FINGERPRINT_FISHMEAL     = 'rhetoric:peru:fishmeal_disruption'

GDELT_BASE_URL   = 'https://api.gdeltproject.org/api/v2/doc/doc'
NEWSAPI_BASE_URL = 'https://newsapi.org/v2/everything'
BRAVE_BASE_URL   = 'https://api.search.brave.com/res/v1/news/search'


# ============================================
# ALERT-LEVEL THRESHOLDS (per actor)
# ============================================
# Score → alert level mapping. These are tuned for an 8-actor 4-vector model
# at typical Peru news volume (~50-150 articles/scan). Compare to baseline
# statements_per_week in each actor definition to detect surge conditions.
def actor_alert_level(score, baseline):
    """Map a numeric actor-score to a discrete alert level using the actor's baseline."""
    if score < baseline * 0.5:
        return 'low'
    if score < baseline * 1.0:
        return 'normal'
    if score < baseline * 1.8:
        return 'elevated'
    if score < baseline * 2.8:
        return 'high'
    return 'surge'


# ============================================
# ACTOR DEFINITIONS — 8 actors total
# ============================================
ACTORS = {
    # ════════════════════════════════════════════════════════════
    # DOMESTIC ACTORS (6)
    # ════════════════════════════════════════════════════════════
    'presidency': {
        'name': 'Presidency',
        'flag': '🇵🇪', 'icon': '🏛️',
        'color': '#dc2626',
        'role': 'Executive — President Keiko Fujimori (in office since Jul 28 2026)',
        'description': 'Statements from Casa de Pizarro, presidential cabinet, official spokesperson, presidential guard incidents, electoral-cycle rhetoric',
        'vector': 'domestic_stability',
        'keywords': [
            # English
            'boluarte', 'dina boluarte', 'peru president', 'peruvian president',
            'casa de pizarro', 'palacio de gobierno peru', 'peruvian palace',
            'peru cabinet', 'peruvian cabinet', 'peru prime minister',
            'gustavo adrianzen', 'peru pm', 'peruvian pm',
            'peru impeachment', 'boluarte impeachment', 'vacancia presidencial',
            'peru congress motion', 'peru no confidence',
            # Spanish
            'boluarte declaracion', 'presidenta boluarte', 'boluarte rechaza',
            'dina boluarte declaró', 'casa de pizarro declara',
            'consejo de ministros perú', 'consejo de ministros peru',
            'palacio de gobierno declaró', 'gabinete peruano',
            'vacancia boluarte', 'moción de vacancia', 'impedimento de salida',
            'crisis política perú', 'crisis politica peru',
            # Castillo aftermath references (still active rhetoric anchor)
            'castillo trial', 'pedro castillo', 'castillo arrest',
            'castillo juicio', 'castillo prisión', 'castillo cárcel',
            # Post-election (Jul 2026): governing party + leftist opposition rhetoric
            # (runoff counting machinery retired -- Fujimori declared winner)
            'keiko fujimori', 'fujimori', 'fuerza popular',
            'roberto sanchez', 'sanchez palomino', 'juntos por el peru',
            'president-elect peru', 'presidenta electa', 'fujimori cabinet',
            'gabinete fujimori', 'fujimori inauguration', 'transicion de mando',
            'presidente electo', 'proclamacion jne',
            # v1.1.0: Fujimori in office since Jul 28 2026
            'presidenta fujimori', 'president fujimori', 'fujimori government',
            'gobierno de fujimori', 'fujimori administration', 'premier peru',
            'presidente del consejo de ministros', 'jose jeri', 'josé jerí', 'balcazar',
        ],
        'baseline_statements_per_week': 12,
    },

    'cancilleria': {
        'name': 'Cancillería (MRE)',
        'flag': '🇵🇪', 'icon': '🤝',
        'color': '#0891b2',
        'role': 'Foreign Ministry — diplomatic statements, OAS posture, regional positioning',
        'description': 'Ministerio de Relaciones Exteriores statements, ambassadorial rhetoric, OAS/UN voting, bilateral statements with US/China/Brazil/Chile',
        'vector': 'domestic_stability',
        'keywords': [
            # English
            'peru foreign ministry', 'peruvian foreign ministry', 'cancilleria peru',
            'peru foreign minister', 'peru fm', 'peruvian fm',
            'elmer schialer', 'peru cancilleria',
            'peru oas', 'peru organization of american states',
            'peru un statement', 'peru united nations statement',
            'peru summons ambassador', 'peruvian ambassador summoned',
            'peru-mexico relations', 'peru-chile dispute', 'peru-bolivia',
            'peru-ecuador border', 'peru ecuador',
            'peru pacific alliance', 'pacific alliance peru',
            # Spanish
            'cancillería perú', 'ministro de relaciones exteriores perú',
            'ministerio de relaciones exteriores perú',
            'cancillería declaración', 'cancilleria declara',
            'embajador peruano', 'embajador del perú',
            'oea perú', 'perú onu', 'perú oea declaración',
            'alianza del pacífico perú',
            'perú méxico', 'perú chile', 'perú bolivia', 'perú ecuador',
            'frontera perú ecuador', 'frontera perú chile',
        ],
        'baseline_statements_per_week': 6,
    },

    'ffaa': {
        'name': 'Armed Forces (FFAA)',
        'flag': '🇵🇪', 'icon': '🪖',
        'color': '#7c3aed',
        'role': 'Military — Comando Conjunto, Army, Navy, Air Force institutional rhetoric',
        'description': 'Comando Conjunto FFAA statements, MoD postures, military deployments to mining regions, VRAEM operations, civil-military relations signals',
        'vector': 'domestic_stability',
        'keywords': [
            # English
            'peru armed forces', 'peruvian armed forces', 'peru ffaa',
            'peru military', 'peruvian military', 'peru army',
            'peruvian army', 'peru navy', 'peruvian navy', 'peru air force',
            'peruvian air force',
            'peru defense minister', 'peru defense ministry', 'peru mod',
            'peru joint command', 'comando conjunto peru',
            'peruvian troops deploy', 'peru military deployment',
            'peru state of emergency', 'peruvian state of emergency',
            'peru martial law',
            'peru military mining', 'peruvian troops mining',
            'peru civil-military', 'peru civilian military',
            # Spanish
            'fuerzas armadas perú', 'ffaa perú', 'ejército peruano',
            'comando conjunto fuerzas armadas',
            'marina de guerra perú', 'fuerza aérea perú',
            'ministro de defensa perú', 'ministerio de defensa perú',
            'estado de emergencia perú', 'estado de emergencia',
            'despliegue militar perú', 'tropas perú',
            'jefe del estado mayor conjunto',
        ],
        'baseline_statements_per_week': 5,
    },

    'mining_sector': {
        'name': 'Mining Sector',
        'flag': '🇵🇪', 'icon': '⛏️',
        'color': '#f59e0b',
        'role': 'Industry — CONFIEMP, mining association, major operators',
        'description': 'CONFIEMP statements, Sociedad Nacional de Minería rhetoric, Antamina/Cerro Verde/Toromocho/Yanacocha operator postures, labor strikes, royalty/contract negotiations',
        'vector': 'resource_sector',
        'keywords': [
            # English — sector level
            'peru mining', 'peruvian mining', 'peru mining sector',
            'peruvian mining sector', 'peru copper mine', 'peru silver mine',
            'peru gold mine', 'peru zinc mine',
            'peru mining strike', 'peruvian mining strike', 'peru mining shutdown',
            'peru mining suspended', 'peru mining royalty',
            'snmpe peru', 'sociedad nacional de mineria peru',
            'mineria peru protest', 'peru mineria',
            # Major operators (English)
            'antamina', 'cerro verde', 'toromocho', 'yanacocha',
            'cuajone', 'toquepala', 'tia maria', 'conga peru',
            'southern copper peru', 'freeport peru', 'newmont peru',
            'glencore peru', 'mmg peru', 'minera chinalco peru',
            'shougang peru', 'jinzhao mining peru',
            # Labor / strike specific
            'peru miners strike', 'peruvian miners strike',
            'peru mining union', 'peruvian mining union',
            # Spanish
            'minería peruana', 'sector minero peruano',
            'huelga minera perú', 'paro minero perú',
            'sindicato minero perú', 'sindicato de mineros',
            'snmpe declaración', 'snmpe peru',
            'cobre peruano', 'plata peruana', 'oro peruano',
            'antamina huelga', 'cerro verde paralización',
            'tía maría protesta', 'proyecto tía maría',
            'consulta previa minería', 'minería ilegal perú',
        ],
        'baseline_statements_per_week': 10,
    },

    'las_bambas': {
        'name': 'Las Bambas — Single-Mine Flashpoint',
        'flag': '🇵🇪', 'icon': '🔥',
        'color': '#ef4444',
        'role': 'Apurímac copper-corridor conflict — community vs. MMG operator',
        'description': 'Las Bambas (MMG) blockades, community protests, Cotabambas/Chumbivilcas/Espinar/Apurímac corridor disruptions, indigenous-consultation disputes, transport-route blockades — single-actor breakout because Las Bambas alone affects ~2% global copper supply',
        'vector': 'resource_sector',
        'keywords': [
            # English
            'las bambas', 'las bambas mine', 'mmg las bambas',
            'apurimac mine', 'apurimac mining', 'cotabambas',
            'chumbivilcas', 'espinar peru', 'fuerabamba',
            'las bambas blockade', 'las bambas protest',
            'las bambas closure', 'las bambas suspended',
            'las bambas community', 'las bambas dialogue',
            'las bambas corridor', 'apurimac corridor',
            'mmg peru protest', 'minera las bambas',
            # Spanish — community / blockade language
            'las bambas bloqueo', 'las bambas paralización',
            'las bambas cierre', 'las bambas suspende',
            'las bambas comunidad', 'comunidades fuerabamba',
            'corredor minero apurímac', 'corredor minero del sur',
            'minera las bambas', 'protesta las bambas',
            'cotabambas protesta', 'chumbivilcas protesta',
            'espinar conflicto', 'espinar protesta',
            'consulta previa las bambas', 'comuneros las bambas',
            'diálogo las bambas', 'mesa diálogo las bambas',
            'huelga indefinida las bambas',
        ],
        'baseline_statements_per_week': 4,
    },

    'vraem_sendero': {
        'name': 'VRAEM / Sendero Remnants',
        'flag': '🇵🇪', 'icon': '⚠️',
        'color': '#991b1b',
        'role': 'Insurgency + narco — VRAEM region, Sendero Luminoso remnants, drug trafficking',
        'description': 'VRAEM (Valle de los Ríos Apurímac, Ene y Mantaro) operations, Sendero Luminoso remnants under Comrade José/Comrade Olga, narco-trafficking interdiction, military-police operations, extremist-network monitoring (Hezbollah Tri-Border, Iran proxies)',
        'vector': 'domestic_stability',
        'keywords': [
            # English
            'vraem', 'vraem peru', 'vraem operation',
            'sendero luminoso', 'shining path', 'shining path peru',
            'sendero remnants', 'comrade jose', 'comrade olga',
            'comrade artemio', 'sendero attack',
            'peru narco', 'peruvian narco', 'peru cocaine',
            'peru drug trafficking', 'peruvian drug trafficking',
            'peru cartels', 'peruvian cartels',
            'peru counter-narcotics', 'peru counter narcotics',
            'devida peru', 'peru drug enforcement',
            # Cross-vector: extremist networks in LatAm — should be quiet for Peru but
            # tripwire stays active (architecture decision: better quiet+watching than absent)
            'hezbollah peru', 'hizballah peru', 'iran peru proxy',
            'tri-border area', 'tri border area', 'tba latam',
            'iranian operative latam', 'quds force latam',
            # Spanish
            'vraem operación', 'vraem perú',
            'sendero luminoso perú', 'remanentes sendero luminoso',
            'narcoterrorismo perú', 'narcotráfico perú',
            'cocaína perú', 'cocaine perú', 'incautación cocaína perú',
            'devida perú', 'devida peru declaración',
            'frente policial vraem', 'comando especial vraem',
            'camarada josé', 'camarada olga',
        ],
        'baseline_statements_per_week': 6,
    },

    # ════════════════════════════════════════════════════════════
    # EXTERNAL VECTORS (2)
    # ════════════════════════════════════════════════════════════
    'us_peru': {
        'name': 'US-Peru Bilateral',
        'flag': '🇺🇸', 'icon': '🤝',
        'color': '#3b82f6',
        'role': 'United States bilateral relations — embassy, INL, DoD, FTA',
        'description': "Embassy Lima statements, INL drug-enforcement cooperation, DoD/SOUTHCOM military cooperation, US-Peru FTA dynamics, security assistance. NOTE: USAID was dissolved in 2025 — historical context only, no current implications.",
        'vector': 'us_alignment',
        'keywords': [
            # Embassy / State Department / White House
            'us embassy peru', 'us embassy lima', 'embassy lima',
            'us-peru', 'us peru', 'usa peru', 'united states peru',
            'us ambassador peru', 'us ambassador lima', 'kenna keisling',
            'state department peru', 'state dept peru', 'us state department peru',
            'white house peru', 'biden peru', 'trump peru',
            # Drug enforcement (INL — successor to USAID counter-narco programs)
            'us inl peru', 'inl peru', 'bureau international narcotics peru',
            'us drug enforcement peru', 'dea peru', 'us-peru counter narcotics',
            # DoD / SOUTHCOM
            'southcom peru', 'us southern command peru',
            'us military peru', 'us troops peru', 'us-peru military',
            'us-peru defense', 'us-peru security cooperation',
            # FTA
            'us-peru fta', 'us-peru free trade', 'us peru trade',
            'us-peru tpa', 'peru trade promotion agreement',
            # Spanish
            'embajada eeuu perú', 'embajada estados unidos perú',
            'embajador estadounidense perú', 'eeuu perú',
            'estados unidos perú', 'tratado libre comercio perú estados unidos',
            'cooperación militar eeuu perú', 'asistencia militar eeuu perú',
            # USAID — historical reference only (program dissolved 2025)
            # Listed as keywords to detect rhetoric ABOUT the dissolution / legacy programs,
            # NOT to imply current activity
            'usaid peru historical', 'usaid peru legacy', 'former usaid peru',
            # NEW (Jun 2026) -- US counter-pressure / China-displacement contest layer
            'monroe doctrine', 'doctrina monroe', 'updated monroe doctrine',
            'better partner', 'better trade partner',
            'limit china', 'select committee', 'house select committee',
            'us pressure peru', 'eeuu presiona perú', 'us warns peru',
            'eeuu advierte perú', 'pushes back against chinese',
            'china dual use concern', 'chancay concern', 'pulling latin america',
        ],
        'baseline_statements_per_week': 5,
    },

    'fisheries_sector': {
        'name': 'Fisheries Sector \u2014 Anchoveta Quota',
        'flag': '\U0001F1F5\U0001F1EA', 'icon': '\U0001F41F',
        'color': '#0891b2',
        'role': 'Anchoveta quota politics \u2014 IMARPE / PRODUCE / industrial fleet vs. artisanal; the world\'s largest single-species fishery',
        'description': 'Peru is the world\'s largest fishmeal exporter; the anchoveta (Humboldt Current) is the planet\'s biggest single-species fishery and a top global input to aquaculture + animal feed. Quota-season politics are a genuine flashpoint: IMARPE biomass surveys, PRODUCE ministry quota-setting, industrial-fleet vs. artisanal disputes, season cancellations (as in 2023), El Ni\u00f1o warm-water anomalies, fishing-fleet protests. FOOD-SECURITY axis (distinct from mining) \u2014 feeds the fertilizer/food-input convergence (feed-protein pillar) as the Humboldt sibling to Chile. This is the trackable core of the viral \'guano collapse\' narrative: the real signal is the quota, not the birds.',
        'vector': 'resource_sector',
        'keywords': [
            'peru anchoveta', 'anchoveta quota', 'peru fishing quota',
            'peru fishing season', 'imarpe', 'produce peru fishing',
            'peru fishmeal', 'peruvian fishmeal', 'peru fishing ban',
            'peru fishing suspended', 'anchoveta biomass', 'anchoveta season',
            'peru fishing exports', 'humboldt current anchoveta',
            'peru fisheries collapse', 'peru overfishing',
            'peru fishing fleet', 'peruvian fishing fleet',
            'industrial fishing peru', 'artisanal fishing peru',
            'peru fishermen protest', 'sni pesca',
            'anchoveta per\u00fa', 'cuota anchoveta', 'cuota de pesca per\u00fa',
            'temporada de pesca per\u00fa', 'imarpe anchoveta', 'ministerio de la producci\u00f3n',
            'produce per\u00fa pesca', 'harina de pescado per\u00fa', 'harina de pescado',
            'veda anchoveta', 'veda pesquera per\u00fa', 'biomasa anchoveta',
            'pesca industrial per\u00fa', 'pesca artesanal per\u00fa',
            'colapso pesquero per\u00fa', 'sobrepesca per\u00fa',
            'flota pesquera per\u00fa', 'pescadores per\u00fa protesta',
            'sociedad nacional de pesquer\u00eda', 'snp per\u00fa',
            'el ni\u00f1o pesca per\u00fa', 'el ni\u00f1o anchoveta',
        ],
        'baseline_statements_per_week': 6,
    },

    'china_peru': {
        'name': 'China-Peru / Belt and Road',
        'flag': '🇨🇳', 'icon': '🚢',
        'color': '#dc2626',
        'role': 'China bilateral relations + Belt and Road — Chancay megaport, FTA, lithium/copper offtake',
        'description': 'Chancay megaport (COSCO 60% stake, opened Nov 2024), Belt and Road infrastructure, Lima-Beijing FTA upgrades, COSCO/Huawei activity, Chinese mining-sector investment (Chinalco/Shougang/Jinzhao), copper+silver offtake politics, Xi-Boluarte / Xi-successor diplomacy',
        'vector': 'china_alignment',
        'keywords': [
            # Chancay megaport — central BRI flashpoint
            'chancay port', 'chancay megaport', 'puerto chancay',
            'chancay terminal', 'cosco chancay', 'cosco shipping peru',
            'chancay opening', 'chancay inauguration',
            'megapuerto chancay', 'chancay multipurpose',
            # General China-Peru
            'china peru', 'china-peru', 'beijing peru', 'beijing lima',
            'china ambassador peru', 'china embassy peru',
            'xi jinping peru', 'xi peru', 'xi boluarte',
            'china peru fta', 'china-peru fta', 'china peru free trade',
            'china peru trade agreement', 'china peru cooperation',
            # Belt and Road — explicit
            'belt and road peru', 'bri peru', 'belt road peru',
            'silk road peru', 'one belt one road peru',
            # Chinese mining investment in Peru
            'chinalco peru', 'shougang peru', 'jinzhao mining peru',
            'minera chinalco', 'mmg peru china', 'china las bambas',
            'china mining peru', 'chinese investment peru',
            'huawei peru', 'zte peru',
            # Spanish
            'china perú', 'beijing perú', 'embajada china perú',
            'embajador chino perú', 'puerto de chancay',
            'cosco perú', 'inversión china perú',
            'tlc china perú', 'tratado libre comercio china perú',
            'ruta de la seda perú', 'franja y la ruta perú',
            'iniciativa franja y ruta perú', 'cooperación china perú',
            'chinalco perú', 'shougang perú', 'jinzhao mineria perú',
            'huawei perú declaración',
            # NEW (Jun 2026) -- Diplomatic anti-US alignment layer
            'sovereign right', 'derecho soberano', 'elegir socios',
            'multipolar', 'injerencia estadounidense', 'china lashes out',
            'china better partner', 'mejor socio china',
            # NEW -- Security-cooperation / dual-use (Chancay naval concern) rung
            'chancay naval', 'pla navy chancay', 'chancay military',
            'chancay dual use', 'china police peru', 'cooperación policial china',
            'ciudad segura china', 'safe city peru',
            # NEW -- Economic-capture depth (structural lock-in)
            'largest trading partner', 'mayor socio comercial',
            'copper offtake china', 'silver offtake china',
        ],
        'baseline_statements_per_week': 6,
    },
}

# Helper sets for downstream classification logic
DOMESTIC_ACTORS = ['presidency', 'cancilleria', 'ffaa', 'mining_sector', 'las_bambas', 'fisheries_sector', 'vraem_sendero']
EXTERNAL_ACTORS = ['us_peru', 'china_peru']
RESOURCE_ACTORS = ['mining_sector', 'las_bambas', 'fisheries_sector']
ALIGNMENT_ACTORS = {'us_peru': 'us_alignment', 'china_peru': 'china_alignment'}

# Vector groupings for the 4-vector composite score
VECTOR_GROUPS = {
    'domestic_stability':  ['presidency', 'cancilleria', 'ffaa', 'las_bambas', 'vraem_sendero'],
    'resource_sector':     ['mining_sector', 'las_bambas'],
    'us_alignment':        ['us_peru'],
    'china_alignment':     ['china_peru'],
}


# ============================================
# TRIPWIRES — high-severity events that escalate alert level regardless of volume
# ============================================
TRIPWIRES = {
    'state_of_emergency': {
        'patterns': [
            'state of emergency peru', 'state of emergency in peru',
            'state of emergency declared peru', 'peru state of emergency',
            'estado de emergencia perú', 'estado de emergencia peru',
            'estado de emergencia en perú', 'estado de emergencia en peru',
            'martial law peru', 'curfew peru', 'toque de queda perú',
        ],
        'severity': 'surge',
        'description': 'Peru state of emergency declared — domestic stability rupture',
    },
    'anchoveta_season_cancelled': {
        'patterns': [
            'peru cancels fishing season', 'anchoveta season cancelled',
            'peru suspends anchoveta', 'imarpe recommends no fishing',
            'temporada anchoveta cancelada', 'suspende temporada anchoveta',
            'veda total anchoveta', 'per\u00fa cancela temporada pesca',
        ],
        'severity': 'high',
        'description': 'Anchoveta season cancellation -- global fishmeal-price event + Peru food/feed shock (2023 precedent)',
    },
    'fishing_quota_slashed': {
        'patterns': [
            'anchoveta quota cut', 'peru slashes fishing quota',
            'reduced anchoveta quota', 'cuota anchoveta reducida',
            'recorte cuota anchoveta', 'produce reduce cuota',
        ],
        'severity': 'elevated',
        'description': 'Anchoveta quota reduction -- fishmeal supply tightening + fleet political friction',
    },
    'fishing_fleet_protest': {
        'patterns': [
            'peru fishermen protest', 'peru fishing strike',
            'pescadores per\u00fa protesta', 'paro pescadores per\u00fa',
            'huelga pesquera per\u00fa', 'protesta flota pesquera',
        ],
        'severity': 'elevated',
        'description': 'Fishing-fleet protest / strike -- quota-politics flashpoint (industrial vs. artisanal)',
    },
    'las_bambas_full_closure': {
        'patterns': [
            'las bambas suspended operations', 'las bambas full closure',
            'las bambas indefinite shutdown', 'las bambas paralización indefinida',
            'las bambas cierre indefinido', 'las bambas operaciones suspendidas',
            # v1.1.0: how wires actually phrase it
            'las bambas suspends operations', 'las bambas halts operations',
            'las bambas halts production', 'las bambas suspends production',
            'las bambas suspende operaciones', 'las bambas paraliza operaciones',
        ],
        'severity': 'surge',
        'description': 'Las Bambas full operational closure — global copper supply impact',
    },
    'chancay_disruption': {
        'patterns': [
            'chancay closed', 'chancay shutdown', 'chancay disruption',
            'chancay strike', 'chancay incident', 'chancay accident',
            'puerto chancay cerrado', 'huelga chancay',
        ],
        'severity': 'high',
        'description': 'Chancay megaport disruption — BRI signal + Pacific trade flow risk',
    },
    'presidential_vacancy': {
        'patterns': [
            # v1.1.0: current office-holder + generic removal language
            'vacancia presidencial aprobada', 'moción de vacancia aprobada',
            'congress removes president peru', 'peru congress ousts president',
            'fujimori removed', 'fujimori resigns', 'fujimori renuncia',
        ],
        # Dec 27 2026, the ripple sets the level (leader_exit.py): Congress has removed several
        # presidents, and markets hardly moved. A lawful exit is L2, and a motion alone is L1.
        'severity': 'elevated',
        'description': 'The president resigns or is removed — a lawful handover of power',
    },
    'vacancy_motion': {
        'patterns': ['fujimori impeachment vote', 'vacancia fujimori', 'moción de vacancia contra fujimori'],
        'severity': 'normal',
        'description': 'A motion to remove the president — not a removal',
    },
    'ffaa_intervention': {
        'patterns': [
            'military takes power peru', 'coup peru', 'golpe perú',
            'fuerzas armadas asumen poder', 'autogolpe peru',
            'self-coup peru',
        ],
        'severity': 'surge',
        'description': 'Military intervention / coup — institutional rupture',
    },
    'mass_casualty_protest': {
        'patterns': [
            'peru protesters killed', 'peruvian protesters killed',
            'manifestantes muertos perú', 'protestas mortales perú',
            'massacre peru', 'masacre perú',
        ],
        'severity': 'high',
        'description': 'Mass-casualty protest event — domestic stability rupture',
    },
    'sendero_attack': {
        'patterns': [
            'sendero luminoso attack', 'shining path attack',
            'ataque sendero luminoso', 'emboscada sendero',
            'narco-terror attack peru',
        ],
        'severity': 'high',
        'description': 'Sendero / narco-insurgent attack — security perimeter event',
    },
    'extremist_network_signal': {
        'patterns': [
            'hezbollah peru', 'hizballah peru', 'iran cell peru',
            'tri-border arrest peru', 'iranian operative peru',
            'quds force peru',
        ],
        'severity': 'high',
        'description': 'External extremist-network signal in Peru territory — quiet tripwire (architecture: tripwires stay active even when expected silent)',
    },
}


# ============================================
# RSS FEEDS — Spanish + English Peru sources
# ============================================
RSS_FEEDS = {
    'el_comercio': {
        'name': 'El Comercio',
        'url': 'https://elcomercio.pe/feed/',
        'language': 'es',
        'weight': 1.0,
    },
    'la_republica': {
        'name': 'La República',
        'url': 'https://larepublica.pe/feed/',
        'language': 'es',
        'weight': 1.0,
    },
    'gestion': {
        'name': 'Gestión',
        'url': 'https://gestion.pe/arcio/rss/',
        'language': 'es',
        'weight': 1.0,
    },
    'rpp': {
        'name': 'RPP',
        'url': 'https://rpp.pe/feed',
        'language': 'es',
        'weight': 0.95,
    },
    'ojo_publico': {
        'name': 'Ojo Público',
        'url': 'https://ojo-publico.com/rss.xml',
        'language': 'es',
        'weight': 0.95,
    },
    'reuters_americas': {
        'name': 'Reuters Americas',
        'url': 'https://feeds.reuters.com/Reuters/worldNews',
        'language': 'en',
        'weight': 0.85,  # general — Peru filtering happens at keyword stage
    },
}


# ============================================
# GDELT QUERIES — English + Spanish, ~30 distinct queries
# ============================================
GDELT_QUERIES_EN = [
    # Presidency / political
    '"Peru" AND ("Boluarte" OR "Castillo" OR "presidential")',
    '"Peru" AND ("impeachment" OR "vacancia" OR "no-confidence")',
    '"Peru" AND ("mining protest" OR "Fujimori" OR "social conflict")',
    # Cancillería / foreign policy
    '"Peru" AND ("foreign ministry" OR "cancilleria" OR "OAS")',
    # FFAA / military
    '"Peru" AND ("armed forces" OR "military" OR "state of emergency")',
    # Mining sector
    '"Peru" AND ("mining" OR "miner" OR "copper" OR "silver")',
    '"Peru" AND ("Antamina" OR "Cerro Verde" OR "Toromocho" OR "Yanacocha")',
    # Fisheries — anchoveta quota (food-security / feed-protein axis)
    '"Peru" AND ("anchoveta" OR "fishing quota" OR "fishmeal" OR "IMARPE")',
    # Las Bambas — single-mine flashpoint
    '"Las Bambas" OR "MMG Peru"',
    '"Apurimac" AND ("blockade" OR "protest" OR "mining")',
    # VRAEM / narco
    '"Peru" AND ("VRAEM" OR "Sendero Luminoso" OR "Shining Path")',
    '"Peru" AND ("narco" OR "drug trafficking" OR "cocaine")',
    # US-Peru
    '"US" AND "Peru" AND ("ambassador" OR "embassy" OR "FTA" OR "trade")',
    '"Peru" AND ("SOUTHCOM" OR "INL" OR "DEA")',
    # China-Peru / BRI
    '"Chancay" AND ("port" OR "megaport" OR "COSCO")',
    '"China" AND "Peru" AND ("Xi" OR "Belt and Road" OR "BRI")',
    '"Peru" AND ("Chinalco" OR "Shougang" OR "Jinzhao")',
]

GDELT_QUERIES_ES = [
    # Presidency / political
    '"Boluarte" AND ("Perú" OR "Peru")',
    '"vacancia presidencial" OR "moción de vacancia"',
    '"elecciones generales 2026" AND ("Perú" OR "Peru")',
    # Cancillería
    '"cancillería" AND ("Perú" OR "Peru")',
    # FFAA
    '"fuerzas armadas" AND ("Perú" OR "Peru")',
    '"estado de emergencia" AND ("Perú" OR "Peru")',
    # Mining
    '"minería peruana" OR "huelga minera"',
    '"Antamina" OR "Cerro Verde" OR "Toromocho" OR "Yanacocha"',
    # Pesca — anchoveta / cuota (eje seguridad alimentaria)
    '"anchoveta" AND ("Perú" OR "Peru" OR "cuota" OR "IMARPE")',
    # Las Bambas
    '"Las Bambas" AND ("bloqueo" OR "paralización")',
    '"Apurímac" AND ("conflicto" OR "minería")',
    # VRAEM
    '"VRAEM" OR "Sendero Luminoso"',
    '"narcotráfico" AND ("Perú" OR "Peru")',
    # US-Peru
    '"Estados Unidos" AND "Perú" AND ("embajador" OR "embajada" OR "TLC")',
    # China-Peru
    '"Chancay" AND ("puerto" OR "COSCO")',
    '"China" AND "Perú" AND ("Xi" OR "TLC" OR "ruta de la seda")',
]


# ============================================
# CACHE / REDIS HELPERS
# ============================================
CACHE_FILE = '/tmp/peru_rhetoric_cache.json'
_background_scan_running = False
_background_scan_lock = threading.Lock()
_last_scan_started_at = None


def _redis_get(key):
    """Read a JSON value from Upstash Redis. Returns None if unavailable / missing."""
    if not UPSTASH_REDIS_URL or not UPSTASH_REDIS_TOKEN:
        return None
    try:
        resp = requests.get(
            f"{UPSTASH_REDIS_URL}/get/{key}",
            headers={"Authorization": f"Bearer {UPSTASH_REDIS_TOKEN}"},
            timeout=8
        )
        if resp.status_code != 200:
            return None
        body = resp.json()
        raw = body.get('result')
        if not raw:
            return None
        return json.loads(raw)
    except Exception as e:
        print(f"[Peru Rhetoric] Redis GET error ({key}): {str(e)[:120]}")
        return None


def _redis_set(key, value, ttl_hours=CACHE_TTL_HOURS):
    """Write a JSON value to Upstash Redis with TTL. Returns True on success."""
    if not UPSTASH_REDIS_URL or not UPSTASH_REDIS_TOKEN:
        return False
    try:
        ttl_seconds = int(ttl_hours * 3600)
        url = f"{UPSTASH_REDIS_URL}/setex/{key}/{ttl_seconds}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {UPSTASH_REDIS_TOKEN}"},
            data=json.dumps(value, default=str),
            timeout=8
        )
        return resp.status_code == 200
    except Exception as e:
        print(f"[Peru Rhetoric] Redis SET error ({key}): {str(e)[:120]}")
        return False


def load_cache():
    """Try Redis first, fallback to /tmp file."""
    cached = _redis_get(REDIS_KEY_LATEST)
    if cached:
        return cached
    try:
        with open(CACHE_FILE, 'r') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def _redis_lpush_trim(key, value, max_len=336):
    """LPUSH + LTRIM to keep rolling history (336 = 14 days × 24 hourly entries).
    Canonical helper added May 22 2026 — mirrors Cuba pattern, read by wha_regional_bluf.prose_v2.
    Uses same direct-key style as _redis_set (Upstash accepts colons in keys without encoding)."""
    if not UPSTASH_REDIS_URL or not UPSTASH_REDIS_TOKEN:
        return False
    try:
        # LPUSH the new entry
        resp = requests.post(
            f"{UPSTASH_REDIS_URL}/lpush/{key}",
            headers={"Authorization": f"Bearer {UPSTASH_REDIS_TOKEN}"},
            data=json.dumps(value, default=str),
            timeout=8,
        )
        if resp.status_code != 200:
            return False
        # LTRIM to bound buffer length
        requests.post(
            f"{UPSTASH_REDIS_URL}/ltrim/{key}/0/{max_len - 1}",
            headers={"Authorization": f"Bearer {UPSTASH_REDIS_TOKEN}"},
            timeout=8,
        )
        return True
    except Exception as e:
        print(f"[Peru Rhetoric] Redis LPUSH error ({key}): {str(e)[:120]}")
        return False


def save_cache(data):
    """Save to Redis + /tmp fallback."""
    data['cached_at'] = datetime.now(timezone.utc).isoformat()
    if _redis_set(REDIS_KEY_LATEST, data, ttl_hours=CACHE_TTL_HOURS):
        print("[Peru Rhetoric] ✅ Saved to Redis")
    try:
        with open(CACHE_FILE, 'w') as f:
            json.dump(data, f, indent=2, default=str)
    except Exception as e:
        print(f"[Peru Rhetoric] /tmp save error: {e}")


def is_cache_fresh(data):
    """Check if cache is younger than CACHE_TTL_HOURS."""
    if not data or 'cached_at' not in data:
        return False
    try:
        cached_at = datetime.fromisoformat(data['cached_at'])
        age = datetime.now(timezone.utc) - cached_at
        return age.total_seconds() < (CACHE_TTL_HOURS * 3600)
    except Exception:
        return False


# ============================================
# DATA FETCHERS — RSS / GDELT / NewsAPI / Brave
# ============================================
def fetch_rss_articles(feed_id, feed_config, max_articles=30):
    """Fetch + parse a single RSS feed."""
    if not FEEDPARSER_AVAILABLE:
        return []
    articles = []
    try:
        feed = feedparser.parse(feed_config['url'])
        for entry in feed.entries[:max_articles]:
            articles.append({
                'title':       entry.get('title', ''),
                'description': entry.get('summary', '') or entry.get('description', ''),
                'url':         entry.get('link', ''),
                'published':   entry.get('published', ''),
                'source':      feed_config['name'],
                'feed_id':     feed_id,
                'feed_type':   'rss',
                'language':    feed_config.get('language', 'en'),
                'feed_weight': feed_config.get('weight', 1.0),
            })
    except Exception as e:
        print(f"[Peru Rhetoric] RSS fetch error ({feed_id}): {str(e)[:120]}")
    return articles


def fetch_all_rss():
    all_articles = []
    for feed_id, feed_config in RSS_FEEDS.items():
        articles = fetch_rss_articles(feed_id, feed_config)
        if articles:
            print(f"[Peru Rhetoric] RSS {feed_id}: {len(articles)} articles")
        all_articles.extend(articles)
    return all_articles


# Shared GDELT gateway (Jul 23 2026) -- one paced, serialised path to GDELT for
# every tracker on this backend. A live scan showed seven WHA trackers calling
# api.gdeltproject.org concurrently from one process; GDELT throttled and every
# caller timed out, contributing ZERO articles backend-wide.
try:
    from gdelt_gateway import gdelt_fetch as _gw_fetch
    _GDELT_GATEWAY = True
except ImportError:
    print("[Peru Rhetoric] gdelt_gateway not available -- using direct GDELT calls")
    _GDELT_GATEWAY = False

def fetch_gdelt_query(query, language='eng', days=7, max_articles=50):
    """Fetch a single GDELT query -- routed through the shared gateway.

    Peru embeds sourcelang INSIDE the query string rather than passing it as a
    parameter, so the gateway is handed the composed query and language='eng'
    to stop it adding a second, conflicting sourcelang param.
    """
    if _GDELT_GATEWAY:
        raw = _gw_fetch(f'{query} sourcelang:{language}', language='eng',
                        timespan=f'{days}d', maxrecords=max_articles,
                        label=f'peru/{language}')
        return [{
            'title':       a.get('title', ''),
            'description': '',
            'url':         a.get('url', ''),
            'published':   a.get('published', ''),
            'source':      a.get('source') or 'GDELT',
            'feed_id':     'gdelt',
            'feed_type':   'gdelt',
            'language':    'es' if language == 'spa' else 'en',
            'feed_weight': 0.85,
        } for a in raw]

    params = {
        'query':       f'{query} sourcelang:{language}',
        'mode':        'artlist',
        'maxrecords':  max_articles,
        'format':      'json',
        'timespan':    f'{days}d',
    }
    try:
        resp = requests.get(GDELT_BASE_URL, params=params, timeout=(5, 12))
        if resp.status_code == 429:
            return []  # rate limited — bail silently
        if resp.status_code != 200:
            return []
        data = resp.json()
        articles = []
        for item in data.get('articles', []):
            articles.append({
                'title':       item.get('title', ''),
                'description': '',
                'url':         item.get('url', ''),
                'published':   item.get('seendate', ''),
                'source':      item.get('domain', 'GDELT'),
                'feed_id':     'gdelt',
                'feed_type':   'gdelt',
                'language':    'es' if language == 'spa' else 'en',
                'feed_weight': 0.85,
            })
        return articles
    except Exception:
        return []


def fetch_all_gdelt(days=7):
    all_articles = []
    for q in GDELT_QUERIES_EN:
        all_articles.extend(fetch_gdelt_query(q, language='eng', days=days))
        time.sleep(0.5)
    for q in GDELT_QUERIES_ES:
        all_articles.extend(fetch_gdelt_query(q, language='spa', days=days))
        time.sleep(0.5)
    print(f"[Peru Rhetoric] GDELT: {len(all_articles)} articles")
    return all_articles


def fetch_newsapi(query, days=7):
    """Fetch from NewsAPI."""
    if not NEWSAPI_KEY:
        return []
    from_date = (datetime.now(timezone.utc) - timedelta(days=days)).strftime('%Y-%m-%d')
    params = {
        'q':        query,
        'from':     from_date,
        'language': 'en',
        'sortBy':   'publishedAt',
        'pageSize': 30,
        'apiKey':   NEWSAPI_KEY,
    }
    try:
        resp = requests.get(NEWSAPI_BASE_URL, params=params, timeout=10)
        if resp.status_code != 200:
            return []
        data = resp.json()
        articles = []
        for item in data.get('articles', []):
            articles.append({
                'title':       item.get('title', ''),
                'description': item.get('description', ''),
                'url':         item.get('url', ''),
                'published':   item.get('publishedAt', ''),
                'source':      (item.get('source') or {}).get('name', 'NewsAPI'),
                'feed_id':     'newsapi',
                'feed_type':   'newsapi',
                'language':    'en',
                'feed_weight': 0.9,
            })
        return articles
    except Exception:
        return []


def fetch_all_newsapi(days=7):
    queries = [
        'Peru Boluarte OR Castillo',
        'Peru mining strike OR blockade',
        'Las Bambas OR Antamina',
        'Chancay port OR megaport',
        'Peru China Belt and Road',
        'Peru US embassy OR FTA',
        'VRAEM OR Sendero Luminoso',
    ]
    all_articles = []
    for q in queries:
        all_articles.extend(fetch_newsapi(q, days=days))
        time.sleep(0.5)
    if all_articles:
        print(f"[Peru Rhetoric] NewsAPI: {len(all_articles)} articles")
    return all_articles


def fetch_brave(query, days=7):
    """Brave Search News API — tertiary fallback."""
    if not BRAVE_API_KEY:
        return []
    params = {'q': query, 'count': 20, 'spellcheck': '0'}
    try:
        resp = requests.get(
            BRAVE_BASE_URL,
            params=params,
            headers={
                'Accept':                'application/json',
                'Accept-Encoding':       'gzip',
                'X-Subscription-Token':  BRAVE_API_KEY,
            },
            timeout=10
        )
        if resp.status_code != 200:
            return []
        data = resp.json()
        articles = []
        for item in data.get('results', []):
            articles.append({
                'title':       item.get('title', ''),
                'description': item.get('description', ''),
                'url':         item.get('url', ''),
                'published':   item.get('age', ''),
                'source':      (item.get('source') or '') or 'Brave',
                'feed_id':     'brave',
                'feed_type':   'brave',
                'language':    'en',
                'feed_weight': 0.75,
            })
        return articles
    except Exception:
        return []


def fetch_all_brave(days=7, gdelt_count=0, newsapi_count=0):
    """Brave fallback — only fires when GDELT + NewsAPI returned <10 articles total."""
    if gdelt_count + newsapi_count >= 10:
        return []
    queries = [
        'Peru Boluarte 2026',
        'Las Bambas blockade',
        'Chancay port COSCO',
        'Peru mining strike',
    ]
    all_articles = []
    for q in queries:
        all_articles.extend(fetch_brave(q, days=days))
        time.sleep(0.5)
    if all_articles:
        print(f"[Peru Rhetoric] Brave fallback: {len(all_articles)} articles")
    return all_articles


# ============================================
# CLASSIFICATION + SCORING
# ============================================
def _normalize_text(text):
    """Lowercase + strip diacritics-light for keyword matching."""
    return (text or '').lower()


def _classify_article_actor(article):
    """
    Match an article against actor keyword lists. Returns (actor_id, hit_count) tuples
    for all matching actors. Multi-actor matching is allowed (e.g., a "Boluarte visits
    Las Bambas" headline can hit both presidency AND las_bambas).
    """
    title = _normalize_text(article.get('title', ''))
    desc  = _normalize_text(article.get('description', ''))
    text  = title + ' ' + desc

    matches = []
    for actor_id, actor_data in ACTORS.items():
        hit_count = 0
        for kw in actor_data['keywords']:
            if kw.lower() in text:
                hit_count += 1
        if hit_count > 0:
            matches.append((actor_id, hit_count))
    return matches


# v1.1.0: words that turn a tripwire match into routine news. Peru renews
# states of emergency constantly (Lima crime emergencies since 2025); a
# renewal is not a new rupture.
TRIPWIRE_EXCLUSIONS = {
    'state_of_emergency': ['prorroga', 'prórroga', 'prorrogan', 'prorrogó', 'extends', 'extended',
                           'extension', 'extiende', 'extienden', 'amplía', 'amplia', 'renews',
                           'renewed', 'renueva', 'renovación'],
    'las_bambas_full_closure': ['resumes', 'reanuda', 'restart', 'reinicia'],
    # The post of party chair is not the presidency.
    'presidential_vacancy': ('party leader', 'party chair', 'party president', 'party chief', 'party leadership', 'presidencia del partido', 'presidente del partido', 'presidenta del partido', 'presidenta de fuerza popular', 'fuerza popular leader', 'fuerza popular president'),
}


def _check_tripwires(text):
    """Check article text against TRIPWIRES patterns. Returns list of (tripwire_id, severity)."""
    text_lower = _normalize_text(text)
    triggered = []
    for tw_id, tw_data in TRIPWIRES.items():
        if any(x in text_lower for x in TRIPWIRE_EXCLUSIONS.get(tw_id, ())):
            continue
        for pattern in tw_data['patterns']:
            if pattern.lower() in text_lower:
                triggered.append((tw_id, tw_data['severity']))
                break  # only count each tripwire once per article
    return triggered


def _score_actor_articles(articles_for_actor, actor_id):
    """
    Compute weighted score for an actor: sum of (feed_weight × keyword-density × recency).
    Returns dict with score, article_count, language_breakdown, sources, top_articles, tripwires.
    """
    if not articles_for_actor:
        return {
            'score': 0,
            'article_count': 0,
            'language_breakdown': {},
            'sources': [],
            'top_articles': [],
            'tripwires': [],
            'outlet_count': 0,
        }

    score = 0
    lang_count = {}
    src_count = {}
    ledger = TripwireLedger()          # v1.1.0: who reported each tripwire
    outlets = set()

    for art in articles_for_actor:
        feed_w = art.get('feed_weight', 1.0)
        kw_hits = art.get('_actor_hits', 1)  # set by classifier
        kw_factor = min(1.0 + (kw_hits - 1) * 0.15, 2.0)  # diminishing returns
        article_score = feed_w * kw_factor
        score += article_score

        lang = art.get('language', 'en')
        lang_count[lang] = lang_count.get(lang, 0) + 1
        src = art.get('source', 'Unknown')
        src_count[src] = src_count.get(src, 0) + 1
        outlets.add(outlet_of(art))

        # Tripwire check -- graded by outlet count, hedged text = rumour lane
        full_text = f"{art.get('title', '')} {art.get('description', '')}"
        _hist = historical(full_text)
        for tw_id, severity in _check_tripwires(full_text):
            if severity in ('high', 'surge') and _hist:     # v1.2.0: an anniversary is not an event
                continue
            ledger.add(tw_id, art, full_text.lower())

    # Sort articles by article_score descending
    sorted_articles = sorted(
        articles_for_actor,
        key=lambda a: a.get('feed_weight', 1.0) * min(1.0 + (a.get('_actor_hits', 1) - 1) * 0.15, 2.0),
        reverse=True,
    )
    top_articles = []
    for a in sorted_articles[:8]:
        top_articles.append({
            'title':       a.get('title', ''),
            'url':         a.get('url', ''),
            'source':      a.get('source', ''),
            'language':    a.get('language', 'en'),
            'published':   a.get('published', ''),
            'feed_type':   a.get('feed_type', ''),
            'outlet':      outlet_of(a),
        })

    sources = sorted(src_count.items(), key=lambda x: -x[1])[:6]
    tripwires = []
    for tw_id in ledger.ids():
        r = ledger.result(tw_id)
        tripwires.append({'id': tw_id, 'severity': TRIPWIRES[tw_id]['severity'],
                          'grade': r['grade'], 'outlets': r['outlets'],
                          'rumint_outlets': r.get('rumint_outlets', []),
                          'items': r.get('items', [])})

    return {
        'score':              round(score, 2),
        'article_count':      len(articles_for_actor),
        'language_breakdown': lang_count,
        'sources':            [{'source': s, 'count': c} for s, c in sources],
        'top_articles':       top_articles,
        'tripwires':          tripwires,
        'outlet_count':       len(outlets),
    }


# ============================================
# CROSS-TRACKER FINGERPRINT INTEGRATION
# ============================================
def _read_commodity_pressure_for_peru():
    """
    Read commodity supply-risk fingerprints for Peru's exposed commodities
    via the WHA-local commodity proxy (commodity_proxy_wha.py).

    The proxy caches ME-backend fingerprints in WHA Redis with 1-hour TTL,
    so this call is a cheap localhost hit on the proxy — no cross-backend
    HTTP latency unless the WHA-local cache misses.

    Returns dict {commodity_id: risk_dict} for any active pressure.
    Returns {} on error / empty / proxy unavailable — graceful degradation.
    """
    try:
        url = f"{WHA_BACKEND_SELF_URL}/api/wha/commodity-fingerprint/peru"
        resp = requests.get(url, timeout=5)
        if resp.status_code != 200:
            return {}
        data = resp.json()
        # Proxy returns {fingerprints: {commodity_id: risk_dict}, ...}
        return data.get('fingerprints', {}) or {}
    except Exception as e:
        print(f"[Peru Rhetoric] commodity proxy read error: {str(e)[:120]}")
        return {}


def _read_commodity_pressure_story_for_peru():
    """
    Read the composite pressure STORY from the WHA-local commodity proxy
    (/api/wha/commodity/peru -- 12hr-cached pass-through of the ME backend's
    /api/commodity-pressure/peru). This is the SAME payload the Peru stability
    page renders (composite points, alert band, per-commodity global alerts),
    so the rhetoric tracker and stability page tell ONE story.

    Returns compact dict or {} on any failure (graceful degradation):
      {alert, points, profile_count, commodities: {commodity_id: global_alert_level}}
    """
    try:
        url = f"{WHA_BACKEND_SELF_URL}/api/wha/commodity/peru"
        resp = requests.get(url, timeout=8)
        if resp.status_code != 200:
            return {}
        data = resp.json()
        commodities = {}
        for tile in (data.get('commodity_summaries') or []):
            cid = tile.get('commodity')
            if cid:
                commodities[cid] = tile.get('global_alert_level') or 'normal'
        return {
            'alert':         (data.get('alert_level') or 'normal').lower(),
            'points':        round(float(data.get('commodity_pressure') or 0), 1),
            'profile_count': data.get('profile_count') or len(commodities),
            'commodities':   commodities,
        }
    except Exception as e:
        print(f"[Peru Rhetoric] commodity story read error: {str(e)[:120]}")
        return {}


def _read_crosstheater_amplifiers():
    """
    Read fingerprints from sibling trackers that affect Peru's analytical context:
      • China rhetoric tracker — Latin America focus
      • Iran rhetoric tracker — Hezbollah/extremist-network signals (TBA, Quds)
    """
    amplifiers = {}
    candidate_keys = {
        'china_lac_active':     'rhetoric:china:lac_active',
        'china_bri_latam':      'rhetoric:china:bri_latam_active',
        'iran_latam_active':    'rhetoric:iran:latam_active',
        'iran_hezbollah_tba':   'rhetoric:iran:hezbollah_tba_active',
    }
    for label, redis_key in candidate_keys.items():
        val = _redis_get(redis_key)
        if val:
            amplifiers[label] = val
    return amplifiers


def _write_peru_fingerprints(actor_levels, vector_scores, tripwires_global):
    """
    Write Peru-side fingerprints for downstream consumers (regional BLUF, GPI, sibling trackers).
      • peru_china_axis_active     — active when china_peru actor at elevated+
      • peru_chancay_pressure      — active when chancay tripwire OR china_peru surge
      • peru_mining_disruption     — active when mining_sector OR las_bambas at high+
    """
    now_iso = datetime.now(timezone.utc).isoformat()

    # China axis fingerprint
    china_level = actor_levels.get('china_peru', 'low')
    china_axis = {
        'active':           china_level in ('elevated', 'high', 'surge'),
        'level':            china_level,
        'china_alignment_score': vector_scores.get('china_alignment', 0),
        'last_updated':     now_iso,
    }
    _redis_set(REDIS_KEY_FINGERPRINT_AXIS, china_axis,
               ttl_hours=CROSSTHEATER_FINGERPRINT_TTL_HOURS)

    # Chancay pressure fingerprint
    chancay_active = (
        any(tw.get('id') == 'chancay_disruption' for tw in tripwires_global)
        or china_level in ('high', 'surge')
    )
    chancay = {
        'active':           chancay_active,
        'china_level':      china_level,
        'tripwire_hit':     any(tw.get('id') == 'chancay_disruption' for tw in tripwires_global),
        'last_updated':     now_iso,
    }
    _redis_set(REDIS_KEY_FINGERPRINT_CHANCAY, chancay,
               ttl_hours=CROSSTHEATER_FINGERPRINT_TTL_HOURS)

    # Mining disruption fingerprint
    mining_level = actor_levels.get('mining_sector', 'low')
    bambas_level = actor_levels.get('las_bambas', 'low')
    mining_active = (
        mining_level in ('high', 'surge')
        or bambas_level in ('high', 'surge')
        or any(tw.get('id') == 'las_bambas_full_closure' for tw in tripwires_global)
    )
    mining = {
        'active':           mining_active,
        'mining_level':     mining_level,
        'las_bambas_level': bambas_level,
        'resource_score':   vector_scores.get('resource_sector', 0),
        'last_updated':     now_iso,
    }
    _redis_set(REDIS_KEY_FINGERPRINT_MINING, mining,
               ttl_hours=CROSSTHEATER_FINGERPRINT_TTL_HOURS)

    # Fisheries / fishmeal disruption fingerprint (convergence hook -- feeds the
    # fertilizer/food-input convergence via the feed-protein pillar; Peru is the
    # PRIMARY Humboldt anchoveta producer, Chile the secondary sibling).
    fisheries_level = actor_levels.get('fisheries_sector', 'low')
    fisheries_active = (
        fisheries_level in ('high', 'surge')
        or any(tw.get('id') in ('anchoveta_season_cancelled', 'fishing_quota_slashed',
                                'fishing_fleet_protest') for tw in tripwires_global)
    )
    fishmeal = {
        'active':           fisheries_active,
        'fisheries_level':  fisheries_level,
        'tripwires':        [tw.get('id') for tw in tripwires_global
                             if tw.get('id') in ('anchoveta_season_cancelled',
                                                 'fishing_quota_slashed', 'fishing_fleet_protest')],
        'note':             'Peru anchoveta/fishmeal -- PRIMARY Humboldt producer; feeds fertilizer/'
                            'food-input convergence (feed-protein pillar). Food-security axis, not fertilizer.',
        'resource_score':   vector_scores.get('resource_sector', 0),
        'last_updated':     now_iso,
    }
    _redis_set(REDIS_KEY_FINGERPRINT_FISHMEAL, fishmeal,
               ttl_hours=CROSSTHEATER_FINGERPRINT_TTL_HOURS)


# ============================================
# L5 RESERVATION CONTRACT (v1.0.0 — May 21 2026)
# ============================================
def _compute_peru_l5_gate(tripwires_global, actor_summaries, vector_scores):
    """
    Per platform L5 Reservation Contract: Peru L5 "Active Crisis" requires
    an explicit kinetic / humanitarian / economic / diplomatic L5 trigger.

    Peru is a resource-economy absorber-class tracker. Today's typical signals
    (Las Bambas surge, Boluarte politics, mining-community conflict, US/China
    alignment shifts) all sit at L1-L4 ceiling. L5 would require crisis-class
    events (VRAEM mass-casualty attack, sol collapse, sovereign default,
    mass displacement).

    Today: scaffold — no L5 tripwires defined in actor matrix at severity 5.
    Weekend audit will add real L5-class tripwires per axis. Until then,
    gate correctly returns any=False.

    Returns dict with axis flags + reason string.
    """
    gate = {
        'kinetic':      False,
        'humanitarian': False,
        'economic':     False,
        'diplomatic':   False,
        'reason':       '',
        'any':          False,
    }

    # Convert tripwires_global to a flat set for lookup by (actor_id, tw_id)
    fired_tws = set()
    for entry in tripwires_global or []:
        if isinstance(entry, (list, tuple)) and len(entry) >= 2:
            fired_tws.add(f"{entry[0]}:{entry[1]}")
        elif isinstance(entry, dict):
            actor = entry.get('actor_id', '')
            twid  = entry.get('tw_id', '')
            if actor and twid:
                fired_tws.add(f"{actor}:{twid}")

    reasons = []

    # ── KINETIC L5 (scaffold — refine in weekend audit) ──
    # Would fire on: VRAEM mass-casualty attack, sustained Las Bambas violence
    # with deaths, military coup with kinetic action. No severity-5 tripwires
    # currently defined in Peru's ACTORS dict. Awaits weekend audit.
    # Today: never fires.

    # ── HUMANITARIAN L5 (scaffold — refine in weekend audit) ──
    # Would fire on: mass displacement from extractive conflict, famine,
    # major disaster IDPs. No severity-5 tripwires currently defined.
    # Today: never fires.

    # ── ECONOMIC L5 (scaffold — refine in weekend audit) ──
    # Would fire on: sol currency collapse, sovereign default, mining sector
    # total shutdown with GDP shock. No severity-5 tripwires currently defined.
    # Today: never fires.

    # ── DIPLOMATIC L5 (scaffold — refine in weekend audit) ──
    # Would fire on: mutual PNG with US/Chile/Bolivia, embassy closure,
    # OAS rupture. No severity-5 tripwires currently defined.
    # Today: never fires.

    gate['any']    = any(gate[k] for k in ('kinetic', 'humanitarian', 'economic', 'diplomatic'))
    gate['reason'] = '; '.join(reasons) if reasons else 'No L5 axis trigger fired (Peru is a resource-economy absorber; L5 reserved for crisis-class events)'

    return gate


VECTOR_PLAIN = {
    'domestic_stability': 'politics and security',
    'resource_sector':    'mining and fisheries',
    'us_alignment':       'US-Peru relations',
    'china_alignment':    'China-Peru relations',
}


def _build_peru_signal_text(theatre_level, theatre_score, vector_levels, actor_summaries, l5_capped=False):
    """Plain short_text + long_text for Peru's theatre signal (v1.1.0)."""
    busy = [VECTOR_PLAIN.get(v, v.replace('_', ' ')) for v, lvl in (vector_levels or {}).items()
            if lvl in ('elevated', 'high', 'surge')]
    hot = [VECTOR_PLAIN.get(v, v.replace('_', ' ')) for v, lvl in (vector_levels or {}).items()
           if lvl in ('high', 'surge')]
    if hot:
        short = 'Peru: confirmed high-impact reporting on ' + ' and '.join(hot[:2])
    elif busy:
        short = 'Peru: busier than usual on ' + ' and '.join(busy[:2]) + ' -- more news, nothing high-impact confirmed'
    else:
        short = 'Peru: quiet -- nothing high-impact confirmed'
    long_parts = []   # Nov 11 2026: was 'Peru reads level N this cycle.' -- it only repeated the chip
    if busy:
        long_parts.append('Reporting is above its usual level on ' + ', '.join(busy) + '.')
    if hot:
        long_parts.append('At least one high-impact event is confirmed by more than one outlet.')
    else:
        long_parts.append('Volume alone never lifts Peru above "elevated"; nothing high-impact is confirmed.')
    if l5_capped:
        long_parts.append('The raw reading reached crisis range without a confirmed crisis event, so it is held one step below.')
    return {'short': short[:230], 'long': ' '.join(long_parts)}


# ============================================
# SPOKES (v1.1.0)
# ============================================
SPOKE_TTL_HOURS = 30


def _write_peru_spokes(actor_summaries, tripwires_global, articles=None):
    """spoke:china:peru (Chancay / BRI) and spoke:us:peru, read by spoke_wheel_reader."""
    LV = {'low': 0, 'normal': 1, 'elevated': 2, 'high': 3, 'surge': 4}
    now_iso = datetime.now(timezone.utc).isoformat()
    for hub, actor in (('china', 'china_peru'), ('us', 'us_peru')):
        if hub == 'us' and articles is not None:      # Dec 24 2026: us_spokes.py (shared)
            try:
                import us_spoke_countries
                if us_spoke_countries.run('peru', articles):
                    continue
            except Exception as e:
                print(f"[Peru Rhetoric] US spoke fell back to the older read: {str(e)[:80]}")
        a = actor_summaries.get(actor) or {}
        lvl = LV.get(a.get('level', 'low'), 0)
        n = a.get('article_count', 0)
        chancay = any(t.get('id') == 'chancay_disruption' and t.get('grade') == 'corroborated'
                      for t in tripwires_global or [])
        if hub == 'china':
            top = ('Chancay port disruption confirmed by 2+ outlets.' if chancay else
                   ('China-Peru reporting is busier than usual (' + str(n) + ' items) -- Chancay port, '
                    'copper sales, investment.' if lvl >= 2 else
                    'China-Peru: routine coverage; the Chancay port and copper sales are the standing tie.'
                    if n else 'No China-Peru reporting reached the scanners this cycle -- unread, not calm.'))
        else:
            top = ('US-Peru reporting is busier than usual (' + str(n) + ' items).' if lvl >= 2 else
                   'US-Peru: routine coverage.' if n else
                   'No US-Peru reporting reached the scanners this cycle -- unread, not calm.')
        _redis_set(f'spoke:{hub}:peru', {
            'ts': now_iso, 'hub': hub, 'country': 'peru', 'level': lvl,
            'top_signal': top, 'items': n,
            'relationship': 'bri_corridor' if hub == 'china' else 'hemispheric_partner',
            'source': 'rhetoric_tracker_peru v1.1.0',
        }, ttl_hours=SPOKE_TTL_HOURS)


# ============================================
# MAIN SCAN ORCHESTRATOR
# ============================================
def scan_peru_rhetoric(force=False, days=7):
    """
    Full scan: fetch from all sources, classify per actor, score, build summaries,
    write fingerprints, return result.
    """
    global _last_scan_started_at
    _last_scan_started_at = datetime.now(timezone.utc)
    scan_start = time.time()

    print(f"[Peru Rhetoric] === Scan start (force={force}, days={days}) ===")

    # ── Fetch all sources ──
    rss_articles = fetch_all_rss()
    print(f"[Peru Rhetoric] RSS total: {len(rss_articles)}")
    gdelt_articles = fetch_all_gdelt(days=days)
    newsapi_articles = fetch_all_newsapi(days=days)
    brave_articles = fetch_all_brave(
        days=days,
        gdelt_count=len(gdelt_articles),
        newsapi_count=len(newsapi_articles),
    )

    all_articles = rss_articles + gdelt_articles + newsapi_articles + brave_articles
    # Dedupe by URL
    seen_urls = set()
    deduped = []
    for a in all_articles:
        u = a.get('url', '')
        if u and u not in seen_urls:
            seen_urls.add(u)
            deduped.append(a)
    all_articles = deduped
    print(f"[Peru Rhetoric] Articles after dedup: {len(all_articles)}")
    # v1.1.0: stale evidence out before anything is scored
    all_articles, stale_dropped = drop_stale(all_articles, MAX_ARTICLE_AGE_DAYS)
    all_articles, _voice_items = split_voice(all_articles)      # v1.2.0
    if stale_dropped:
        print(f"[Peru Rhetoric] Dropped {stale_dropped} items older than {MAX_ARTICLE_AGE_DAYS} days")

    # ── Classify articles by actor ──
    articles_by_actor = {actor_id: [] for actor_id in ACTORS.keys()}
    for art in all_articles:
        matches = _classify_article_actor(art)
        for actor_id, hit_count in matches:
            art_copy = dict(art)
            art_copy['_actor_hits'] = hit_count
            articles_by_actor[actor_id].append(art_copy)

    # ── Score each actor ──
    actor_summaries = {}
    actor_levels = {}
    tripwires_global = []
    for actor_id, actor_data in ACTORS.items():
        scored = _score_actor_articles(articles_by_actor[actor_id], actor_id)
        baseline = actor_data['baseline_statements_per_week']
        volume_level = actor_alert_level(scored['score'], baseline)
        # v1.1.0: VOLUME tops out at 'elevated' ("busier than usual"). Only a
        # tripwire confirmed by 2+ outlets can lift an actor to its severity;
        # one outlet lifts to 'elevated' at most; rumour does not lift.
        _ord = ['low', 'normal', 'elevated', 'high', 'surge']
        level = volume_level if _ord.index(volume_level) <= 2 else 'elevated'
        for _tw in scored['tripwires']:
            if _tw['grade'] == 'corroborated':
                _cand = _tw['severity']
            elif _tw['grade'] == 'single_source':
                _cand = 'elevated'
            else:
                continue
            if _ord.index(_cand) > _ord.index(level):
                level = _cand
        actor_levels[actor_id] = level

        actor_summaries[actor_id] = {
            'name':         actor_data['name'],
            'flag':         actor_data['flag'],
            'icon':         actor_data['icon'],
            'color':        actor_data['color'],
            'role':         actor_data['role'],
            'description':  actor_data['description'],
            'vector':       actor_data['vector'],
            'score':        scored['score'],
            'level':        level,
            'volume_level': volume_level,
            'outlet_count': scored.get('outlet_count', 0),
            'baseline':     baseline,
            'article_count':       scored['article_count'],
            'language_breakdown':  scored['language_breakdown'],
            'sources':             scored['sources'],
            'top_articles':        scored['top_articles'],
            'tripwires':           scored['tripwires'],
        }
        for tw in scored['tripwires']:
            tripwires_global.append({'actor': actor_id, **tw})

    # ── Compute 4-vector composite scores ──
    vector_scores = {}
    vector_levels = {}
    for vector_id, member_actors in VECTOR_GROUPS.items():
        total = sum(actor_summaries[a]['score'] for a in member_actors if a in actor_summaries)
        vector_scores[vector_id] = round(total, 2)
        # Level for vector = max actor level in vector
        levels_seen = [actor_summaries[a]['level'] for a in member_actors if a in actor_summaries]
        order = ['low', 'normal', 'elevated', 'high', 'surge']
        if levels_seen:
            vector_levels[vector_id] = max(levels_seen, key=lambda lv: order.index(lv))
        else:
            vector_levels[vector_id] = 'low'

    # ── Read cross-tracker context ──
    commodity_pressure = _read_commodity_pressure_for_peru()
    # Attach the composite pressure story under a reserved key -- consumers
    # iterating per-commodity fingerprints skip underscore-prefixed keys.
    _story = _read_commodity_pressure_story_for_peru()
    if _story:
        commodity_pressure['_pressure_story'] = _story
    crosstheater_amplifiers = _read_crosstheater_amplifiers()

    # ── Write Peru fingerprints for downstream consumers ──
    _write_peru_fingerprints(actor_levels, vector_scores, tripwires_global)
    _write_peru_spokes(actor_summaries, tripwires_global, all_articles)

    # ── Build executive summary + so-what + top signals via interpreter ──
    if PERU_INTERPRETER_AVAILABLE:
        try:
            top_signals = build_top_signals(actor_summaries, tripwires_global,
                                             commodity_pressure, crosstheater_amplifiers)
            executive_summary = build_executive_summary(actor_summaries, vector_scores,
                                                       vector_levels, tripwires_global)
            alignment_drift = score_alignment_drift(actor_summaries, tripwires_global,
                                                    commodity_pressure, crosstheater_amplifiers,
                                                    country='peru')
            so_what = build_so_what_factor(actor_summaries, vector_scores, vector_levels,
                                           tripwires_global, commodity_pressure,
                                           alignment_drift=alignment_drift)
            election_watch = None   # RETIRED Jul 2026 -- runoff concluded (Fujimori declared winner)
        except Exception as e:
            print(f"[Peru Rhetoric] Interpreter error: {str(e)[:200]}")
            traceback.print_exc()
            top_signals, executive_summary, so_what = [], '', []
            election_watch = None
            alignment_drift = None
    else:
        top_signals, executive_summary, so_what = [], '', []
        election_watch = None
        alignment_drift = None

    # ── Alignment-drift convergence signal (BRI inroad read) -> WHA BLUF / GPI ──
    if PERU_INTERPRETER_AVAILABLE and alignment_drift:
        _drift_sig = build_alignment_drift_top_signal(alignment_drift)
        if _drift_sig and not any(s.get('category') == 'alignment_drift' for s in top_signals):
            top_signals = [_drift_sig] + list(top_signals)

    # ── v1.1.0: the one plain sentence ──
    top_indicator = ''
    if PERU_INTERPRETER_AVAILABLE:
        try:
            top_indicator = build_top_indicator(actor_summaries, tripwires_global,
                                                alignment_drift, len(all_articles))
        except Exception as _ti_err:
            print(f"[Peru Rhetoric] top indicator error: {_ti_err}")
    # Strongest first, always
    top_signals = sorted(top_signals or [], key=lambda s_: -int(s_.get('priority', 0) or 0))

    # ── Compute composite Peru pressure score ──
    composite_score = round(sum(vector_scores.values()), 2)
    composite_level = max(
        (actor_summaries[a]['level'] for a in actor_summaries),
        key=lambda lv: ['low', 'normal', 'elevated', 'high', 'surge'].index(lv),
        default='low',
    )

    # ── BLUF compatibility shim ──
    # wha_regional_bluf.py's _normalize_tracker_data() expects an integer
    # theatre_level (0-5) and a 0-100 theatre_score. Peru emits a
    # categorical composite_level + a free-running composite_score; map
    # them so the regional BLUF can ingest Peru cleanly alongside Cuba.
    LEVEL_TO_THEATRE_INT = {'low': 0, 'normal': 1, 'elevated': 2, 'high': 3, 'surge': 4}
    raw_theatre_level = LEVEL_TO_THEATRE_INT.get(composite_level, 0)
    # Cap theatre_score at 100 — composite_score is unbounded by design
    theatre_score = min(100, int(composite_score))

    # ── L5 RESERVATION CONTRACT (v1.0.0 May 21 2026) ──
    # Compute L5 gate; cap theatre_level at L4 if raw is L5 but gate didn't fire.
    # Peru scaffolds today — no severity-5 tripwires yet. Gate is silent until
    # weekend audit adds real L5-class triggers per axis.
    l5_gate = _compute_peru_l5_gate(tripwires_global, actor_summaries, vector_scores)
    if raw_theatre_level >= 5 and not l5_gate['any']:
        theatre_level = 4
        l5_capped = True
        print(f"[Peru Rhetoric] L5 gate enforced: raw={raw_theatre_level} capped at L4 "
              f"(reason: {l5_gate['reason']})")
    else:
        theatre_level = raw_theatre_level
        l5_capped = False

    # ── Build label + signal text for BLUF consumption ──
    label_map_peru = {0: 'Monitoring', 1: 'Rhetoric', 2: 'Warning',
                      3: 'Direct Threat', 4: 'Coercion', 5: 'Active Crisis'}
    theatre_label = label_map_peru.get(theatre_level, 'Monitoring')

    signal_text = _build_peru_signal_text(
        theatre_level, theatre_score, vector_levels, actor_summaries, l5_capped,
    )

    scan_time = round(time.time() - scan_start, 1)

    result = {
        'success':               True,
        'country':               'peru',
        'composite_score':       composite_score,
        'composite_level':       composite_level,
        # BLUF compatibility shim — see definitions above
        'theatre_level':         theatre_level,
        'theatre_score':         theatre_score,

        # ── L5 Reservation Contract fields (v1.0.0 May 21 2026) ──
        'theatre_label':         theatre_label,
        'top_indicator':         top_indicator,
        'bluf':                  top_indicator,
        'meanings':              PERU_MEANINGS if PERU_INTERPRETER_AVAILABLE else {},
        'evidence_rules': {
            'max_article_age_days':    MAX_ARTICLE_AGE_DAYS,
            'stale_dropped':           stale_dropped,
            'gate_available':          EVIDENCE_GATE_AVAILABLE,
            'note': ('Busier-than-usual reporting tops out at "elevated". A high-impact event '
                     'needs two separate outlets to count in full; one outlet reads as approaching; '
                     'rumour and hedged wording do not lift the level.'),
        },
        'signal_text_short':     signal_text['short'],
        'signal_text_long':      signal_text['long'],
        'l5_gate':               l5_gate,
        'raw_theatre_level':     raw_theatre_level,
        'l5_capped':             l5_capped,
        'source_class':          'absorber',  # resource-economy absorber; reads commodity pressure + US/CN alignment
        'vector_scores':         vector_scores,
        'vector_levels':         vector_levels,
        'actor_summaries':       actor_summaries,
        'tripwires_global':      tripwires_global,
        'commodity_pressure':    commodity_pressure,
        'crosstheater_amplifiers': crosstheater_amplifiers,
        'top_signals':           top_signals,
        'executive_summary':     executive_summary,
        'so_what':               so_what,
        'alignment_drift':       alignment_drift,
        'source_breakdown': {
            'rss':     len(rss_articles),
            'gdelt':   len(gdelt_articles),
            'newsapi': len(newsapi_articles),
            'brave':   len(brave_articles),
        },
        'total_articles_scanned': len(all_articles),
        'scan_time_seconds':      scan_time,
        'days_analyzed':          days,
        'last_updated':           datetime.now(timezone.utc).isoformat(),
        'cached':                 False,
        'version':                '1.2.0',
    }
    _attach_discipline(result, ripples=_RIPPLES.get('peru'), actors=actor_summaries,
                       unasked_question=_UNASKED.get('peru'), voice_items=_voice_items,
                       ripples_as_of=_RIPPLES_AS_OF)

    # Dec 23 2026: the shared level rule (level_gate.py) has the last word on
    # the theatre level, before anything is cached: volume reaches L2; L3
    # needs changing rhetoric or converging threads; L4+ needs two kinds of
    # support. The raw level stays in result['level_gate'].
    try:
        import level_gate
        result = level_gate.apply(result, 'peru',
                                  ladder={k: {'label': v} for k, v in label_map_peru.items()}, articles=all_articles)
        theatre_level = result.get('theatre_level', theatre_level)
    except Exception as _lg_err:
        print(f"[Peru Rhetoric] level gate skipped: {str(_lg_err)[:80]}")

    save_cache(result)

    # ── Canonical history snapshot (May 22 2026 reconciled schema) ──
    # Universal fields read by wha_regional_bluf.prose_v2:
    #   theatre_level, theatre_score, scanned_at, red_lines_count
    # Plus Peru-specific vector levels.
    try:
        _redis_lpush_trim(HISTORY_KEY, {
            'theatre_level':       theatre_level,
            'theatre_score':       theatre_score,
            'scanned_at':          result.get('last_updated') or datetime.now(timezone.utc).isoformat(),
            'red_lines_count':     len(tripwires_global),
            'domestic_stability':  vector_levels.get('domestic_stability'),
            'resource_sector':     vector_levels.get('resource_sector'),
            'us_alignment':        vector_levels.get('us_alignment'),
            'china_alignment':     vector_levels.get('china_alignment'),
        }, max_len=336)
    except Exception as e:
        print(f"[Peru Rhetoric] History snapshot write failed: {e}")

    print(f"[Peru Rhetoric] ✅ Scan complete in {scan_time}s — composite {composite_level} ({composite_score})")
    return result


# ============================================
# BACKGROUND REFRESH LOOP
# ============================================
def _background_refresh_loop():
    """Periodic refresh — initial 90s delay, then every BACKGROUND_REFRESH_HOURS."""
    global _background_scan_running
    time.sleep(INITIAL_SCAN_DELAY_SECONDS)
    while True:
        try:
            with _background_scan_lock:
                if _background_scan_running:
                    time.sleep(60)
                    continue
                _background_scan_running = True
            try:
                print("[Peru Rhetoric] Background refresh starting...")
                scan_peru_rhetoric(force=True, days=7)
                print("[Peru Rhetoric] Background refresh complete.")
            finally:
                with _background_scan_lock:
                    _background_scan_running = False
            time.sleep(BACKGROUND_REFRESH_HOURS * 3600)
        except Exception as e:
            print(f"[Peru Rhetoric] Background loop error: {e}")
            time.sleep(600)


def _start_background_refresh():
    t = threading.Thread(target=_background_refresh_loop, daemon=True, name='PeruRhetoricBG')
    t.start()
    print(f"[Peru Rhetoric] Background refresh thread started (initial delay {INITIAL_SCAN_DELAY_SECONDS}s)")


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


def register_peru_rhetoric_endpoints(app, start_background=True):
    """Register Peru rhetoric endpoints on a Flask app + start background refresh."""
    from flask import jsonify, request

    @app.route('/api/rhetoric/peru', methods=['GET', 'OPTIONS'])
    def api_peru_rhetoric():
        if request.method == 'OPTIONS':
            return ('', 204)
        force = request.args.get('refresh', '').lower() in ('true', '1', 'yes')
        if force and not _force_allowed():
            force = False   # v1.1.0: one forced scan per 15 minutes

        cached = load_cache()
        if cached and is_cache_fresh(cached) and not force:
            cached['cached'] = True
            return jsonify(cached)

        # Cache miss or force refresh — return cached (if any) and trigger background scan
        if cached and not force:
            cached['cached'] = True
            cached['stale'] = True
            # Trigger background scan if not already running
            with _background_scan_lock:
                if not _background_scan_running:
                    threading.Thread(
                        target=lambda: scan_peru_rhetoric(force=True, days=7),
                        daemon=True,
                    ).start()
            return jsonify(cached)

        # No cache at all — do synchronous scan (slow!)
        result = scan_peru_rhetoric(force=force, days=7)
        return jsonify(result)

    @app.route('/api/rhetoric/peru/debug', methods=['GET'])
    def api_peru_rhetoric_debug():
        """Diagnostic — config snapshot + cache freshness."""
        cached = load_cache()
        return jsonify({
            'version':                  '1.1.0',
            'evidence_gate':            EVIDENCE_GATE_AVAILABLE,
            'actor_count':              len(ACTORS),
            'actors':                   list(ACTORS.keys()),
            'vector_count':             len(VECTOR_GROUPS),
            'vectors':                  list(VECTOR_GROUPS.keys()),
            'rss_feeds':                len(RSS_FEEDS),
            'gdelt_queries_en':         len(GDELT_QUERIES_EN),
            'gdelt_queries_es':         len(GDELT_QUERIES_ES),
            'tripwires':                len(TRIPWIRES),
            'redis_configured':         bool(UPSTASH_REDIS_URL and UPSTASH_REDIS_TOKEN),
            'newsapi_configured':       bool(NEWSAPI_KEY),
            'brave_configured':         bool(BRAVE_API_KEY),
            'commodity_fingerprint':    COMMODITY_FINGERPRINT_AVAILABLE,
            'interpreter_available':    PERU_INTERPRETER_AVAILABLE,
            'cache_present':            cached is not None,
            'cache_fresh':              is_cache_fresh(cached) if cached else False,
            'cache_age_hours':          None if not cached else round(
                (datetime.now(timezone.utc) - datetime.fromisoformat(cached.get('cached_at', '2020-01-01T00:00:00+00:00'))).total_seconds() / 3600, 2
            ) if cached.get('cached_at') else None,
            'last_scan_started_at':     _last_scan_started_at.isoformat() if _last_scan_started_at else None,
            'background_running':       _background_scan_running,
        })

    print("[Peru Rhetoric] ✅ Endpoints registered:")
    print("  GET  /api/rhetoric/peru")
    print("  GET  /api/rhetoric/peru/debug")

    if start_background:
        _start_background_refresh()
    else:
        print("[Peru Rhetoric] ℹ️ Background refresh disabled on this instance")


print("[Peru Rhetoric] Module loaded.")
