"""
Asifah Analytics -- Cuba Rhetoric & Pressure Tracker
WHA Backend Module
v1.9.0 -- Dec 27 2026   (v1.8.2 Dec 27 2026; v1.8.1 Dec 26 2026; v1.8.0 Dec 24 2026; v1.7.0 Dec 21 2026; v1.6.0 Dec 6 2026; v1.5.0 Nov 4 2026; v1.3.0 Jul 23 2026)

v1.9.0 (Dec 27 2026) -- WHAT PUTS CUBA AT L4 (cuba_l4_acts.py)
  * Three events, two outlets each: a US strike or a landing; a humanitarian
    disaster that spreads past Cuba (a mass departure by sea, or a collapse or
    epidemic that brings a rescue from outside); a Russian or Iranian military
    move in Cuba (forces, missiles, a base, a confirmed weapons delivery).
  * Room for the unexpected: a large event that the list does not name counts too,
    when two outlets report it and two report that other countries act on it.
  * Everything else stops at L3: phrases, sanctions, protests, visits, port calls,
    pacts, blackouts, shortages, one side's claims, and any move by China.
  * Each event says what it does in Cuba, in the region and in the world.

v1.8.2 (Dec 27 2026) -- STEPS BEFORE A RAID STOP AT L3
  * The Venezuela-pattern line and the US line to Cuba reach L4 only when two
    outlets report a US strike or a landing. Before, two confirmed steps made L4.
  * Outlet names carry no feed notes ('El Nuevo Herald', not '(cuba, es)').

v1.8.0 (Dec 24 2026) -- CUBA'S OWN NEWS SETS CUBA'S LEVEL (SCORING_NOTES.md)
  * Another country's level lifts nothing here. It stays on the page as context.
  * US forces moving to or exercising at Guantanamo or near Cuba count as an act:
    two outlets read L3, one reads L2. The scan had these headlines and read 0.
  * Threats aimed at Cuba are counted (threat_pairs.py). A pattern reaches L3 at most.

v1.7.0 (Dec 21 2026) -- "IF WASHINGTON MOVES" (cuba_scenario_watch 1.0.0)
  * regime_change_scenario on the payload: US escalation signals (Guantanamo
    build-up, exile offer, Pentagon option planning, principals' threats,
    sanctions, ships; talks as the off-ramp), Cuba's alert (combat readiness,
    "hell on earth", mobilisation), partner reactions read in Russian, Spanish,
    Portuguese, Chinese and English (Russia, China, Venezuela, Nicaragua,
    Mexico, Brazil, Iran, regional and UN bodies), and what sources say would
    follow. Read, never forecast; never moves the theatre level.
  * WHY NEW FEEDS: on Dec 21 GDELT returned 0 items in Spanish, Russian and
    Chinese, Telegram was flood-waited (0 messages) and the Brave import fails,
    so partner-language rhetoric was reaching the tracker from almost nowhere.
    Eight Google News RSS searches run once per scan (the same 12h cycle, no
    new loop). They feed the scenario and the Venezuela-pattern checklist only,
    not the nine actors, so actor levels and the cadence baseline are unchanged.
  * One extra top signal; partner stance on the Russia / China / Iran spokes.

v1.6.0 (Dec 6 2026) -- THE NEW PLUMBING (wha_discipline + wha_ripples)
  * VOICE-OF: Russian, Chinese and Iranian state media are listed in
    voice_of_lane, never scored. Granma / Cubadebate / Prensa Latina stay in
    the pool: the regime's own voice is what the cuban_government actor reads.
  * RIPPLES + UNASKED: ripple_map / ripples_lit / unasked_question on the payload.
  (The historical-year guard was already here, in the ladders.)

v1.5.0 (Nov 4 2026, pm) -- "IS CUBA NEXT?" + SPOKES
  * venezuela_pattern: checklist of the steps that preceded the Jan 3 Maduro
    raid (interpreter v1.3.0) -- which are in place for Cuba, which final
    steps are confirmed / reported once / rumoured. Feeds a top signal, the
    top indicator and the US spoke. Never moves the theatre level.
  * SPOKES: writes spoke:{russia,china,iran,us}:cuba (TTL 30h) for
    spoke_wheel_reader -- level, plain top_signal, why-it-matters line,
    trajectory vs the previous scan. Cuba was only reachable through the
    hub-agnostic fingerprint, so the China and Iran wheels never saw it.

v1.4.0 (Nov 4 2026) -- WHA Phase 2 refresh: EVIDENCE + PLAIN LANGUAGE
  * THE INTERPRETER NEVER LOADED. This file imports build_top_signals from
    cuba_signal_interpreter, which did not define it, so the whole import
    failed: no red lines, no So What, no top signals, every scan. The WHA
    BLUF then built Cuba's signals itself ("Regime fracture L4"). The
    interpreter (v1.2.0) now ships build_top_signals.
  * "REGIME FRACTURE L4" WAS BLACKOUT COVERAGE. The dissident actor counted
    'apagon', 'blackout', 'escasez', 'crisis cuba', 'dictadura cubana' and the
    NAMES of independent outlets (14ymedio, CiberCuba...) as dissident
    activity -- so every blackout story was read as opposition pressure, and
    10+ matches bumped it to L3. Scarcity belongs to the civilian-pressure
    ladder, which already reads it. Removed from the dissident actor.
  * EVIDENCE (shared evidence_gate): a tripwire scores L4 only with 2+
    separate outlets; one outlet = L2 (approaching); hedged / social = rumour.
    Volume alone tops out at L2 ("busier than usual"). Cross-theater and
    butterfly boosts may add one step but cannot exceed L3 without a
    corroborated tripwire. Items older than 10 days are dropped. The
    civilian / migration / tanker ladders need 2 outlets at L3+.
  * ACCENT BUG: the ladders compared FOLDED text with ACCENTED phrases
    ('apagón nacional'), so accented rungs never matched. Ladders are folded too.
  * Plain top_indicator + signal text; force gate; /history reads the list
    correctly (it used GET on a Redis LIST and always returned []).
  * Dated context (Dec 19 2026; re-verify ~Feb 2 2027): US fuel blockade
    since Jan 2026 (EO 14380) still in force; grid covers ~38% of evening
    demand (UNE Dec 14: 1,075 MW of 2,800 MW), outages of 24-30+ hours;
    talks confirmed in March but stalled -- Havana said Dec 16 there is "no
    dialogue of any kind"; prisoner releases ~50 (Mar), 2,000+ (Apr), 709
    pardons announced Dec 15; one confirmed Russian crude cargo all year
    (Mar 31); Rubio aid offer in May; US "regime change" goal stated; Raul
    Castro indicted (May 20 2026); US troops to Guantanamo for exercises
    reported Dec 16.

Cuba Rhetoric Tracker -- Inverted Pressure Model

UNLIKE standard outbound trackers (Iran, China, North Korea), Cuba is primarily
the SUBJECT of rhetoric rather than the producer. The analytical frame is three
questions answered simultaneously on every scan:

  1. Is the U.S. escalating pressure toward regime change, military action,
     or migration interdiction? How far is Washington actually willing to go?

  2. Is the Cuban regime stabilizing or fracturing under that pressure?
     Is G2 suppression working? Are dissident signals rising? Is economic
     collapse accelerating regime brittleness?

  3. Are Russia / China / Iran exploiting the friction to gain access
     (SIGINT station rumors, port visits, infrastructure, military delegations)?

Key contextual factors baked in:
  - Lourdes SIGINT station (closed 2001) reactivation rumors recurrent since 2023
  - Mariel Port -- potential PLAN deep-water access, Chinese port investment
  - ~11 million Cubans, largest population decline in Cuban history ongoing
  - Economic collapse: chronic blackouts, dollarization, tourism downturn
  - Migration: ~500k Cubans arrived US 2022-2024, Darien Gap secondary route
  - Regime transition risk: Diaz-Canel weak successor to Castros, opaque PCC
  - US policy: Trump II restored terror designation, remittance caps,
    OFAC actions, travel restrictions
  - Havana Syndrome unresolved -- possible Russian/Cuban SIGINT ties

ACTORS (9):
  us_government             -- WH/State/Treasury rhetoric toward Cuba
  us_sanctions_regulatory   -- OFAC, Commerce, Treasury specific actions
  us_military_posture       -- SOUTHCOM, GTMO, Coast Guard interdictions
  cuban_government          -- Diaz-Canel, PCC, Granma editorial line
  cuban_military_security   -- FAR, MININT, G2 posture
  cuban_dissidents          -- Opposition signals (INVERSE indicator)
  russia_cuba_axis          -- Kremlin-Havana signals
  china_cuba_axis           -- Beijing-Havana signals
  iran_cuba_axis            -- Tehran-Havana signals

COMPOSITE VECTORS (3):
  us_pressure        -- max(us_gov, us_sanc, us_mil)
  regime_fracture    -- max(cu_diss - cu_mil, 0)  [inverse: high diss + low suppress = fracture]
  adversary_access   -- max(ru_axis, cn_axis, ir_axis)

REDIS KEYS:
  Cache:         rhetoric:cuba:latest
  History:       rhetoric:cuba:history
  Cross-theater: rhetoric:crosstheater:fingerprints (READS + WRITES)
  Summary:       rhetoric:cuba:summary

ENDPOINTS:
  GET /api/rhetoric/cuba
  GET /api/rhetoric/cuba/summary
  GET /api/rhetoric/cuba/history

CROSS-THEATER:
  READS from russia, iran, china fingerprints for boost multipliers
  WRITES cuba fingerprint with migration_surge_signal for WHA spillover tracking

SOURCE STRATEGY:
  Primary RSS:  Granma, Cubadebate, Prensa Latina (state),
                14ymedio, Diario de Cuba, CiberCuba, ADN Cuba, CubaNet (dissident),
                Miami Herald Cuba beat (English),
                OFAC Recent Actions (US govt)
  GDELT:        eng, spa, rus, zho, fas -- multi-language (Spanish is CRITICAL)
  Bluesky:      Trump Truth Social mirror, State Dept, Rubio (deferred to Session B)

CHANGELOG:
  v1.0.0 (2026-04-20): Initial build -- 9-actor inverted model with three-question frame
  v1.1.0 (2026-07-23): SILENT-MISS SWEEP. (1) Accent-folding at match time --
                       Spanish sources write Raul/apagon/regimen and unaccented
                       keywords never matched them; fixed once for all keywords
                       via _fold(). (2) Diplomatic-rupture keyword set (charge
                       d'affaires visa attrition, persona non grata, mission
                       drawdown) -- an entire signal class that was absent.
                       (3) Repression set (arresto domiciliario, presos
                       politicos, detencion arbitraria) -- house arrest is the
                       regime's quietest tool and registered as silence.
                       (4) Reddit RUMINT reception layer WIRED -- was hardcoded
                       to [] so the reception dimension scored 0 every scan.
                       (5) Spanish source expansion (Marti Noticias, El Nuevo
                       Herald, Periodico Cubano, Infobae, topical sweep) + GDELT
                       Portuguese.
  v1.2.0 (2026-07-23): SLICE 2+3. elite_fracture.py wired -- palace/elite stress
                       measured separately from street fracture, with two inverse
                       components (continuity messaging; suppression running ahead
                       of the street). principal_cadence.py wired -- per-principal
                       learned appearance norms, corpus-health gated so a feed
                       outage cannot read as a vanished leadership. Neither feeds
                       the theatre score: street and palace are separate
                       instruments and their divergence is the finding.
  v1.3.0 (2026-07-23): SLICE 4. patron_axis.py wired -- Venezuela/Russia/China/
                       Iran/DPRK read from their OWN published cross-theater
                       fingerprints rather than a second copy of their vocabulary
                       maintained here. Assesses patron CAPACITY (a patron under
                       pressure is a lifeline at risk regardless of intent) and
                       fires the compound read when an oil-lifeline patron is
                       strained while Cuban scarcity is elevated. DPRK inverted
                       polarity carried through from source, not flattened.

COPYRIGHT 2025-2026 Asifah Analytics. All rights reserved.
"""

import os
import re
import json
import threading
import unicodedata
import time
import cuba_hold
import cuba_l4_acts
import cuba_strike_meaning
import cuba_us_ties
import cuba_us_acts
import strike_signs
import us_cuba_state
import requests
import xml.etree.ElementTree as ET
import urllib.parse
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from flask import jsonify, request

# Elite-fracture detector (v1.1.0 Slice 2) -- portable primitive.
# Answers a DIFFERENT question from regime_fracture: that vector measures the
# STREET (dissidents minus suppression), which by construction falls toward
# zero when repression rises. Elite/palace stress has the inverted signature --
# the street goes quiet precisely because the fight moved indoors.
try:
    from elite_fracture import compute_elite_fracture
    _ELITE_FRACTURE_AVAILABLE = True
except ImportError as e:
    print(f"[Cuba Rhetoric] WARNING: elite_fracture not available ({e})")
    _ELITE_FRACTURE_AVAILABLE = False

# Principal appearance cadence (v1.1.0 Slice 3). Elite-fracture can only see
# absence the press REMARKS on; this measures the appearance record itself and
# calls the break against each principal's own learned norm -- the same
# inversion used for claiming actors, where silence is the signal.
try:
    from principal_cadence import record_scan as _cadence_record, compute_cadence
    _CADENCE_AVAILABLE = True
except ImportError as e:
    print(f"[Cuba Rhetoric] WARNING: principal_cadence not available ({e})")
    _CADENCE_AVAILABLE = False

# Patron axis (v1.2.0 Slice 4). Reads the patron trackers' OWN published
# cross-theater fingerprints (Venezuela, Russia, China, Iran, DPRK) instead of
# maintaining a second copy of their vocabulary here. Emit once, consume many.
try:
    from patron_axis import compute_patron_axis
    _PATRON_AXIS_AVAILABLE = True
except ImportError as e:
    print(f"[Cuba Rhetoric] WARNING: patron_axis not available ({e})")
    _PATRON_AXIS_AVAILABLE = False

# Shared GDELT gateway (v1.4.0) -- serialises and paces GDELT access so the
# trackers on this backend stop competing with each other for it.
try:
    from gdelt_gateway import gdelt_fetch as _gw_fetch
    _GDELT_GATEWAY = True
except ImportError:
    print("[Cuba Rhetoric] gdelt_gateway not available -- using direct GDELT calls")
    _GDELT_GATEWAY = False


# v1.6.0 (Dec 6 2026): the new plumbing -- Russian, Chinese and Iranian state media
# are listed, never scored (Cuba's own state media is untouched: it IS the
# government's rhetoric this tracker reads); ripple chains and the standing
# unasked question ride on the payload.
try:
    from wha_discipline import split_voice, attach as _attach_discipline
    from wha_ripples import RIPPLES as _RIPPLES, UNASKED as _UNASKED, RIPPLES_AS_OF as _RIPPLES_AS_OF
except ImportError:                                   # pragma: no cover
    def split_voice(a): return list(a), []
    def _attach_discipline(result, **kw): return result
    _RIPPLES, _UNASKED, _RIPPLES_AS_OF = {}, {}, ''

# Shared evidence rules (v1.4.0). Fallbacks keep the tracker running if the
# module is missing -- but with the filters off, so deploy it.
try:
    from evidence_gate import (TripwireLedger, article_date, drop_stale, ladder_detect, outlet_of,
                               is_hedged, MAX_ARTICLE_AGE_DAYS)
    _EVIDENCE_GATE = True
except ImportError as e:
    print(f"[Cuba Rhetoric] WARNING: evidence_gate not available ({e}) -- evidence filters OFF")
    _EVIDENCE_GATE = False
    MAX_ARTICLE_AGE_DAYS = 10
    def drop_stale(a, max_age_days=10): return list(a), 0
    def outlet_of(a):
        s_ = a.get('source'); return str((s_.get('name') if isinstance(s_, dict) else s_) or 'unknown').lower()
    def is_hedged(t): return False
    def article_date(a): return None
    def ladder_detect(articles, ladder, max_signals=10, text_fn=None):
        lvl, sigs = 0, []
        for L in sorted(ladder, reverse=True):
            for ph in ladder[L]:
                for a in articles:
                    if ph in (text_fn(a) if text_fn else ''):
                        lvl = max(lvl, L); sigs.append({'phrase': ph, 'level': L, 'article': a.get('title', '')})
        return lvl, sigs[:max_signals]
    class TripwireLedger:
        def __init__(self): self._h = {}
        def add(self, tw, a, text=None): self._h.setdefault(tw, set()).add(outlet_of(a))
        def ids(self): return list(self._h)
        def result(self, tw):
            o = sorted(self._h.get(tw, ()))
            return {'grade': 'corroborated' if len(o) >= 2 else ('single_source' if o else 'none'),
                    'outlets': o, 'rumint_outlets': [], 'items': []}

# Signal interpreter (Red Lines + So What)
try:
    from cuba_signal_interpreter import (
        check_red_lines,
        build_so_what,
        build_historical_matches,
        build_top_signals,
        build_top_indicator,
        _score_rumint,
        MEANINGS as CUBA_MEANINGS,
    )
    _INTERPRETER_AVAILABLE = True
    try:
        from cuba_signal_interpreter import build_venezuela_pattern
    except ImportError:          # older interpreter on disk: run without the checklist
        build_venezuela_pattern = None
except ImportError as e:
    print(f"[Cuba Rhetoric] WARNING: cuba_signal_interpreter not available ({e})")
    _INTERPRETER_AVAILABLE = False

# v1.7.0 (Dec 21 2026): the forcible-regime-change scenario -- partner reactions in their own
# languages, US and Cuban signals, what sources say would follow. Optional.
try:
    from cuba_scenario_watch import (fetch_scenario_articles, build_cuba_scenario,
                                     build_top_signal as _scenario_top_signal, partner_brief as _partner_brief)
    _SCENARIO_AVAILABLE = True
except ImportError as e:
    print(f"[Cuba Rhetoric] WARNING: cuba_scenario_watch not available ({e})")
    _SCENARIO_AVAILABLE = False

# ── v2.1: Bluesky signal source (Trump Truth Social mirrors + USG accounts) ──
# Optional — tracker continues to function if import fails (graceful degradation).
try:
    from bluesky_signals_wha import fetch_bluesky_for_target as _fetch_bluesky_for_target
    _BLUESKY_AVAILABLE = True
    print("[Cuba Rhetoric] ✅ Bluesky module loaded (Trump Truth Social mirroring active)")
except ImportError as e:
    print(f"[Cuba Rhetoric] WARNING: bluesky_signals_wha not available ({e}) — Bluesky source disabled")
    _fetch_bluesky_for_target = None
    _BLUESKY_AVAILABLE = False

# ── v2.2: Telegram signal source (RU/CN/IR axis, US sanctions, regional OSINT) ──
# Optional — tracker continues to function if telethon or session is missing.
try:
    from telegram_signals_wha import fetch_telegram_signals_cuba as _fetch_telegram_cuba
    _TELEGRAM_AVAILABLE = True
    print("[Cuba Rhetoric] ✅ Telegram WHA module loaded")
except ImportError as e:
    print(f"[Cuba Rhetoric] WARNING: telegram_signals_wha not available ({e}) — Telegram source disabled")
    _fetch_telegram_cuba = None
    _TELEGRAM_AVAILABLE = False

# ── v2.3: Brave Search (multi-language tertiary fallback) ──
# Imports the Brave fetcher from app.py (the WHA backend's main module).
# Fires when GDELT+NewsAPI underperform. Critical for Spanish-language coverage
# of Cuban dissident media outlets that don't surface in English search.
# Dec 28 2026: app.py loads this file while it is still loading itself, so an import at the top
# failed at every start. The search is now fetched from app.py when a scan first needs it.
def _fetch_brave(query, **kw):
    from app import fetch_brave_news
    return fetch_brave_news(query, **kw)


_BRAVE_AVAILABLE = bool(os.environ.get('BRAVE_API_KEY'))
print("[Cuba Rhetoric] Brave Search backup: %s" % ('on' if _BRAVE_AVAILABLE else 'off, no key'))

# ────────────────────────────────────────────────────────────
# BUTTERFLY READER (Phase 6 cross-theater consumer — May 16, 2026)
# Reads full butterfly bundle (US fingerprint + jawboning signals + atomic
# signals NOT in shared crosstheater dict). LAYERS ON TOP of existing
# _apply_crosstheater_reads() which still handles Pattern A shared-dict
# boosts from RU/IR/CN. Non-overlapping by design.
# ────────────────────────────────────────────────────────────
try:
    from butterfly_proxy_wha import read_butterfly_signals_via_proxy
    BUTTERFLY_AVAILABLE = True
    print("[Cuba Rhetoric] ✅ Butterfly reader available (Phase 6 mode)")
except ImportError as e:
    BUTTERFLY_AVAILABLE = False
    read_butterfly_signals_via_proxy = None
    print(f"[Cuba Rhetoric] WARNING: butterfly_proxy_wha not available ({e})")


# ============================================
# CONFIG
# ============================================
UPSTASH_REDIS_URL   = os.environ.get('UPSTASH_REDIS_URL') or os.environ.get('UPSTASH_REDIS_REST_URL')
UPSTASH_REDIS_TOKEN = os.environ.get('UPSTASH_REDIS_TOKEN') or os.environ.get('UPSTASH_REDIS_REST_TOKEN')
NEWSAPI_KEY         = os.environ.get('NEWSAPI_KEY')
GDELT_BASE_URL      = 'https://api.gdeltproject.org/api/v2/doc/doc'

RHETORIC_CACHE_KEY  = 'rhetoric:cuba:latest'
HISTORY_KEY         = 'rhetoric:cuba:history'
SUMMARY_KEY         = 'rhetoric:cuba:summary'
CROSSTHEATER_KEY    = 'rhetoric:crosstheater:fingerprints'

RHETORIC_CACHE_TTL  = 12 * 3600
SCAN_INTERVAL_HOURS = 12

_rhetoric_running = False
_rhetoric_lock    = threading.Lock()


# ============================================
# ESCALATION LEVELS
# ============================================
ESCALATION_LEVELS = {
    0: {'label': 'Baseline',        'color': '#6b7280', 'description': 'Routine statements, no significant signals above noise'},
    1: {'label': 'Rhetoric',        'color': '#3b82f6', 'description': 'Standard rhetoric, formulaic warnings, routine diplomatic language'},
    2: {'label': 'Warning',         'color': '#f59e0b', 'description': 'Elevated signal tempo, escalatory language above baseline'},
    3: {'label': 'Confrontation',   'color': '#f97316', 'description': 'Named actions, explicit threat signals, sanctions designations, access agreements'},
    4: {'label': 'Coercion',        'color': '#ef4444', 'description': 'Hard-power posturing, military deployment, confirmed adversary access'},
    5: {'label': 'Active Conflict', 'color': '#dc2626', 'description': 'Kinetic action, regime collapse, confirmed SIGINT/base operational'},
}


# ============================================
# ACTORS (9)
# ============================================
# Note: keywords list is a starting set. Expand during tuning with live data.
# Rule of thumb: if a keyword does NOT help answer one of the three analytical
# questions, it does not belong in the ladder.

ACTORS = {

    # ============================================
    # GROUP A: INBOUND US PRESSURE ACTORS (3)
    # ============================================

    'us_government': {
        'name': 'U.S. Government',
        'flag': '🇺🇸',
        'icon': '🏛️',
        'color': '#2563eb',
        'role': 'WH / State / Treasury -- Political Rhetoric Toward Cuba',
        'description': (
            'US executive branch political rhetoric and policy language targeting Cuba. '
            'Watch for: regime change framing, terror designations, democracy/human rights '
            'language, Rubio statements (Cuban-American, direct signal source), Trump Cuba '
            'rhetoric, State Department briefings.'
        ),
        'keywords': [
            # Executive
            'trump cuba', 'biden cuba', 'white house cuba', 'us president cuba',
            'state department cuba', 'secretary of state cuba', 'rubio cuba',
            'marco rubio cuba', 'us ambassador cuba', 'us embassy havana',
            'us chief of mission havana',
            # Political framing
            'cuba regime change', 'cuba dictatorship', 'cuban communist regime',
            'cuba human rights', 'cuba political prisoners', 'cuba repression',
            'cuba free elections', 'cuba democracy', 'cuba freedom',
            # Designations & policy
            'cuba state sponsor of terrorism', 'cuba terror list',
            'cuba national security', 'cuba threat', 'cuba policy review',
            'cuba national security memorandum',
            # Policy instruments
            'cuba sanctions bill', 'cuba congress', 'cuba legislation',
            'cuba-related executive order',
            # v1.4.0: the 2026 fuel blockade (EO 14380, Jan 29 2026)
            'fuel blockade', 'oil blockade', 'energy blockade', 'blockade on cuba',
            'blockade of cuba', 'bloqueo energetico', 'bloqueo petrolero', 'cerco energetico',
            'executive order 14380', 'tariffs on countries that supply oil to cuba',
            'us cuba talks', 'conversaciones cuba estados unidos', 'dialogo cuba estados unidos',
            'raul castro indicted', 'acusacion contra raul castro',
            # Spanish equivalents
            'estados unidos cuba', 'washington cuba', 'gobierno cuba estados unidos',
            'casa blanca cuba', 'departamento de estado cuba',
            'rubio declara cuba', 'trump declara cuba',
            # Western coalition pressure (amplifies US pressure vector)
            'canciller aleman', 'german chancellor',
            'merz cuba', 'friedrich merz',
            'eu cuba', 'union europea cuba',
            'germany condemns cuba', 'eu condemns cuba',
            'european parliament', 'european council',
            'uk cuba', 'canada cuba',
            'france cuba', 'spain cuba regime',
            # Broader democracy framing
            'cuba democratic transition', 'cuba political reform',
            'cuba opening', 'cuba human rights',
            'cuba civil liberties',
        ],
        'baseline_statements_per_week': 15,
        'tripwires': [
            'trump threatens cuba',
            'us warns cuba',
            'us calls for cuba regime change',
            'us reviews cuba policy',
            'rubio cuba ultimatum',
            'us breaks diplomatic relations cuba',
        ],
    },

    'us_sanctions_regulatory': {
        'name': 'U.S. Sanctions & Regulatory',
        'flag': '🇺🇸',
        'icon': '⚖️',
        'color': '#1e40af',
        'role': 'OFAC / Commerce / Treasury -- Specific Regulatory Actions',
        'description': (
            'Named sanctions, designations, and regulatory actions (distinct from rhetoric). '
            'Watch for: OFAC SDN additions, remittance caps, travel restrictions, Helms-Burton '
            'Title III activations, GAESA/CIMEX designations, secondary sanctions.'
        ),
        'keywords': [
            # OFAC actions
            'ofac cuba', 'treasury cuba sanctions', 'sdn list cuba',
            'cuba sanctions designation', 'cuba blocking order',
            'cuba sanctions list', 'cuba sanctions update',
            # Remittance
            'cuba remittance cap', 'cuba remittance restriction', 'western union cuba',
            'cuba remittance ban', 'cuba money transfer',
            # Travel
            'cuba travel ban', 'cuba travel restriction', 'us travel warning cuba',
            'cuba people-to-people travel', 'cuba tourism ban',
            # Trade/business
            'cuba embargo', 'helms-burton', 'title iii cuba', 'helms burton title iii',
            'commerce department cuba', 'cuba export control',
            'cuba trade restriction',
            # Terror list
            'cuba state sponsor of terrorism', 'cuba sstl',
            'cuba terror designation', 'cuba terror list',
            # Actions against specific entities
            'cimex sanctions', 'gaesa sanctions', 'cuba military holding',
            'gaesa designation', 'cimex designation',
            # Spanish
            'sanciones cuba', 'lista negra cuba', 'embargo estados unidos cuba',
            'lista sdn cuba', 'restricciones remesas cuba',
        ],
        'baseline_statements_per_week': 8,
        'tripwires': [
            'new cuba sanctions',
            'cuba added to sdn list',
            'cuba remittance ban',
            'helms burton title iii activated',
            'secondary sanctions cuba',
        ],
    },

    'us_military_posture': {
        'name': 'U.S. Military Posture',
        'flag': '🇺🇸',
        'icon': '⚓',
        'color': '#0891b2',
        'role': 'SOUTHCOM / GTMO / Coast Guard -- Kinetic / Hard Posture',
        'description': (
            'US military and law-enforcement posture toward Cuba. Watch for: SOUTHCOM exercises '
            'in Caribbean, GTMO reinforcement signals, Coast Guard interdiction tempo (migration '
            'indicator), US naval presence Florida Straits, military contingency discussions.'
        ),
        'keywords': [
            # SOUTHCOM
            'southcom cuba', 'southern command cuba', 'southcom commander cuba',
            'southcom exercise caribbean', 'southcom posture cuba',
            'southcom caribbean', 'ussouthcom cuba',
            # Guantanamo
            'guantanamo bay', 'gtmo cuba', 'guantanamo naval station',
            'guantanamo exercise', 'gtmo expansion', 'guantanamo migrants',
            'guantanamo migrant processing', 'gtmo facility',
            # Coast Guard (migration interdiction)
            'coast guard cuba', 'cuba migrant interdiction', 'cuba maritime',
            'cuban rafters intercepted', 'florida straits coast guard',
            'cuba migrants intercepted', 'uscg cuba',
            'coast guard havana', 'florida straits migration',
            # Naval
            'us navy caribbean', 'us destroyer cuba', 'us navy gulf mexico',
            'us military exercise cuba', 'us forces caribbean',
            'us naval presence caribbean', 'us warship caribbean',
            # Drone threat from Cuba (v1.1 — May 17, 2026 — Axios disclosure)
            'cuba 300 drones', 'cuba military drones', 'cuba drone threat',
            'cuba drones russia iran', 'cuba attack drones', 'cuba drone fleet',
            'cuba drone arsenal', 'cuba drone capability', 'cuba drone buildup',
            'cuba drone warfare', 'cuba shahed', 'cuba mohajer', 'cuba geran',
            'guantanamo drone threat', 'guantanamo drone attack',
            'key west drone threat', 'key west drone attack',
            'drone strike guantanamo', 'drone strike key west',
            'cuba drone strike us', 'cuba pretext military action',
            'cuba pretext for military action', 'pretext drone cuba',
            'ratcliffe cuba', 'ratcliffe havana', 'cia director cuba visit',
            'cia director havana', 'ratcliffe ultimatum cuba',
            'brothers to the rescue indictment', 'raul castro indictment',
            'castro indictment unsealed', 'doj indictment castro',
            'cuban officials drone plans', 'cuba drone discussions',
            'cuban drones stashed', 'drones strategic locations cuba',
            'iranian military advisers cuba', 'iranian advisers havana',
            'iranian advisers cuba', 'cuba learning iran tactics',
            'cuba iran resistance tactics', 'cuba drone tactics ukraine',
            # Counter-drone US posture
            'mq-4c triton cuba', 'triton cuban coast', 'triton bay of pigs',
            'flex 2026 exercise', 'us counter-drone key west',
            'navy counter-drone caribbean', 'us counter-drone cuba',
            'us drone reconnaissance cuba', 'us intel flights cuba',
            'us reconnaissance cuban coast',
            # US officials on the drone threat
            'hegseth cuba', 'hegseth drone cuba', 'hegseth caribbean drone',
            'diaz-balart cuba', 'diaz-balart drone cuba',
            'diaz-balart hegseth cuba', 'rubio failed state cuba',
            'rubio 90 miles cuba',
            # Spanish equivalents (Spanish-language press WILL cover this)
            'marina estados unidos cuba', 'guardia costera cuba',
            'southcom ejercicio caribe', 'base guantanamo',
            'drones cuba', 'cuba 300 drones militares', 'amenaza drones cuba',
            'cuba drones rusia iran', 'drones ataque cuba',
            'ratcliffe cuba', 'ratcliffe la habana', 'cia visita cuba',
            'acusacion raul castro', 'pretexto accion militar cuba',
            'asesores militares iranies cuba', 'asesores iranies habana',
            'soldados cubanos ucrania', 'cubanos lucharon ucrania',
        ],
        'baseline_statements_per_week': 5,
        'tripwires': [
            'us warship cuba',
            'gtmo reinforcement',
            'coast guard surge cuba',
            'southcom cuba contingency',
            'us naval blockade cuba',
            'us forces caribbean deployment',
            # Drone-threat tripwires (v1.1 — kinetic-precursor signals)
            'cuba 300 drones',
            'cuba drone strike us',
            'cuba pretext for military action',
            'ratcliffe ultimatum cuba',
            'raul castro indictment unsealed',
            'iranian military advisers cuba',
            'cuban officials drone plans guantanamo',
            'us strike cuba contingency',
            'us military action cuba',
        ],
    },

    # ============================================
    # GROUP B: CUBAN REGIME RESPONSE ACTORS (3)
    # ============================================

    'cuban_government': {
        'name': 'Cuban Government',
        'flag': '🇨🇺',
        'icon': '🏛️',
        'color': '#dc2626',
        'role': 'Diaz-Canel / PCC / MINREX -- Regime Political Line',
        'description': (
            'Cuban regime rhetoric -- defensive framing, anti-imperialist language, '
            'diplomatic posture. Watch for: Diaz-Canel speeches, Granma editorial shifts, '
            'MINREX statements, UN ambassador posture, "bloqueo" framing intensification, '
            'mobilization rhetoric.'
        ),
        'keywords': [
            # Leadership
            'diaz-canel', 'miguel diaz-canel', 'diaz canel',
            'cuba president', 'presidente cuba',
            'raul castro', 'esteban lazo', 'manuel marrero',
            'cuba prime minister', 'primer ministro cuba',
            'cuba foreign minister', 'bruno rodriguez cuba', 'bruno rodriguez parrilla',
            'cuba parliament', 'asamblea nacional cuba',
            # Party
            'communist party cuba', 'partido comunista cuba', 'pcc cuba',
            'central committee cuba', 'comite central cuba',
            # Official media
            'granma editorial', 'granma cuba', 'prensa latina cuba',
            'cubadebate', 'juventud rebelde', 'trabajadores cuba',
            # Framing
            'cuba sovereignty', 'cuba revolution', 'cuba anti-imperialist',
            'cuba blockade', 'cuba us aggression', 'cuba resistance',
            'bloqueo yankee', 'injerencia estados unidos cuba',
            'cuba victima', 'soberania cubana',
            'revolucion cubana', 'imperialismo yanqui cuba',
            # Diplomatic
            'cuba foreign ministry', 'minrex cuba', 'cuba un ambassador',
            'cuba condemns us', 'cuba rejects us',
            'cuba recalls ambassador', 'cuba summons ambassador',
            # Spanish
            'presidente cuba', 'gobierno cuba declara', 'cancilleria cuba',
            'revolucion cubana', 'bloqueo economico cuba',
            'cuba denuncia estados unidos',
            # Bilateral engagement (regime diplomatic posture)
            'reunion delegacion', 'delegacion ee.uu.', 'delegacion eeuu',
            'cuba dialogo', 'minrex reunion',
            'cuba conversacion', 'cuba negociacion',
            'cuba diplomatica', 'delegacion estadounidense',
            'la habana confirma', 'cuba recibe delegacion',
            # Crisis denial patterns (regime spin indicator)
            'cuba niega', 'cuba desmiente', 'cuba rechaza',
            'niega que', 'rechaza denuncia',
            # Additional official voice patterns
            'la habana responde', 'la habana condena', 'la habana rechaza',
            'cuba exige', 'cuba advierte',
            # ── v1.1.0 DIPLOMATIC-RUPTURE SET (Jul 23 2026) ──────────────────
            # Squeezing out the US mission by visa attrition is a rupture move
            # that never says "rupture". Refusing to renew the charge d'affaires'
            # accreditation forces a post vacancy without a formal expulsion --
            # deniable, gradual, and previously invisible to this tracker.
            'charge d\'affaires', 'chargé d\'affaires', 'encargado de negocios',
            'jefe de mision', 'jefe de la mision de estados unidos',
            'persona non grata', 'persona no grata',
            'visa denegada', 'niega visa', 'no renovar la visa',
            'retiro de visa', 'revocacion de visa', 'visa no renovada',
            'expulsion diplomatica', 'expulsa diplomaticos',
            'reduccion de personal diplomatico', 'retiro de personal diplomatico',
            # Spanish headlines favour the VERB form over the noun -- caught by
            # the build test: 'retira personal diplomatico' was missed while
            # 'retiro de personal diplomatico' matched. Carry both voices.
            'retira personal diplomatico', 'retira a su personal',
            'reduce personal diplomatico', 'evacua su embajada',
            'suspende operaciones consulares', 'cierra su embajada',
            'embajada de estados unidos en la habana', 'us embassy havana',
            'seccion de intereses', 'suspende servicios consulares',
            'llama a consultas al embajador', 'retira a su embajador',
        ],
        'baseline_statements_per_week': 20,
        'tripwires': [
            'diaz-canel mobilizes',
            'cuba state of emergency',
            'cuba breaks diplomatic relations',
            'cuba ambassador recalled',
            'declara persona non grata',
            'expulsa al encargado de negocios',
            'cierre de la embajada de estados unidos',
            'cuba martial law',
            'cuba emergency powers',
        ],
    },

    'cuban_military_security': {
        'name': 'Cuban Military & Security',
        'flag': '🇨🇺',
        'icon': '🪖',
        'color': '#991b1b',
        'role': 'FAR / MININT / G2 -- Coercive Apparatus',
        'description': (
            'Regime security forces: FAR (army), MININT (interior ministry), G2 (state security). '
            'Watch for: protest suppression intensity, mass arrests, Boinas Negras deployments, '
            'military exercises, mobilization against dissidents. Crossing from MININT-only to '
            'FAR deployment against civilians = major red line.'
        ),
        'keywords': [
            # Military
            'cuban armed forces', 'far cuba', 'fuerzas armadas cuba',
            'cuba ministry of interior', 'minint cuba',
            'cuba general lopez-calleja', 'cuban generals',
            'cuban military command', 'cuba defense minister',
            'general alvaro lopez miera', 'cuba military leadership',
            # Security services
            'g2 cuba', 'cuban intelligence', 'cuban state security',
            'seguridad del estado cuba', 'dsi cuba',
            'cuban secret police', 'cuban counterintelligence',
            # Protest suppression
            'cuba protest crackdown', 'cuba arrests protesters',
            'cuba black berets', 'boinas negras cuba',
            'cuba dissident detention', 'cuba political prisoner',
            'cuba rapid response brigade', 'brigada de respuesta rapida',
            'cuba mass arrests', 'represion cuba',
            'cuba detention protesters', 'cuba jailed dissidents',
            # Military exercises
            'cuba military exercise', 'bastion exercise cuba',
            'cuba mobilization', 'cuba military drill',
            'ejercicio bastion cuba', 'cuba war games',
            # Cyber
            'cuba cyber operation', 'cuba hacking', 'cuban intelligence operation',
            'cuba state hacking', 'cuba cyber attack',
            # ── v1.1.0 REPRESSION / DETENTION SET (Jul 23 2026) ──────────────
            # House arrest is the regime's preferred pre-emptive tool: it
            # suppresses without producing arrest photographs. Absent entirely
            # before this build, so a wave of them registered as quiet.
            'arresto domiciliario', 'arrestos domiciliarios', 'house arrest',
            'prisionero politico', 'prisioneros politicos', 'political prisoner',
            'detencion arbitraria', 'detenciones arbitrarias', 'arbitrary detention',
            'regulado', 'regulados', 'regulacion migratoria',
            'citacion policial', 'interrogatorio seguridad del estado',
            'acoso policial', 'vigilancia domiciliaria', 'cerco policial',
            'preso de conciencia', 'presos de conciencia',
            'juicio sumario', 'condena a disidente', 'sentencia a opositor',
        ],
        'baseline_statements_per_week': 5,
        'tripwires': [
            'cuba deploys troops',
            'cuba arrests dissidents mass',
            'ola de arrestos domiciliarios',
            'detencion masiva de opositores',
            'cuba bastion exercise',
            'cuba military mobilization',
            'far deployed cuba',
            'cuba army street',
        ],
    },

    'cuban_dissidents': {
        'name': 'Cuban Dissidents',
        'flag': '🇨🇺',
        'icon': '✊',
        'color': '#f59e0b',
        'role': 'Opposition / Diaspora / Civil Society -- INVERSE INDICATOR',
        'description': (
            'INVERSE INDICATOR: high dissident activity = weaker regime, not stronger Cuba. '
            'This actor feeds into regime_fracture_level as "high diss - low suppression = '
            'fracture." Watch for: protest waves, 11J anniversaries, San Isidro movement, '
            'independent media signal, diaspora mobilization, named dissident arrests/releases.'
        ),
        'keywords': [
            # Movements & protests
            'cuba protest', 'protesta cuba', '11 julio cuba', '11j cuba',
            'cuba manifestacion', 'cuba civil unrest', 'patria y vida',
            'cuba san isidro', 'movimiento san isidro',
            'cuba uprising', 'cuba street protest',
            'cuba demonstrations', 'cuba nationwide protest',
            # Figures
            'jose daniel ferrer', 'oscar elias biscet', 'guillermo farinas',
            'ladies in white', 'damas de blanco',
            'yoani sanchez', 'luis manuel otero alcantara',
            'maykel osorbo', 'el funky',
            'carolina barrero', 'julio cesar alfonso',
            # Organizations
            'cuba decide', 'comision cubana derechos humanos',
            'observatorio cubano derechos humanos',
            'unpacu cuba', 'patriotic union cuba',
            'cuban commission human rights',
            # Diaspora
            'cuban american national foundation', 'fnca cuba',
            'cuba diaspora', 'miami cuban', 'cuban exile',
            'cuban-american community', 'little havana',
            # Independent media -- v1.4.0: outlet NAMES removed (every article
            # from those outlets matched its own byline). Journalist harassment
            # is kept as an activity signal.
            'independent journalist cuba', 'periodista independiente cuba',
            'reportero detenido cuba',
            # Signals
            'cuba defector', 'cuba dissident released', 'cuba dissident jailed',
            'cuba prisoner of conscience',
            # v1.4.0: economic-collapse, healthcare, conscription and "regime critic"
            # vocabulary REMOVED from this actor -- blackout and scarcity stories
            # were counting as dissent, which is how blackout coverage became
            # "regime fracture L4". Scarcity is read by CIVILIAN_PRESSURE_TRIGGERS;
            # critic voices are commentary, not activity. Independent-outlet NAMES
            # were removed from the media group above for the same reason.
            'detenidos tras protesta', 'protesters detained cuba', 'cacerolazo',
            'protesta por apagones', 'protest over blackouts', 'protestas en santiago de cuba',
        ],
        'baseline_statements_per_week': 10,
        'tripwires': [
            'cuba nationwide protests',
            'cuba general strike',
            'cuba regime collapse',
            'cuba defectors mass',
            'cuba uprising',
            'cuba revolution 2.0',
        ],
    },

    # ============================================
    # GROUP C: ADVERSARY EXPLOITATION ACTORS (3)
    # ============================================

    'russia_cuba_axis': {
        'name': 'Russia-Cuba Axis',
        'flag': '🇷🇺',
        'icon': '🤝',
        'color': '#7c3aed',
        'role': 'Kremlin-Havana Cooperation Signals',
        'description': (
            'Russian access, military presence, and economic support signals in Cuba. '
            'Watch for: Lourdes SIGINT rumors, Russian warship Caribbean visits, Lavrov/Medvedev '
            'Cuba visits, Rosneft oil shipments, ruble cooperation, intelligence signals. '
            'Lourdes reactivation would be Category 5.'
        ),
        'keywords': [
            # Diplomatic
            'russia cuba', 'rusia cuba', 'putin cuba', 'medvedev cuba',
            'lavrov cuba visit', 'lavrov havana', 'russia foreign minister cuba',
            'rosneft cuba', 'russian delegation cuba',
            'russia cuba agreement', 'russia cuba mou',
            'russia cuba partnership', 'russia cuba cooperation',
            # Military / SIGINT
            'lourdes cuba', 'lourdes sigint', 'lourdes station cuba',
            'lourdes reactivation', 'lourdes listening post',
            'bejucal cuba russia', 'russian sigint cuba', 'russian signals cuba',
            'russian submarine cuba', 'russian warship cuba', 'russian naval cuba',
            'admiral gorshkov cuba', 'russia black sea fleet cuba',
            'russian navy caribbean', 'russian fleet cuba',
            # Energy / economic
            'russia oil cuba', 'russia tanker cuba', 'russia cuba oil shipment',
            'russian tanker', 'russian oil tanker', 'petrolero ruso', 'tanquero ruso',
            'russia cuba financial', 'russia cuba ruble',
            'russia cuba economy', 'rosneft havana',
            'russia cuba credit', 'russia cuba loan',
            'russia cuba fuel', 'russia cuba energy',
            # Intelligence
            'russia cuba espionage', 'russian intelligence cuba',
            'gru cuba', 'svr cuba', 'russian spies cuba',
            # Cuban-soldiers-Ukraine pipeline (v1.1 — May 17 — Axios + AP)
            'cuban soldiers ukraine', 'cuban fighters ukraine',
            'cubans fighting russia ukraine', 'cubans russian army',
            '5000 cuban soldiers ukraine', 'cuba ukraine 5000',
            'cuban mercenaries ukraine', 'cuba mercenaries russia',
            'cuban recruits russia', '$25000 cuban soldier',
            'russia pays cuba soldiers', 'russia 25000 per soldier',
            'putin meat grinder cuban', 'cuban recruits ukraine',
            'cuba russia military labor', 'cuba foreign legion russia',
            'cuban troops russia ukraine', 'cuban veterans ukraine',
            # Drone transfer pipeline (v1.1)
            'russia cuba drone transfer', 'russia cuba drone shipment',
            'russia drone supply cuba', 'russia drones to cuba',
            'geran-2 cuba', 'geran cuba', 'russian shahed cuba',
            'russia drone pipeline cuba', 'russia military equipment cuba',
            'cuba seeks more drones russia', 'cuba sought drones russia',
            'russia cuba drone agreement', 'russia exports drones cuba',
            'rosneft cuba drone', 'russia cuba weapons transfer',
            # Russian-language
            'Куба Россия', 'Россия Куба визит', 'Путин Куба',
            'Лавров Куба', 'Росснефть Куба',
            'кубинцы Украина', 'кубинские солдаты',
            'дроны Куба', 'Геран Куба',
            # Spanish (high-volume Cuban press coverage of Russia relations)
            'rusia a cuba', 'rusia donacion cuba', 'petroleo donado por rusia',
            'petroleo ruso cuba', 'petroleo rusia cuba',
            'rusia envia cuba', 'rusia ayuda cuba', 'rusia apoyo cuba',
            'cooperacion rusia cuba', 'rusia entrega cuba',
            'acuerdo rusia cuba', 'moscu cuba', 'kremlin cuba',
            'visita rusa cuba', 'delegacion rusa cuba',
            'combustible ruso cuba', 'gas licuado rusia',
            'putin habana', 'lavrov habana',
            'buque ruso cuba', 'buque guerra ruso cuba',
            'submarino ruso cuba',
        ],
        'baseline_statements_per_week': 3,
        'tripwires': [
            'russian warship docked cuba',
            'lourdes reactivated',
            'russia cuba defense pact',
            'russian troops cuba',
            'russian submarine havana',
            'lourdes sigint operational',
        ],
    },

    'china_cuba_axis': {
        'name': 'China-Cuba Axis',
        'flag': '🇨🇳',
        'icon': '🤝',
        'color': '#be185d',
        'role': 'Beijing-Havana Access & Investment Signals',
        'description': (
            'Chinese access, SIGINT, port investment, and infrastructure signals in Cuba. '
            'Watch for: spy base reporting (WSJ 2023 pattern), PLAN warship visits to Mariel, '
            'Huawei/ZTE infrastructure, BRI inclusion, Xi/Wang Yi Cuba visits. PLAN Mariel '
            'visit = Category 5.'
        ),
        'keywords': [
            # Diplomatic
            'china cuba', 'xi jinping cuba', 'wang yi cuba',
            'china ambassador havana', 'chinese delegation cuba',
            'china cuba partnership', 'china cuba cooperation',
            'belt and road cuba', 'bri cuba', 'china cuba agreement',
            'china cuba strategic partnership',
            # SIGINT (WSJ 2023 reporting)
            'china spy base cuba', 'china sigint cuba', 'chinese listening post cuba',
            'bejucal china', 'wsj cuba china spy',
            'china listening station cuba', 'china signals cuba',
            'china eavesdropping cuba',
            # Military
            'china plan cuba', 'chinese navy cuba', 'plan warship cuba',
            'chinese military cuba', 'china cuba military training',
            'china warship caribbean', 'pla navy cuba',
            'chinese fleet cuba',
            # Infrastructure
            'mariel port china', 'china cuba port', 'china cuba railway',
            'huawei cuba', 'zte cuba', 'china cuba telecom',
            'china cuba 5g', 'china cuba infrastructure',
            'china cuba fiber optic', 'cofco cuba',
            # Economic
            'china cuba loan', 'china cuba credit', 'china cuba debt',
            'china cuba tourism', 'china cuba trade',
            'china cuba investment', 'china cuba finance',
            # Chinese-language
            '中国古巴', '习近平古巴', '古巴外交',
            '中古关系', '王毅古巴',
            # Spanish (Cuban press coverage of China relations)
            'china a cuba', 'china cuba', 'china entrega cuba',
            'china ayuda cuba', 'cooperacion china cuba',
            'acuerdo china cuba', 'pekin cuba', 'beijing cuba',
            'delegacion china cuba', 'visita china cuba',
            'inversion china cuba', 'credito chino cuba',
            'puerto mariel china', 'buque chino cuba',
            'xi jinping habana', 'wang yi habana',
        ],
        'baseline_statements_per_week': 2,
        'tripwires': [
            'china spy base cuba confirmed',
            'plan warship mariel',
            'xi visits cuba',
            'china cuba defense agreement',
            'china naval base cuba',
            'chinese warship havana',
        ],
    },

    'iran_cuba_axis': {
        'name': 'Iran-Cuba Axis',
        'flag': '🇮🇷',
        'icon': '🤝',
        'color': '#059669',
        'role': 'Tehran-Havana IRGC / Oil / Proxy Signals',
        'description': (
            'Iranian access signals in Cuba. Sparser than RU/CN but strategically significant. '
            'Watch for: IRGC delegations, Iranian oil tanker destinations, Pezeshkian/Khamenei '
            'statements on Cuba, Hezbollah Cuba activity, Iran-Cuba MOUs. Iran tanker '
            'dockings = recurring pattern since 2020.'
        ),
        'keywords': [
            # Diplomatic
            'iran cuba', 'raisi cuba', 'pezeshkian cuba',
            'iran cuba delegation', 'iran cuba agreement',
            'khamenei cuba', 'iran foreign minister cuba',
            'iran president cuba', 'iran cuba cooperation',
            'iran cuba visit',
            # IRGC
            'irgc cuba', 'quds force cuba', 'iran revolutionary guard cuba',
            'iran military cuba', 'iran defense cuba',
            'irgc havana', 'quds force caribbean',
            # Oil & economic
            'iran oil cuba', 'iran tanker cuba', 'iran cuba oil shipment',
            'iran cuba fuel', 'iran cuba petroleum',
            'iran cuba economy', 'iran cuba trade',
            'iranian tanker havana', 'iran crude cuba',
            'iran venezuela cuba',  # often triangulated
            # Proxy / hezbollah
            'hezbollah cuba', 'iran proxy cuba', 'iran latin america',
            'hezbollah latin america',
            # Iranian military advisers in Cuba (v1.1 — May 17 — Axios)
            'iranian military advisers cuba', 'iranian advisers havana',
            'iranian advisers cuba', 'irgc advisers cuba',
            'iranian military presence cuba', 'iran military trainers cuba',
            'iranian engineers cuba', 'iran drone trainers cuba',
            'cuba learning iran tactics', 'cuba iran resistance tactics',
            'cuba intelligence iran tactics', 'cuban officials learn iran',
            # Iranian drone pipeline Cuba (Shahed/Mohajer)
            'shahed cuba', 'shahed-136 cuba', 'iran shahed cuba',
            'mohajer cuba', 'mohajer-6 cuba', 'iran mohajer cuba',
            'iran drone transfer cuba', 'iran drones to cuba',
            'iran exports drones cuba', 'iran cuba drone shipment',
            'iran cuba drone pipeline', 'iran cuba drone agreement',
            'iran weapons transfer cuba', 'iran military equipment cuba',
            # Venezuela-pipeline references (VZ-aware sprinkle per user guidance)
            'mohajer venezuela', 'mohajer-6 venezuela',
            'venezuela iranian engineers', 'iran venezuela drone assembly',
            'iran venezuela cuba pipeline', 'venezuela cuba drone',
            'venezuela mohajer line', 'iranian drone line venezuela',
            # Persian-language
            'ایران کوبا', 'کوبا تهران', 'رئیسی کوبا',
            'پزشکیان کوبا', 'خامنه‌ای کوبا',
            'شاهد کوبا', 'مهاجر کوبا', 'سپاه کوبا',
            # Spanish (Cuban press coverage of Iran relations)
            'iran a cuba', 'iran cuba', 'iran entrega cuba',
            'iran ayuda cuba', 'cooperacion iran cuba',
            'acuerdo iran cuba', 'teheran cuba',
            'delegacion irani cuba', 'visita irani cuba',
            'petroleo irani cuba', 'buque irani cuba',
            'tanquero irani cuba',
        ],
        'baseline_statements_per_week': 1,
        'tripwires': [
            'iran tanker cuba docked',
            'irgc cuba presence',
            'iran cuba defense pact',
            'hezbollah cuba cell',
            'iran warship cuba',
            'quds force havana',
        ],
    },
}


# ============================================
# COMPOSITE VECTOR TRIGGERS
# ============================================
# Unlike Russia's 5 vectors (nuclear/ground_ops/nato_flank/arctic/hybrid),
# Cuba uses 3 composite vectors that map to the three analytical questions.
# These are COMPUTED from actor escalation levels (see _compute_vectors below)
# rather than keyword-scored directly -- so this section is mostly documentation.
#
# us_pressure      = max(us_gov.level, us_sanc.level, us_mil.level)
# regime_fracture  = max(cu_diss.level - cu_mil.level, 0)
# adversary_access = max(ru_axis.level, cn_axis.level, ir_axis.level)

# ════════════════════════════════════════════════════════════════
# BIDIRECTIONAL MIGRATION (v2.1 — Yemen pattern applied to Cuba)
# ════════════════════════════════════════════════════════════════
# Cuba is the canonical case for this pattern:
#   OUTBOUND (Cuba → US/Mexico) = escalatory — economic collapse signal
#   RETURN  (deportees / repatriated) = de-escalatory — normalization signal
#
# Net modifier added to score. Both flows tracked independently so dashboards
# can show "Mixed Flows" when deportations + ongoing exodus happen simultaneously.

MIGRATION_OUT_TRIGGERS = {
    5: [  # Mass exodus — Mariel-scale
        'mariel boatlift', 'cuban rafter crisis', 'mass exodus cuba',
        'éxodo masivo cuba', 'éxodo cubano',
        'cuban migration crisis', 'florida overwhelmed cubans',
        'coast guard mass interdiction',
    ],
    4: [  # Significant outbound flow
        'cuban migrants surge', 'cubans flee', 'cubans leaving',
        'éxodo cubano masivo', 'salida masiva cuba',
        'cubans cross darién', 'cubans through nicaragua',
        'cubans through mexico', 'cuban migrants mexico border',
        'parole program cuba surge',
    ],
    3: [  # Notable outbound movement
        'cuban migrants increase', 'cubans flee to florida',
        'florida straits crossing', 'rafter intercepted',
        'cuba migration up', 'cuban arrivals border',
        'migrantes cubanos', 'balseros',
    ],
    2: [  # Awareness / monitoring
        'cuban migrant', 'cuban refugee', 'cuban arrival',
        'cuban exodus', 'éxodo', 'migración cubana',
        'cuban parole program',
    ],
    1: [  # Background mention
        'cuba migration', 'cuban diaspora flow',
        'florida cuban arrival',
    ],
}

MIGRATION_RETURN_TRIGGERS = {
    5: [  # Mass return / large-scale repatriation
        'mass deportation cuba', 'large repatriation cuba',
        'masiva repatriación cuba', 'cuban deportation flights',
        'cubans deported back', 'us mass deportation cuba',
    ],
    4: [  # Significant return / repatriation activity
        'cuba accepts deportees', 'cuba accepts repatriation',
        'cubans deported', 'deportation flight havana',
        'repatriated to cuba', 'devueltos a cuba',
        'us cuba deportation agreement', 'havana accepts returns',
    ],
    3: [  # Notable return / pattern shift
        'cubans returning', 'voluntary return cuba',
        'cubans go home', 'cuba return migration',
        'reintegration cuba',
    ],
    2: [  # Awareness / early signals
        'cuba return planning', 'cuba reintegration',
        'cuba return assistance',
    ],
    1: [  # Background return mention
        'cuba return', 'returnees cuba',
    ],
}


# ════════════════════════════════════════════════════════════════
# CIVILIAN PRESSURE INDEX (v2.1 — Cuba-specific)
# ════════════════════════════════════════════════════════════════
# Cuba's stability is fundamentally about civilian infrastructure, not military
# escalation. Tracks blackouts, oil supply, food/medicine scarcity, currency
# collapse — what's actually breaking on the ground.
#
# DOES NOT FEED INTO RHETORIC SCORE. Tracked separately and displayed on the
# stability page. Eventually rolls into the front-page Pressure Index.

CIVILIAN_PRESSURE_TRIGGERS = {
    5: [  # Catastrophic infrastructure failure
        'national grid collapse', 'island-wide blackout',
        'apagón nacional', 'apagón general',
        'colapso del sistema eléctrico', 'colapso eléctrico nacional',
        'famine cuba', 'hambruna cuba', 'starvation cuba', 'hambruna en cuba',
        'cuba currency collapse', 'peso colapso', 'colapso del peso cubano',
        'medical system collapsed cuba', 'hospitales cerrados',
        'sistema de salud colapsado', 'colapso sanitario',
        'people dying of hunger', 'gente muriendo de hambre',
    ],
    4: [  # Severe rolling crises
        'rolling blackouts cuba', 'apagones rotativos', 'apagones programados',
        '20 hour blackout', '18 hour blackout', '16 hour blackout',
        'apagón de 20 horas', 'apagón de 18 horas', 'apagón de 16 horas',
        'apagón de 12 horas', 'apagón prolongado',
        'corte eléctrico prolongado', 'corte de luz prolongado',
        'fuel ration cuba', 'racionamiento combustible', 'racionamiento de combustible',
        'food ration crisis', 'cartilla agotada', 'libreta agotada',
        'medicine shortage critical', 'desabastecimiento medicinas',
        'desabastecimiento de medicinas', 'crisis de medicamentos',
        'no insulin cuba', 'no antibiotics cuba',
        'sin insulina', 'sin antibióticos',
        'cuba runs out of fuel', 'gasoline shortage cuba', 'sin gasolina',
        'electricity rationing cuba', 'racionamiento eléctrico',
        'sabotaje subestación', 'robar aceite dieléctrico',
        'aceite dieléctrico robado', 'sabotaje eléctrico',
    ],
    3: [  # Active scarcity signals
        # IMPORTANT: do NOT require 'cuba' suffix — Cuban media talks about Cuba implicitly.
        # Requiring 'cuba' caused us to miss articles like CubaNet's 'corte eléctrico prolongado en viviendas'.
        'blackout', 'apagón', 'apagones', 'sin luz',
        'corte eléctrico', 'corte de luz', 'cortes de luz', 'cortes eléctricos',
        'subestación dañada', 'subestación rota',
        'fuel shortage', 'escasez combustible', 'escasez de combustible',
        'food shortage', 'escasez alimentos', 'escasez de alimentos',
        'medicine shortage', 'escasez medicinas', 'escasez de medicinas',
        'no bread', 'sin pan', 'sin harina',
        'cuba inflation soars', 'inflación galopante', 'inflación cuba',
        'cooking gas shortage', 'no hay gas', 'sin gas',
        'water shortage', 'sin agua', 'crisis del agua',
        'crisis energética', 'crisis alimentaria',
        'desabastecimiento', 'escasez crónica',
        # Cuban-specific scarcity tells (lines to buy, black market, MLC stores)
        'colas para comprar', 'colas eternas',
        'mercado negro', 'precios disparados',
        # Mass exodus ground reporting
        'people leaving cuba', 'cubans fleeing', 'cubans leave',
    ],
    2: [  # Background scarcity / monitoring
        'racionamiento', 'escasez',
        'cuba power cuts', 'cuba electric crisis', 'cuba blackouts',
        'salario miseria', 'no alcanza el salario', 'salarios bajos',
        'sin comida', 'sin medicinas',
        'crisis económica cuba', 'pobreza extrema',
        'merma alimentaria', 'desabasto',
        # MLC dollar store collapse pattern
        'tiendas mlc vacías', 'mlc empty', 'shelves empty cuba',
        # Healthcare brain drain
        'salud publica cuba', 'hospital sin', 'sistema salud',
        'medico huida', 'doctor defection', 'brain drain cuba',
    ],
    1: [  # General mention
        'cuba blackout history', 'cuba power grid', 'cuba electric grid',
        'cuban economy weakness', 'crisis económica',
        'shortages cuba', 'precariedad', 'penuria',
        'cuban diaspora', 'emigration cuba',
    ],
}

# Russian/Iranian oil tanker arrivals (sharpened — feeds adversary_access vector
# AND civilian pressure index because oil delivery directly affects blackouts)
OIL_TANKER_TRIGGERS = {
    # v1.5.0: the old rung 5 (major shipment) folded into 4 -- an oil delivery
    # is not a war, and L5 is reserved for kinetic ladders. Under the 2026
    # blockade a corroborated arrival is still a real event: it means the
    # blockade was run, and it buys the grid days.
    4: [  # Confirmed tanker arrival
        'rosneft tanker havana', 'rosneft cuba oil',
        'massive russian oil shipment cuba',
        'iran oil tanker docks havana',
        'russian tanker reaches', 'russian tanker arrives', 'russian tanker docks',
        'tanker reaches havana', 'tanker arrives in havana', 'tanker arrives in cuba',
        'tanker reaches cuba', 'tanker arrives in cienfuegos', 'tanker reaches matanzas',
        'petrolero ruso llega', 'llega a cuba un petrolero', 'llega a la habana un petrolero',
        'buque ruso con petroleo', 'tanquero ruso llega',
        'russian tanker arrives cuba', 'russian oil cuba',
        'iranian tanker cuba', 'iran oil cuba',
        'tanker docks cienfuegos', 'tanker docks matanzas',
        'tanker docks havana', 'fuel shipment cuba',
        'crude oil cuba russia', 'crude oil cuba iran',
    ],
    3: [  # Tracking / pre-arrival signals
        'russia tanker en route cuba', 'iran tanker en route cuba',
        'tanker tracker cuba', 'oil shipment cuba',
        'russia cuba fuel', 'iran cuba fuel',
        'tanquero ruso cuba', 'tanquero iraní cuba',
        'russian tanker heading to cuba', 'tanker bound for cuba', 'tanker bound for havana',
        'petrolero ruso rumbo a cuba', 'runs the blockade', 'breaks the blockade', 'rompe el bloqueo',
    ],
    2: [  # General oil-supply context
        'russia oil cuba', 'iran oil cuba',
        'cuba fuel imports', 'venezuela oil cuba',
    ],
    1: [  # Background mention
        'cuba oil supply', 'cuba petroleum',
    ],
}


VECTOR_DESCRIPTIONS = {
    'us_pressure':      'Maximum of us_government, us_sanctions_regulatory, us_military_posture escalation levels. Answers: "Is Washington escalating?"',
    'regime_fracture':  'Cuban dissident level minus regime security level (floored at 0). Answers: "Is the regime cracking?"',
    'adversary_access': 'Maximum of russia_cuba_axis, china_cuba_axis, iran_cuba_axis escalation levels. Answers: "Who else is circling?"',
    # ── v2.1: New analytical layers ──
    'migration_net':    'Bidirectional Cuba-US migration. Outbound (escalatory, +1 to +8) minus return/deportation (de-escalatory, -1 to -8). Net effect feeds rhetoric score.',
    'civilian_pressure':'Blackouts, fuel shortages, food/medicine scarcity, currency collapse. Tracked SEPARATELY from rhetoric — feeds stability page and front-page Pressure Index.',
    'oil_tanker':       'Russian/Iranian oil tanker arrivals to Cuba — feeds adversary_access AND civilian_pressure (oil delivery affects blackouts).',
}


# ============================================
# SOURCE STRATEGY
# ============================================
RHETORIC_RSS_FEEDS = [
    # Cuban state media (Spanish + English)
    {'url': 'https://en.granma.cu/feed',                         'name': 'Granma (Official, EN)',       'weight': 1.0, 'lang': 'en'},
    {'url': 'https://www.cubadebate.cu/feed/',                   'name': 'Cubadebate (State)',          'weight': 0.95, 'lang': 'es'},
    {'url': 'https://www.prensa-latina.cu/feed/',                'name': 'Prensa Latina (State)',       'weight': 0.90, 'lang': 'es'},
    {'url': 'https://www.juventudrebelde.cu/get/rss/generalfeed.xml',
                                                                 'name': 'Juventud Rebelde (State)',    'weight': 0.85, 'lang': 'es'},

    # Cuban dissident / independent
    {'url': 'https://www.14ymedio.com/rss/',                     'name': '14ymedio (Dissident)',        'weight': 1.0, 'lang': 'es'},
    {'url': 'https://diariodecuba.com/rss.xml',                  'name': 'Diario de Cuba (Dissident)',  'weight': 0.95, 'lang': 'es'},
    {'url': 'https://www.cibercuba.com/rss.xml',                 'name': 'CiberCuba (Dissident)',       'weight': 0.90, 'lang': 'es'},
    {'url': 'https://adncuba.com/feed/',                         'name': 'ADN Cuba (Dissident)',        'weight': 0.90, 'lang': 'es'},
    {'url': 'https://www.cubanet.org/feed/',                     'name': 'CubaNet (Dissident)',         'weight': 0.90, 'lang': 'es'},

    # English-language independent Cuba coverage
    {'url': 'https://havanatimes.org/feed/',                     'name': 'Havana Times (Independent)',  'weight': 0.85, 'lang': 'en'},

    # US national-security + drone-warfare outlets (v1.1 — May 17, 2026)
    # Critical for capturing US intel disclosures, drone-pipeline coverage, US official statements
    {'url': 'https://api.axios.com/feed/politics',               'name': 'Axios Politics',              'weight': 1.0,  'lang': 'en'},
    {'url': 'https://www.reuters.com/world/americas/rss',        'name': 'Reuters Americas',            'weight': 1.0,  'lang': 'en'},
    {'url': 'https://dronexl.co/feed',                           'name': 'DroneXL (Drone Pipeline)',    'weight': 0.95, 'lang': 'en'},
    {'url': 'https://foreignpolicy.com/feed/',                   'name': 'Foreign Policy',              'weight': 0.95, 'lang': 'en'},

    # Regional context (Spanish wire services)
    {'url': 'https://www.efe.com/efe/america/rss/1',             'name': 'EFE Americas',                'weight': 0.80, 'lang': 'es'},

    # ── v1.1.0 SPANISH EXPANSION (Jul 23 2026) ───────────────────────────
    # Delivered as Google News RSS queries rather than native feeds: the
    # outlets' own feed URLs change without notice (the Badil lesson), while
    # the News RSS endpoint is stable and returns the same items. Swap any of
    # these for a native feed once verified.
    #
    # Marti Noticias -- US-funded, Cuba-dedicated, the densest Spanish-language
    # reporting on detentions and blackouts; a deliberate counterweight to the
    # state feeds (Granma / Cubadebate / Juventud Rebelde) already in the pool.
    {'url': 'https://news.google.com/rss/search?q=site:martinoticias.com&hl=es-419&gl=US&ceid=US:es-419',
     'name': 'Marti Noticias (US-funded, ES)',  'weight': 0.88, 'lang': 'es'},
    # Diaspora / Miami Spanish -- carries US-policy reaction and family-remittance
    # signal that on-island outlets cannot publish.
    {'url': 'https://news.google.com/rss/search?q=site:elnuevoherald.com+Cuba&hl=es-419&gl=US&ceid=US:es-419',
     'name': 'El Nuevo Herald (Cuba, ES)',      'weight': 0.85, 'lang': 'es'},
    {'url': 'https://news.google.com/rss/search?q=site:periodicocubano.com&hl=es-419&gl=US&ceid=US:es-419',
     'name': 'Periodico Cubano (Independent)',  'weight': 0.82, 'lang': 'es'},
    # Pan-LatAm desk -- picks up regional framing (VZ/Cuba coupling) the
    # Cuba-only outlets miss.
    {'url': 'https://news.google.com/rss/search?q=Cuba+site:infobae.com&hl=es-419&gl=US&ceid=US:es-419',
     'name': 'Infobae (Cuba desk, ES)',         'weight': 0.82, 'lang': 'es'},
    # TOPICAL sweep -- catches the live civilian-pressure and repression story
    # regardless of outlet, including sources not otherwise in the roster.
    {'url': 'https://news.google.com/rss/search?q=Cuba+(apagon+OR+escasez+OR+%22arresto+domiciliario%22+OR+combustible)&hl=es-419&gl=US&ceid=US:es-419',
     'name': 'Topical ES (blackout/scarcity/detention)', 'weight': 0.80, 'lang': 'es'},
]

# Our own notes behind a feed's name are for us, not for a reader. 'El Nuevo Herald
# (Cuba, ES)' is El Nuevo Herald. A note that tells the reader who speaks stays:
# (State), (Official), (Dissident), (Independent), (US-funded).
def _plain_name(name):
    if name.startswith('Topical '):
        return 'Google News search'
    note = re.search(r' \(([^()]*)\)$', name)
    if not note:
        return name
    said = [p for p in note.group(1).split(', ') if p not in ('EN', 'ES', 'Cuba', 'Cuba desk', 'Drone Pipeline')]
    return name[:note.start()] + (' (%s)' % ', '.join(said) if said else '')


_FEED_NAMES = {f['name'].lower(): _plain_name(f['name']) for f in RHETORIC_RSS_FEEDS if '(' in f['name']}
_FEED_NAME_RX = re.compile('|'.join(re.escape(n) for n in _FEED_NAMES), re.I)


def _plain_names(x):
    """The scan result with every feed label written as the paper's name."""
    if isinstance(x, str):
        return _FEED_NAME_RX.sub(lambda m: _FEED_NAMES[m.group(0).lower()], x)
    if isinstance(x, dict):
        return {k: _plain_names(v) for k, v in x.items()}
    return [_plain_names(v) for v in x] if isinstance(x, (list, tuple)) else x


# GDELT query strategy: Cuba in multiple languages.
# Spanish is CRITICAL -- signal volume ~= English for this tracker.
GDELT_QUERIES = {
    'eng': 'Cuba OR Havana OR "Cuban regime" OR "Cuba sanctions"',
    'spa': 'Cuba OR "La Habana" OR "régimen cubano" OR "bloqueo cubano"',
    'rus': 'Куба OR Гавана',
    'zho': '古巴 OR 哈瓦那',
    'fas': 'کوبا OR هاوانا',
    # v1.1.0: Brazilian/Portuguese desks cover Cuba-Venezuela coupling closely
    'por': 'Cuba OR Havana OR "regime cubano"',
}


# ============================================
# REDIS HELPERS
# ============================================
def _redis_get(key):
    """Upstash REST GET."""
    if not UPSTASH_REDIS_URL or not UPSTASH_REDIS_TOKEN:
        return None
    try:
        r = requests.get(
            f"{UPSTASH_REDIS_URL}/get/{urllib.parse.quote(key, safe='')}",
            headers={'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}'},
            timeout=10,
        )
        if r.status_code == 200:
            data = r.json()
            if data.get('result') is None:
                return None
            return json.loads(data['result'])
    except Exception as e:
        print(f"[Cuba Rhetoric] Redis GET error ({key}): {e}")
    return None


def _redis_set(key, value, ttl=None):
    """Upstash REST SET."""
    if not UPSTASH_REDIS_URL or not UPSTASH_REDIS_TOKEN:
        return False
    try:
        payload = json.dumps(value)
        url = f"{UPSTASH_REDIS_URL}/set/{urllib.parse.quote(key, safe='')}"
        if ttl:
            url += f"?EX={ttl}"
        r = requests.post(
            url,
            headers={'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}'},
            data=payload,
            timeout=10,
        )
        return r.status_code == 200
    except Exception as e:
        print(f"[Cuba Rhetoric] Redis SET error ({key}): {e}")
        return False


def _redis_lpush_trim(key, value, max_len=336):
    """LPUSH + LTRIM to keep rolling history (336 = 14 days of 1-hour entries)."""
    if not UPSTASH_REDIS_URL or not UPSTASH_REDIS_TOKEN:
        return False
    try:
        payload = json.dumps(value)
        r = requests.post(
            f"{UPSTASH_REDIS_URL}/lpush/{urllib.parse.quote(key, safe='')}",
            headers={'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}'},
            data=payload,
            timeout=10,
        )
        if r.status_code != 200:
            return False
        requests.post(
            f"{UPSTASH_REDIS_URL}/ltrim/{urllib.parse.quote(key, safe='')}/0/{max_len - 1}",
            headers={'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}'},
            timeout=10,
        )
        return True
    except Exception as e:
        print(f"[Cuba Rhetoric] Redis LPUSH error ({key}): {e}")
        return False


# ============================================
# DATE PARSING
# ============================================
def _parse_pub_date(pub_str):
    if not pub_str:
        return None
    try:
        return datetime.fromisoformat(pub_str.replace('Z', '+00:00'))
    except Exception:
        pass
    try:
        return parsedate_to_datetime(pub_str).astimezone(timezone.utc)
    except Exception:
        pass
    try:
        clean = pub_str.replace('T', '').replace('Z', '').replace('-', '').replace(':', '').replace(' ', '')
        if len(clean) >= 14:
            return datetime.strptime(clean[:14], '%Y%m%d%H%M%S').replace(tzinfo=timezone.utc)
        elif len(clean) == 8:
            return datetime.strptime(clean[:8], '%Y%m%d').replace(tzinfo=timezone.utc)
    except Exception:
        pass
    return None


# ============================================
# FETCHERS
# ============================================
def _fetch_rss(url, source_name, weight=0.85, lang='en', max_items=20):
    """Fetch RSS feed and normalize to article dicts."""
    articles = []
    try:
        resp = requests.get(
            url,
            timeout=(5, 12),
            headers={'User-Agent': 'Mozilla/5.0 AsifahAnalytics/1.0'},
        )
        if resp.status_code != 200:
            print(f"[Cuba RSS] {source_name}: HTTP {resp.status_code}")
            return []
        root = ET.fromstring(resp.content)
        for item in root.findall('.//item')[:max_items]:
            title_el = item.find('title')
            link_el  = item.find('link')
            pub_el   = item.find('pubDate')
            desc_el  = item.find('description')
            if title_el is None or not title_el.text:
                continue
            articles.append({
                'title':       title_el.text.strip(),
                'description': (desc_el.text or title_el.text or '')[:500] if desc_el is not None else '',
                'url':         link_el.text.strip() if link_el is not None and link_el.text else '',
                'publishedAt': pub_el.text if pub_el is not None else '',
                'source':      {'name': source_name},
                'content':     title_el.text.strip(),
                'source_weight_override': weight,
                'language':    lang,
                'feed_type':   'rss',
            })
        print(f"[Cuba RSS] {source_name}: {len(articles)} articles")
    except ET.ParseError as e:
        print(f"[Cuba RSS] {source_name}: XML parse error: {str(e)[:80]}")
    except Exception as e:
        print(f"[Cuba RSS] {source_name}: {str(e)[:80]}")
    return articles


def _fetch_gdelt(query, language='eng', days=3, max_records=25):
    """Fetch GDELT articles for a language/query. Returns normalized article dicts.

    v1.4.0 (Jul 23 2026): routed through the shared GDELT gateway. A live scan
    showed every WHA tracker calling api.gdeltproject.org concurrently -- the
    country scanner, Cuba's six languages, US rhetoric, US stability, Venezuela,
    Peru and Chile -- from one process on one IP. GDELT throttled, the 5-15s
    timeouts fired, and GDELT contributed ZERO articles across the whole
    backend. The gateway serialises and paces those calls.

    The direct path below is kept as fallback so this file still works if the
    gateway module is absent. Article shape is preserved exactly either way --
    note `source` is a DICT here, which downstream code depends on.
    """
    if _GDELT_GATEWAY:
        _lang_map_gw = {'eng': 'en', 'spa': 'es', 'rus': 'ru',
                        'zho': 'zh', 'fas': 'fa', 'por': 'pt'}
        raw = _gw_fetch(query, language=language, timespan=f'{days}d',
                        maxrecords=max_records, label=f'cuba/{language}')
        return [{
            'title':       a.get('title', ''),
            'description': a.get('title', ''),
            'url':         a.get('url', ''),
            'publishedAt': a.get('published', ''),
            'source':      {'name': f"GDELT ({language})"},
            'content':     a.get('title', ''),
            'language':    _lang_map_gw.get(language, language),
            'feed_type':   'gdelt',
        } for a in raw]

    articles = []
    try:
        params = {
            'query':      query,
            'mode':       'artlist',
            'maxrecords': max_records,
            'timespan':   f'{days}d',
            'format':     'json',
            'sourcelang': language,
        }
        resp = requests.get(GDELT_BASE_URL, params=params, timeout=(5, 15))
        if resp.status_code == 429:
            print(f"[Cuba GDELT] 429 rate limit -- skipping: {language}")
            return []
        if resp.status_code == 200:
            # GDELT returns non-JSON on soft-block -- defensive parse
            try:
                payload = resp.json()
            except Exception:
                print(f"[Cuba GDELT] {language}: non-JSON response (soft block)")
                return []
            lang_map = {'eng': 'en', 'spa': 'es', 'rus': 'ru', 'zho': 'zh', 'fas': 'fa'}
            for art in payload.get('articles', []):
                articles.append({
                    'title':       art.get('title', ''),
                    'description': art.get('title', ''),
                    'url':         art.get('url', ''),
                    'publishedAt': art.get('seendate', ''),
                    'source':      {'name': f"GDELT ({language})"},
                    'content':     art.get('title', ''),
                    'language':    lang_map.get(language, language),
                    'feed_type':   'gdelt',
                })
        else:
            print(f"[Cuba GDELT] {language}: HTTP {resp.status_code}")
        time.sleep(0.5)  # polite spacing between language calls
    except Exception as e:
        print(f"[Cuba GDELT] {language} error: {str(e)[:80]}")
    return articles


def _fetch_newsapi(query='Cuba', days=3, max_records=30, language='en'):
    """
    Fetch Cuba-related articles from NewsAPI.org as a fallback when GDELT 429s.
    Requires NEWSAPI_KEY env var. Returns normalized article dicts.

    Why we have this: NewsAPI covers major English-language outlets (Reuters, AP,
    Bloomberg, WSJ, NYT, Washington Post) which GDELT sometimes under-samples.
    It also survives when GDELT rate-limits us after the WHA country scanner
    exhausts our daily GDELT quota.
    """
    if not NEWSAPI_KEY:
        print("[Cuba NewsAPI] No NEWSAPI_KEY configured -- skipping fallback")
        return []

    articles = []
    try:
        from_date = (datetime.now(timezone.utc) - timedelta(days=days)).strftime('%Y-%m-%d')
        params = {
            'q':        query,
            'from':     from_date,
            'language': language,
            'sortBy':   'publishedAt',
            'pageSize': max_records,
            'apiKey':   NEWSAPI_KEY,
        }
        r = requests.get('https://newsapi.org/v2/everything', params=params, timeout=(5, 15))
        if r.status_code == 429:
            print(f"[Cuba NewsAPI] 429 rate limit -- skipping")
            return []
        if r.status_code != 200:
            print(f"[Cuba NewsAPI] HTTP {r.status_code}")
            return []
        payload = r.json()
        if payload.get('status') != 'ok':
            print(f"[Cuba NewsAPI] Error: {payload.get('message', 'unknown')[:80]}")
            return []
        for a in payload.get('articles', []):
            articles.append({
                'title':       a.get('title') or '',
                'description': a.get('description') or a.get('title') or '',
                'url':         a.get('url') or '',
                'publishedAt': a.get('publishedAt') or '',
                'source':      {'name': f"NewsAPI ({(a.get('source') or {}).get('name','Unknown')})"},
                'content':     a.get('content') or a.get('description') or a.get('title') or '',
                'language':    language,
                'feed_type':   'newsapi',
            })
        print(f"[Cuba NewsAPI] {language}: {len(articles)} articles (query: {query[:40]})")
    except Exception as e:
        print(f"[Cuba NewsAPI] Error: {str(e)[:80]}")
    return articles


# ============================================
# REDDIT -- RUMINT RECEPTION LAYER (v1.1.0, Jul 23 2026)
# ============================================
# The RUMINT scorer has always expected a reddit corpus and always received an
# empty list -- `_score_rumint({'rumint_articles': articles, 'rumint_reddit': []})`
# was hardcoded. Its own docstring admitted it: "returns 0 until reddit is
# wired". So the reception dimension ("is anyone reacting to this?") scored
# zero on every scan since the module shipped.
#
# DOCTRINE: reddit feeds the RUMINT reception read ONLY. It is deliberately NOT
# merged into the actor-scoring corpus -- chatter is supportive, never decisive,
# and letting forum volume move a country's escalation level would be exactly
# the "measuring anger instead of intent" failure.
#
# The first four subs are the RUMINT_RECEPTION_VENUES the interpreter counts;
# the rest broaden corroboration without counting as reception.
REDDIT_SUBS = [
    'cuba',            # reception venue -- diaspora + on-island posting
    'geopolitics',     # reception venue
    'venezuela',       # reception venue -- VZ/Cuba coupling
    'LatinAmerica',    # reception venue
    'vzla',            # Spanish-language Venezuelan sub (corroboration)
    'CredibleDefense', # RUMINT anchor-quality venue (corroboration)
]

REDDIT_UA = 'Mozilla/5.0 (compatible; AsifahAnalytics/1.1; +https://asifahanalytics.com)'


def _fetch_reddit_cuba(limit=25):
    """Pull recent posts from Cuba-relevant subreddits for the RUMINT layer.

    Returns [{'source': 'r/<sub>', 'title': ..., 'text': ..., 'url': ...}].
    `source` must match RUMINT_RECEPTION_VENUES verbatim for the reception
    count to register -- hence the 'r/' prefix.

    Absence-honest: a failed sub yields nothing rather than a fabricated zero,
    and the caller reports the real count.
    """
    # v-Dec19-2026: Reddit closed its public feeds (see reddit_status.py).
    from reddit_status import reddit_off
    if reddit_off('Cuba Rhetoric'):
        return []
    out = []
    for sub in REDDIT_SUBS:
        try:
            resp = requests.get(
                f'https://www.reddit.com/r/{sub}/new.json?limit={limit}',
                headers={'User-Agent': REDDIT_UA},
                timeout=8,
            )
            if resp.status_code != 200:
                print(f"[Cuba Reddit] r/{sub}: HTTP {resp.status_code}")
                continue
            children = ((resp.json() or {}).get('data') or {}).get('children') or []
            for ch in children:
                d = (ch or {}).get('data') or {}
                title = d.get('title') or ''
                body = d.get('selftext') or ''
                if not title:
                    continue
                out.append({
                    'source':    f'r/{sub}',
                    'subreddit': f'r/{sub}',
                    'title':     title,
                    'text':      f"{title} {body}"[:1200],
                    'url':       'https://www.reddit.com' + (d.get('permalink') or ''),
                    'created':   d.get('created_utc'),
                })
        except Exception as e:
            print(f"[Cuba Reddit] r/{sub} error: {str(e)[:90]}")
    print(f"[Cuba Reddit] Collected {len(out)} posts across {len(REDDIT_SUBS)} subs")
    return out


def _fetch_all_articles():
    """Fetch from all RSS sources + GDELT + NewsAPI fallback. Returns deduplicated list."""
    articles = []

    # RSS feeds
    for src in RHETORIC_RSS_FEEDS:
        try:
            fetched = _fetch_rss(
                src['url'],
                src['name'],
                weight=src.get('weight', 0.85),
                lang=src.get('lang', 'en'),
            )
            articles.extend(fetched)
        except Exception as e:
            print(f"[Cuba RSS] {src.get('name', 'unknown')} error: {str(e)[:80]}")

    # GDELT -- all language queries
    gdelt_count = 0
    for language, query in GDELT_QUERIES.items():
        try:
            fetched = _fetch_gdelt(query, language=language)
            articles.extend(fetched)
            gdelt_count += len(fetched)
        except Exception as e:
            print(f"[Cuba GDELT] {language} error: {str(e)[:80]}")

    # NewsAPI fallback: if GDELT returned little/nothing (typically from
    # quota exhaustion during concurrent WHA country scans), supplement with
    # NewsAPI English coverage -- major outlets GDELT sometimes under-samples.
    newsapi_count = 0
    if gdelt_count < 10:
        print(f"[Cuba NewsAPI] GDELT returned only {gdelt_count} articles -- triggering fallback")
        # Three Cuba-targeted queries to cover rhetoric dimensions
        newsapi_queries = [
            'Cuba sanctions OR "Cuba regime" OR "Cuba protests"',
            '"Cuba Havana" OR "Cuban government" OR "Cuban dissidents"',
            '"Russia Cuba" OR "China Cuba" OR "Iran Cuba"',
        ]
        for q in newsapi_queries:
            try:
                fetched = _fetch_newsapi(query=q, language='en', max_records=20)
                articles.extend(fetched)
                newsapi_count += len(fetched)
                time.sleep(0.3)  # polite spacing between NewsAPI calls
            except Exception as e:
                print(f"[Cuba NewsAPI] query error: {str(e)[:80]}")

    # ── v2.3: Brave Search tertiary fallback (multi-language) ──
    # Fires when GDELT+NewsAPI together returned <15 articles. Spanish queries
    # are CRITICAL for Cuba — most ground-truth dissident reporting is in Spanish
    # (CubaNet, 14ymedio, Diario de Cuba) and English-only search misses it.
    brave_count = 0
    if _BRAVE_AVAILABLE and (gdelt_count + newsapi_count) < 15:
        print(f"[Cuba Brave] GDELT+NewsAPI returned {gdelt_count + newsapi_count} -- triggering Brave multi-lang fallback")
        # English queries — broad regime/sanctions coverage
        brave_queries_en = [
            'Cuba protests crackdown dissidents',
            'Cuba Russia oil tanker sanctions',
        ]
        for q in brave_queries_en:
            try:
                fetched = _fetch_brave(q, count=20, freshness='pw',
                                       search_lang='en', country='us')
                articles.extend(fetched)
                brave_count += len(fetched)
                time.sleep(1.1)  # Brave free tier: 1 req/sec strict
            except Exception as e:
                print(f"[Cuba Brave EN] query error: {str(e)[:80]}")
        # Spanish queries — the unique value-add for Cuba
        brave_queries_es = [
            'Cuba apagón crisis combustible',
            'Cuba régimen disidentes detenidos',
            'Cuba protestas represión militar',
        ]
        for q in brave_queries_es:
            try:
                fetched = _fetch_brave(q, count=15, freshness='pw',
                                       search_lang='es', country='us')
                articles.extend(fetched)
                brave_count += len(fetched)
                time.sleep(1.1)
            except Exception as e:
                print(f"[Cuba Brave ES] query error: {str(e)[:80]}")

        # ── v2.3: Cross-theater axis language queries ──
        # Tightly scoped to escalation-relevant signals only — these languages
        # have low baseline yield but HIGH strategic value when they hit.
        # Russia/China/Iran often signal Cuba intent in their own languages
        # 24-72 hours before English coverage picks it up.

        # Russian queries — Kremlin/Rosneft/military cooperation signals
        brave_queries_ru = [
            'Куба нефть Роснефть',           # Cuba oil Rosneft (tanker tracking)
            'Куба Лавров визит',              # Cuba Lavrov visit (diplomatic signaling)
            'Куба военное сотрудничество',   # Cuba military cooperation (Lourdes/warships)
        ]
        for q in brave_queries_ru:
            try:
                fetched = _fetch_brave(q, count=10, freshness='pw',
                                       search_lang='ru', country='ru')
                articles.extend(fetched)
                brave_count += len(fetched)
                time.sleep(1.1)
            except Exception as e:
                print(f"[Cuba Brave RU] query error: {str(e)[:80]}")

        # Mandarin queries — PLAN visits, BRI inclusion, Xinhua Cuba framing
        brave_queries_zh = [
            '古巴 中国 港口',                  # Cuba China port (Mariel watch)
            '古巴 习近平 访问',               # Cuba Xi Jinping visit
        ]
        for q in brave_queries_zh:
            try:
                fetched = _fetch_brave(q, count=10, freshness='pw',
                                       search_lang='zh-hans', country='cn')
                articles.extend(fetched)
                brave_count += len(fetched)
                time.sleep(1.1)
            except Exception as e:
                print(f"[Cuba Brave ZH] query error: {str(e)[:80]}")

        # Persian query — IRGC delegations, Iran-Cuba MOUs (sparser but cheap insurance)
        brave_queries_fa = [
            'کوبا ایران همکاری',              # Cuba Iran cooperation
        ]
        for q in brave_queries_fa:
            try:
                fetched = _fetch_brave(q, count=10, freshness='pw',
                                       search_lang='fa', country='ir')
                articles.extend(fetched)
                brave_count += len(fetched)
                time.sleep(1.1)
            except Exception as e:
                print(f"[Cuba Brave FA] query error: {str(e)[:80]}")

    # ── v2.1: Bluesky source (Trump Truth Social mirrors + USG accounts) ──
    # This is the primary capture path for Trump's Cuba rhetoric since Truth
    # Social has no public RSS. Critical for us_government actor scoring.
    bluesky_count = 0
    if _BLUESKY_AVAILABLE and _fetch_bluesky_for_target:
        try:
            bluesky_posts = _fetch_bluesky_for_target('cuba', days=7, max_posts_per_account=20)
            articles.extend(bluesky_posts)
            bluesky_count = len(bluesky_posts)
        except Exception as e:
            print(f"[Cuba Bluesky] Fetch error (non-fatal): {str(e)[:120]}")

    # ── v2.2: Telegram source (RU/CN/IR axis channels + US sanctions + OSINT) ──
    # Primarily catches cross-theater fingerprint mentions: when Russian/Iranian
    # state media talk about Cuba, when US sanctions designations land, when
    # regional Spanish-language aggregators surface dissident or scarcity news.
    # Cuba's TG footprint is sparser than ME theaters — typical yield 5-30 posts/scan.
    telegram_count = 0
    if _TELEGRAM_AVAILABLE and _fetch_telegram_cuba:
        try:
            telegram_posts = _fetch_telegram_cuba(hours_back=24)
            articles.extend(telegram_posts)
            telegram_count = len(telegram_posts)
        except Exception as e:
            print(f"[Cuba Telegram] Fetch error (non-fatal): {str(e)[:120]}")

    print(f"[Cuba Rhetoric] Total articles fetched: {len(articles)} "
          f"({gdelt_count} from GDELT, {newsapi_count} from NewsAPI fallback, "
          f"{brave_count} from Brave, "
          f"{bluesky_count} from Bluesky, {telegram_count} from Telegram)")

    # Deduplicate by URL or title
    seen = set()
    unique = []
    for art in articles:
        key = art.get('url') or art.get('title', '')
        if key and key not in seen:
            seen.add(key)
            unique.append(art)

    print(f"[Cuba Rhetoric] After dedup: {len(unique)} articles")
    return unique


# ============================================
# ARTICLE CLASSIFICATION
# ============================================
def _fold(s):
    """Strip diacritics and lowercase, for accent-insensitive matching.

    v1.1.0 (Jul 23 2026) -- SILENT-MISS FIX. Spanish sources write Raul as
    "Raul", regimen as "regimen", apagon as "apagon". Keywords written without
    accents simply never matched those articles: no error, no warning, just
    missing signal. Every Cuban primary source is Spanish (Granma, Cubadebate,
    14ymedio, CiberCuba, Diario de Cuba, CubaNet), so this was dropping the
    highest-value corpus on any accented term.

    Folding BOTH the corpus and the keyword means an unaccented keyword matches
    accented text and vice versa -- fixed once, for every keyword, forever,
    instead of hand-adding variants each time a term is missed.

    Non-Latin scripts are unaffected in practice: folding is applied to both
    sides, so Cyrillic/Chinese/Farsi/Arabic keywords still match themselves.
    """
    if not s:
        return ''
    return ''.join(c for c in unicodedata.normalize('NFKD', s)
                   if not unicodedata.combining(c)).lower()


def _score_article_for_actor(article, actor_key, actor_def):
    """Score an article for a specific actor. Returns (level, trigger_phrase, tripwire_or_None).

    v1.4.0: a tripwire no longer returns L4 on its own -- it is returned so the
    actor can grade it by outlet count in _classify_articles."""
    text = _fold(f"{article.get('title') or ''} {article.get('description') or ''}")
    for kw in actor_def.get('keywords', []):
        if _fold(kw) in text:
            for tw in actor_def.get('tripwires', []):
                if _fold(tw) in text:
                    return 1, tw, tw
            return 1, kw, None
    return 0, None, None


def _fold_ladder(ladder):
    return {lvl: [_fold(p) for p in phrases] for lvl, phrases in ladder.items()}


def _classify_global_signals(articles):
    """
    Cuba-wide structural ladders: migration out / return, civilian pressure,
    oil tanker arrivals. v1.4.0: read through evidence_gate.ladder_detect, so
    an L3+ rung needs two separate outlets, hedged text counts only toward
    L1-L2, and BOTH text and phrases are accent-folded (the accented rungs
    never matched before).
    """
    text_fn = lambda a: _fold((a.get('title', '') or '') + ' ' + (a.get('description', '') or ''))
    out_lvl, out_sig = ladder_detect(articles, _fold_ladder(MIGRATION_OUT_TRIGGERS), 5, text_fn)
    ret_lvl, ret_sig = ladder_detect(articles, _fold_ladder(MIGRATION_RETURN_TRIGGERS), 5, text_fn)
    civ_lvl, civ_sig = ladder_detect(articles, _fold_ladder(CIVILIAN_PRESSURE_TRIGGERS), 8, text_fn)
    oil_lvl, oil_sig = ladder_detect(articles, _fold_ladder(OIL_TANKER_TRIGGERS), 5, text_fn)
    for s_ in out_sig:
        s_['direction'] = 'out'
    for s_ in ret_sig:
        s_['direction'] = 'return'
    return {
        'migration_out_max':         out_lvl,
        'migration_return_max':      ret_lvl,
        'civilian_pressure_max':     civ_lvl,
        'oil_tanker_max':            oil_lvl,
        'migration_out_signals':     out_sig,
        'migration_return_signals':  ret_sig,
        'civilian_pressure_signals': civ_sig,
        'oil_tanker_signals':        oil_sig,
    }


# Dec 27 2026: a phrase stops at L3, whoever it names. L4 needs an event that two outlets
# report: cuba_us_acts.py (a US strike or a landing) and cuba_l4_acts.py (a disaster that
# spreads past Cuba, a Russian or Iranian military move).
_PHRASE_TOP = 3


def _classify_articles(articles):
    """
    Classify all articles against the 9 Cuba actors.

    v1.4.0 levels:
      L1  any match
      L2  busier than usual (matches >= the actor's weekly baseline) -- the
          ceiling for VOLUME
      L2  a tripwire reported by ONE outlet (approaching)
      L3  a tripwire reported by 2+ separate outlets, unhedged (_PHRASE_TOP)
      rumour / hedged tripwire mentions do not lift the level
    """
    actor_results = {}
    for actor_key, actor_def in ACTORS.items():
        matched, ledger, outlets = [], TripwireLedger(), set()
        best_phrase = None
        for art in articles:
            level, trigger, tw = _score_article_for_actor(art, actor_key, actor_def)
            if level <= 0:
                continue
            art_copy = dict(art)
            art_copy['trigger_phrase'] = trigger
            art_copy['outlet'] = outlet_of(art)
            outlets.add(art_copy['outlet'])
            if tw:
                ledger.add(tw, art, _fold(f"{art.get('title') or ''} {art.get('description') or ''}"))
                art_copy['match_kind'] = 'tripwire'
            matched.append(art_copy)
            best_phrase = best_phrase or trigger

        n = len(matched)
        level = 0 if n == 0 else (2 if n >= actor_def.get('baseline_statements_per_week', 10) else 1)
        tripwires = []
        phrase = best_phrase
        for tw in ledger.ids():
            r = ledger.result(tw)
            tripwires.append({'tripwire': tw, **r})
            if r['grade'] == 'corroborated' and level < _PHRASE_TOP:
                level, phrase = _PHRASE_TOP, tw
            elif r['grade'] == 'single_source' and level < 2:
                level, phrase = 2, tw
        for a in matched:
            if a.get('match_kind') == 'tripwire':
                g = next((t['grade'] for t in tripwires if t['tripwire'] == a['trigger_phrase']), 'none')
                a['escalation_level'] = _PHRASE_TOP if g == 'corroborated' else (2 if g == 'single_source' else 1)
            else:
                a['escalation_level'] = 1
        matched.sort(key=lambda x: -x.get('escalation_level', 0))

        actor_results[actor_key] = {
            'name':              actor_def['name'],
            'flag':              actor_def.get('flag', ''),
            'icon':              actor_def.get('icon', ''),
            'color':             actor_def.get('color', '#6b7280'),
            'role':              actor_def.get('role', ''),
            'description':       actor_def.get('description', ''),
            'escalation_level':  level,
            'own_level':         level,   # Dec 23 2026: own-evidence level, before any borrowed boost
            'escalation_label':  ESCALATION_LEVELS.get(level, {}).get('label', 'Baseline'),
            'escalation_color':  ESCALATION_LEVELS.get(level, {}).get('color', '#6b7280'),
            'escalation_phrase': phrase,
            'statement_count':   n,
            'outlet_count':      len(outlets),
            'tripwires':         tripwires,
            'corroborated_tripwire': any(t['grade'] == 'corroborated' for t in tripwires),
            'top_articles':      matched[:5],
            'silence_alert':     n == 0,
        }

    return actor_results


# ============================================
# US FORCES NEAR CUBA (Dec 24 2026)
# ============================================
# The one act that matters most to Cuba read 0: the keyword list wanted exact phrases
# ("gtmo reinforcement"), and the headlines say "Marines to be sent to Guantanamo Bay
# for training exercises", in five languages. This reads the articles the scan already
# has, the scenario feeds included. No fetch.
# Dec 26 2026: the headline reading lives in cuba_us_acts.py, which also reads a strike or a landing (L4).
_SOCIAL_OUTLETS = ('facebook', 'x', 'twitter', 'x.com', 'instagram', 'youtube', 'tiktok', 'reddit', 'telegram')


_GRADE = {2: 'corroborated', 1: 'single_source', 0: 'none'}


_is_havana_media = cuba_strike_meaning.watch.is_havana_media       # Prensa Latina, Granma, Cubadebate...


def _this_week(pool, now):
    """(item, outlet, folded headline) for each dated news item of the last 8 days. No social posts, no Cuban state media."""
    for a in pool or []:
        when = article_date(a)
        if when is None or not (now - timedelta(days=8) <= when <= now + timedelta(hours=6)):
            continue
        o = outlet_of(a)
        if _is_havana_media(a, o):
            continue
        if o in _SOCIAL_OUTLETS or str(a.get('feed_type') or '').lower() in ('reddit', 'bluesky', 'telegram', 'social'):
            continue
        yield a, o, _fold(_headline_only(a, o))


# Dec 28 2026: Russia, China and Iran read "unread, not calm" while the page's own scenario
# searches held their words on Cuba ("China, Rusia e Iran salen en apoyo del regimen de Cuba").
# Those headlines now count on the three partner lines, for volume alone: L2 at most.
_CUBA_WORD = re.compile(r"\bcuba\w*|\bhavana\b|\bhabana\b|\u043a\u0443\u0431(?:\u0430|\u0443|\u044b|\u0435|\u043e\u0439|\u0438\u043d)|\u0433\u0430\u0432\u0430\u043d|\u53e4\u5df4")
_PARTNER_WORD = {
    'russia_cuba_axis': re.compile(r"\brussian?s?\b|\brus(?:ia|os?|as?)\b|\bmoscow\b|\bmoscu\b|\bkremlin\b|\bputin\b|\blavrov\b|\bzakharova\b|\bzajarova\b"
                                   r"|\u0440\u043e\u0441\u0441\u0438|\u043c\u043e\u0441\u043a\u0432|\u043a\u0440\u0435\u043c\u043b|\u4fc4\u7f57\u65af"),
    'china_cuba_axis': re.compile(r"\bchin(?:a|ese|os?|as?)\b|\bbeijing\b|\bpekin\b|\bxi jinping\b|\bwang yi\b|\u043a\u0438\u0442\u0430|\u4e2d\u56fd|\u4e2d\u65b9|\u5916\u4ea4\u90e8"),
    'iran_cuba_axis': re.compile(r"\biran(?:ians?|i|ies)?\b|\btehran\b|\bteheran\b|\baraghchi\b|\baraqchi\b|\baragchi\b|\bbaghaei\b|\bpezeshkian\b|\u0438\u0440\u0430\u043d|\u0442\u0435\u0433\u0435\u0440\u0430\u043d|\u4f0a\u6717"),
}


def _names_cuba(a):
    return bool(_CUBA_WORD.search(_fold('%s %s' % (a.get('title') or '', a.get('description') or a.get('content') or ''))))


def _partner_lines(actor_results, pool, now=None):
    """Count this week's headlines that name Cuba and Russia, China or Iran. One or more reads L1.
    L2 needs three outlets. It only raises a row that reads lower, and never a composite level."""
    now = now or datetime.now(timezone.utc)
    found = {k: {} for k in _PARTNER_WORD}
    for a, o, t in _this_week(pool, now):
        if _CUBA_WORD.search(t):
            for k, rx in _PARTNER_WORD.items():
                if rx.search(t):
                    found[k].setdefault((o, t), dict(a, outlet=o, match_kind='partner', escalation_level=1,
                                                     trigger_phrase='headline names both countries'))
    for k, hits in found.items():
        row, outlets = actor_results.get(k), {o for o, _ in hits}
        if not row or len(hits) <= int(row.get('statement_count', 0) or 0):
            continue
        row.update(statement_count=len(hits), outlet_count=len(outlets), silence_alert=False)
        old = row.get('top_articles') or []
        urls = {x.get('url') for x in old}
        row['top_articles'] = (old + [h for h in hits.values() if h.get('url') not in urls])[:5]
        level = 2 if len(outlets) >= 3 else 1
        if level > int(row.get('escalation_level', 0) or 0):
            row.update(escalation_level=level,
                       escalation_label=ESCALATION_LEVELS.get(level, {}).get('label', 'Baseline'),
                       escalation_color=ESCALATION_LEVELS.get(level, {}).get('color', '#6b7280'),
                       escalation_phrase=row.get('escalation_phrase') or 'headlines name both countries')
    return actor_results


def _us_forces_near_cuba(pool, now=None):
    """What outlets report this week: US forces that move to or stand off Cuba (L3), and a US
    strike on Cuba or a landing there (L4). Two outlets are needed for each; one reads L2.
    Hedged headlines, social posts and undated items do not count."""
    now = now or datetime.now(timezone.utc)
    seen, out = {'ship': [], 'troops': [], 'strike': [], 'landing': []}, None
    for a, o, t in _this_week(pool, now):
        for kind in (cuba_us_acts.attack(t, is_hedged), cuba_us_acts.moves(t, is_hedged)):
            if kind:
                seen[kind].append(dict(a, outlet=o, match_kind='act', trigger_phrase=(
                    'US strike or landing' if kind in ('strike', 'landing') else 'US forces near Cuba')))

    def outlets(*kinds):
        return {a['outlet'] for k in kinds for a in seen[k]}
    marines = re.compile(r"\bmarines\b|infantes de marina|морпех")

    def firsts(*kinds):
        """One headline from each outlet, the clearest first: the Marines, then Latin script."""
        rows = {}
        for k in kinds:
            for a in seen[k]:
                rows.setdefault(a['outlet'], a)
        return sorted(rows.values(), key=lambda a: (not marines.search(_fold(a.get('title') or '')),
                                                    bool(re.search(r'[^\x00-\u024f\u2010-\u2030]', a.get('title') or ''))))
    hit = outlets('strike', 'landing')
    if len(hit) >= 2:
        landed = len(outlets('landing')) >= 2
        items = firsts('landing' if landed else 'strike') or firsts('strike', 'landing')
        out = {'grade': 'corroborated', 'level': 4, 'outlets': hit, 'items': items,
               'say': 'Two or more outlets report that US troops landed in Cuba.' if landed else 'Two or more outlets report a US strike on Cuba.'}
    else:
        near = outlets('ship', 'troops')
        names = outlets('ship')
        items = firsts('troops', 'ship')
        titles = [t for t in (_fold(a.get('title') or '') for a in items) if marines.search(t)]
        say = ''
        if len(near) >= 2:
            ship = ' A US Navy ship was also seen close to Cuba.' if len(names) >= 2 else ''
            if any(re.search(r'guantanamo|гуантанамо', t) and re.search(r'exercis|drill|ejercicio|maniobra|учени', t) for t in titles):
                say = 'The US is sending Marines to its base at Guantanamo Bay in Cuba for exercises.' + ship
            elif len(names) >= 2:
                say, items = 'A US Navy ship was seen close to Cuba this week.', firsts('ship', 'troops')
            else:
                say = 'US forces are moving to, or training near, Cuba this week.'
        elif near:
            say = 'One outlet reports US forces moving to, or training near, Cuba.'
        out = {'grade': _GRADE[min(2, len(near))], 'level': {0: 0, 1: 2}.get(len(near), 3), 'outlets': near, 'items': items, 'say': say}
        if hit and out['level'] < 3:        # one outlet alone reports a strike or a landing
            out = {'grade': 'single_source', 'level': 2, 'outlets': hit, 'items': firsts('strike', 'landing'),
                   'say': 'One outlet reports a US attack on Cuba. No second outlet confirms it.'}
    out['outlets'] = sorted(out['outlets'])[:8]
    out['items'] = out['items'][:6]
    return out


def _outlet_name(a, outlet):
    """The outlet's own spelling ('Reuters', 'El Pa\u00eds'), when the item has it. outlet_of() gives lower case."""
    src, tail = a.get('source'), str(a.get('title') or '').rpartition(' - ')
    names = [tail[2] if tail[0] and len(tail[2]) <= 45 else '', src.get('name') if isinstance(src, dict) else src]
    names = [n.strip() for n in names if isinstance(n, str) and n.strip() and not re.match(r'(?i)gdelt|google news|newsapi|brave', n.strip())]    # the search is not the outlet
    return next((n for n in names if n.lower() == str(outlet).lower()), names[0] if names and tail[0] else outlet)


def _us_cuba_state(pool, saved, now=None):
    """The US strike as one live state, which the US page reads too (us_cuba_state.py). It moves no level here."""
    now = now or datetime.now(timezone.utc)
    rows = [{'kind': cuba_us_acts.attack(t, is_hedged), 'when': article_date(a), 'outlet': o, 'text': t,
             'title': _headline_only(a, o), 'url': a.get('url') or a.get('link') or '', 'name': _outlet_name(a, o)} for a, o, t in _this_week(pool, now)]
    return us_cuba_state.read([r for r in rows if r['kind']], saved, now)


def _tell_us_page(before, after, news=False):
    """The US scan runs every 12 hours. When the state changes, run it once now, so the US page does not wait.
    news: the diplomatic ties changed (cuba_us_ties.py)."""
    def go():
        try:
            import rhetoric_tracker_us as us
            for _ in range(20):                     # a US scan that runs now has read the old state
                if not us._scan_running:
                    break
                time.sleep(60)
            us.run_us_rhetoric_scan()
        except Exception as e:
            print(f"[Cuba Rhetoric] US rescan skipped: {str(e)[:80]}")
    if ((before or {}).get('state') or 'none') == after.get('state') and not news:
        return False
    print('[Cuba Rhetoric] US and Cuba: %s, was %s%s. The US page scans again.' % (after.get('state'), (before or {}).get('state') or 'none', '. The diplomatic ties changed' if news else ''))
    threading.Thread(target=go, daemon=True, name='us_after_cuba').start()
    return True


def _headline_only(a, outlet):
    """The headline without the outlet's name at its end ('US News', 'Cuba Headlines')."""
    t = str(a.get('title') or '')
    head, _, tail = t.rpartition(' - ')
    return head if head and len(tail) <= 45 else t


# Dec 27 2026: the other events that put Cuba at L4 (cuba_l4_acts.py).
_AXIS = {'russia': 'russia_cuba_axis', 'iran': 'iran_cuba_axis', 'china': 'china_cuba_axis'}


def _big_events(pool, now=None):
    """{'disaster'|'russia'|'iran'|'china'|'unlisted': event}. Two outlets make L4 (China: L3), one makes L2."""
    now = now or datetime.now(timezone.utc)
    seen, wild = {}, {}
    for a, o, t in _this_week(pool, now):
        u = cuba_l4_acts.unlisted(t, is_hedged)
        if u:
            w = wild.setdefault(u[0], {'label': u[1], 'all': {}, 'far': {}})
            row = dict(a, outlet=o, match_kind='act')
            w['all'].setdefault(o, row)
            if u[2]:
                w['far'].setdefault(o, row)
        d = cuba_l4_acts.disaster(t, is_hedged)
        for who, kind in ([('disaster', d)] if d else []) + cuba_l4_acts.foreign_moves(t, is_hedged):
            seen.setdefault(who, {}).setdefault(kind, {}).setdefault(o, dict(a, outlet=o, match_kind='act'))
    out = {}
    for who, by_kind in seen.items():
        outlets = {o for rows in by_kind.values() for o in rows}
        kind = max(sorted(by_kind), key=lambda k: len(by_kind[k]))
        sure = len(by_kind[kind]) >= 2
        if not sure and who in _AXIS and len(outlets) >= 2:        # two outlets, two kinds: one says troops, one says a base
            kind, sure = 'move', True
        act, say, ripple = cuba_l4_acts.words(kind, who if who in _AXIS else '')
        items = [a for k in [kind] + sorted(set(by_kind) - {kind}) for a in by_kind.get(k, {}).values()]
        out[who] = {'grade': 'corroborated' if sure else 'single_source', 'level': (3 if who == 'china' else 4) if sure else 2,
                    'kind': kind, 'act': act, 'outlets': sorted(outlets)[:8],
                    'say': (say + ' ' + cuba_l4_acts.ripple_line(ripple)) if sure else cuba_l4_acts.SAY['one'] % act,
                    'ripple': ripple, 'items': [dict(a, trigger_phrase=act) for a in items][:6]}
    # Room for the unexpected: an event that no rule names. Two outlets must report that other
    # countries already act on it. Without that, it stays a note in the log and lifts nothing.
    kind = max(sorted(wild), key=lambda k: len(wild[k]['far']), default=None)
    if kind and len(wild[kind]['all']) >= 2:
        w = wild[kind]
        if len(w['far']) >= 2 and not any(e['level'] == 4 for e in out.values()):
            act, say, ripple = cuba_l4_acts.words('unlisted', label=w['label'])
            out['unlisted'] = {'grade': 'corroborated', 'level': 4, 'kind': kind, 'act': act, 'outlets': sorted(w['all'])[:8],
                               'say': say + ' ' + cuba_l4_acts.ripple_line(ripple), 'ripple': ripple,
                               'items': [dict(a, trigger_phrase=act) for a in w['far'].values()][:6]}
        else:
            print('[Cuba Rhetoric] Not on the list: %s, %d outlets, %d report a reaction abroad. No lift.' % (w['label'], len(w['all']), len(w['far'])))
    return out


def _leaders_and_clock(pool, forces, events, now=None):
    """Dec 31 2026: Cuba's leaders, the L5 events, and how long L4 stays (cuba_hold.py).
    Returns (forces, events, state). On any error the three stay as they were."""
    try:
        now = now or datetime.now(timezone.utc)
        rows = [(article_date(a), o, t, dict(a, name=_outlet_name(a, o)), cuba_us_acts.attack(t, is_hedged)) for a, o, t in _this_week(pool, now)]
        last = _redis_get(RHETORIC_CACHE_KEY) or {}
        found, state = cuba_hold.update(rows, _redis_get(cuba_hold.KEY), now, (last.get('us_cuba_state') or {}).get('first'))
        _redis_set(cuba_hold.KEY, state, ttl=cuba_hold.KEEP_SECONDS)
        events = dict(events)
        if any(e['level'] >= 4 for e in found.values()):       # a named event, so the door for the unexpected closes on the same story
            if (events.get('unlisted') or {}).get('kind') in ('power', 'uprising', 'attack', 'chief'):
                events.pop('unlisted')
        events.update(found)
        if cuba_hold.ended(state) and forces.get('level') == 4:        # the clock ran out: these are old stories
            forces = dict(forces, level=3, say=state['line'])
        return forces, events, state
    except Exception as e:
        print('[Cuba Rhetoric] Leaders and clock skipped: %s: %s' % (type(e).__name__, str(e)[:120]))
        return forces, events, {}


def _apply_events(actor_results, events):
    """A military move by Russia, Iran or China lifts that country's own row, and so its line."""
    for who, ev in (events or {}).items():
        if who in _AXIS:
            _apply_forces(actor_results, ev, _AXIS[who], ev['act'])
            r = actor_results.get(_AXIS[who])
            if isinstance(r, dict):
                r['act_say'] = ev['say']
    return actor_results


def _strike_meaning(forces, pool, events, now=None):
    """What a confirmed US strike means, and what the answers to it mean (cuba_strike_meaning.py). None without one."""
    if forces.get('level') != 4:
        return None
    try:
        now = now or datetime.now(timezone.utc)
        strikes = [(article_date(a), o, t) for a, o, t in _this_week(pool, now) if cuba_us_acts.attack(t, is_hedged)]
        m = cuba_strike_meaning.build(forces, pool, events, strikes, _redis_get(cuba_strike_meaning.FIRST_KEY), now,
                                      headline=lambda a: _fold(_headline_only(a, outlet_of(a))))
        _redis_set(cuba_strike_meaning.FIRST_KEY, m['first_reported'], ttl=cuba_strike_meaning.KEEP_SECONDS)
        return m
    except Exception as e:
        print('[Cuba Rhetoric] Strike meaning skipped: %s: %s' % (type(e).__name__, str(e)[:100]))
        return None


def _us_ties(pool, now=None):
    """Did Cuba or the US break off diplomatic ties? One live state (cuba_us_ties.py). It moves no level."""
    try:
        now = now or datetime.now(timezone.utc)
        rows = [{'when': article_date(a), 'outlet': o, 'text': t, 'full': t + ' . ' + _fold(str(a.get('description') or a.get('snippet') or '')),
                 'title': _headline_only(a, o), 'url': a.get('url') or a.get('link') or '', 'name': _outlet_name(a, o)} for a, o, t in _this_week(pool, now)]
        saved = _redis_get(cuba_us_ties.KEY)
        state = cuba_us_ties.read(rows, saved, now)
        if state or saved:
            _redis_set(cuba_us_ties.KEY, state or {}, ttl=cuba_us_ties.KEEP_SECONDS)
        return state
    except Exception as e:
        print('[Cuba Rhetoric] Diplomatic ties skipped: %s: %s' % (type(e).__name__, str(e)[:100]))
        return None


def _feed_bytes(url):
    r = requests.get(url, timeout=(5, 12), headers={'User-Agent': 'Mozilla/5.0 AsifahAnalytics/1.0 (+https://asifahanalytics.com)'})
    return r.content if r.status_code == 200 else None


def _strike_signs(pool, forces, now=None):
    """Reported strike planning, aircraft, ships and leaving diplomats (strike_signs.py). L3 at most.
    After a strike that two outlets report, only later reports count."""
    now = now or datetime.now(timezone.utc)
    week, struck = list(_this_week(pool, now)), None
    if forces.get('level') == 4:
        first = {}
        for a, o, t in week:
            if cuba_us_acts.attack(t, is_hedged):
                first[o] = min(first.get(o) or article_date(a), article_date(a))
        struck = (sorted(first.values()) + [now, now])[1]
    ships = [a for a, o, t in week if cuba_us_acts.moves(t, is_hedged) == 'ship']
    return strike_signs.read(pool, strike_signs.CUBA, now, own={'ships': ships}, struck_at=struck, skip=_is_havana_media)


def _apply_signs(actor_results, signs):
    """The US military line follows reported planning and aircraft. The grade has its own name here, so
    that the shared level rule never takes a plan as evidence for L4."""
    for s in signs['signs'].values():
        if s['level']:
            actor_results = _apply_forces(actor_results, dict(s, grade='two_outlets' if s['level'] == 3 else 'single_source'), act=s['act'])
    return actor_results


def _level_act(forces, events, meaning=None, signs=None, hold=None):
    """The act behind the level: the highest one, and a US strike first. hold: the clock of the last act (cuba_hold.py)."""
    rows = [forces] + [events[k] for k in ('five', 'leader', 'army', 'disaster', 'russia', 'iran', 'unlisted', 'china') if k in (events or {})] + \
           [s for s in ((signs or {}).get('signs') or {}).values() if s['level']]
    rows = [r for r in rows if r.get('items')]
    hold = hold or {}
    if hold.get('act') and hold.get('floor', 0) >= 3 and max([r['level'] for r in rows] or [0]) < hold['floor']:
        a = hold['act']                # no fresh report, and the clock still counts from the day of the act
        return {'at': hold['floor'], 'say': cuba_hold.say(hold), 'item': a['item']}
    if not rows:
        return None
    top = max(rows, key=lambda r: r['level'])
    say = top['say']
    if top is forces and forces['level'] == 4:
        say += ' ' + (meaning['ripple'] if meaning else cuba_l4_acts.ripple_line(cuba_l4_acts.RIPPLE['strike']))
    if top['level'] == 4 and hold.get('floor') == 4:
        say += ' ' + hold['line']
    out = {'at': top['level'], 'say': say, 'item': top['items'][0]}
    if meaning and top is forces and forces['level'] == 4:
        out['effects'] = meaning['effects']       # what followed the strike: news of this week, for the regional text
        out['effect_reports'] = meaning.get('effect_reports') or {}       # the outlets, titles and links behind them
    return out


def _l4_reason(forces, events):
    """Why L4 stands on its own evidence, or '' when no event makes L4."""
    if forces.get('level') == 4:
        return 'two or more outlets report a US strike or landing'
    ev = next((e for e in (events or {}).values() if e['level'] == 4), None)
    return 'two or more outlets report this event: %s' % ev['act'] if ev else ''


def _floor(forces, events, signs, hold):
    """(level, reason) that stands on its own evidence, or (None, '')."""
    events, hold = events or {}, hold or {}
    five, why = events.get('five'), _l4_reason(forces, events)
    if five:
        return 5, 'two or more outlets report this event: %s' % five['act']
    if why:
        return 4, why
    if hold.get('floor') == 4:
        return 4, hold['reason']
    if (signs or {}).get('level') == 3:
        return 3, 'two or more outlets report signs that the US prepares a strike'
    led = events.get('leader') or {}
    if led.get('level') == 3:
        return 3, 'two or more outlets report this event: %s' % led['act']
    if hold.get('floor') == 3:
        return 3, hold['reason']
    return None, ''


def _apply_forces(actor_results, forces, key='us_military_posture', act=''):
    """US military posture follows the act: L3 for forces near Cuba, L4 for a strike or a
    landing, L2 when only one outlet reports it. Also used for Russia, Iran and China."""
    r = actor_results.get(key)
    want = forces.get('level') or 0
    if not isinstance(r, dict) or not want:
        return actor_results
    have = {a.get('url') for a in r.get('top_articles') or []}
    new = [dict(a, escalation_level=want) for a in forces['items'] if a.get('url') not in have]
    r['top_articles'] = (new + list(r.get('top_articles') or []))[:6]
    r['statement_count'] = int(r.get('statement_count') or 0) + len(new)
    r['outlet_count'] = max(int(r.get('outlet_count') or 0), len(forces['outlets']))
    r['silence_alert'] = False
    if forces['grade'] == 'corroborated':
        r['evidence_grade'] = 'corroborated'      # the shared level rule reads this
    act = act or ('US strike or landing in Cuba' if want == 4 else 'US forces near Cuba')
    r['tripwires'] = list(r.get('tripwires') or []) + [
        {'tripwire': act if key != 'us_military_posture' else act.lower(), 'grade': forces['grade'], 'outlets': forces['outlets']}]
    if want > int(r.get('escalation_level') or 0):
        r.update(escalation_level=want, own_level=want, escalation_phrase=act,
                 escalation_label=ESCALATION_LEVELS[want]['label'], escalation_color=ESCALATION_LEVELS[want]['color'])
    return actor_results


# ============================================
# COMPOSITE VECTORS (Cuba-specific)
# ============================================
def _compute_vectors(actor_results):
    """
    Compute the three composite vectors that map to the three analytical questions.

    us_pressure       -- Q1: Is Washington escalating?
    regime_fracture   -- Q2: Is the regime cracking?
    adversary_access  -- Q3: Who else is circling?
    """
    def lvl(key):
        return actor_results.get(key, {}).get('escalation_level', 0)

    us_gov   = lvl('us_government')
    us_sanc  = lvl('us_sanctions_regulatory')
    us_mil   = lvl('us_military_posture')
    cu_gov   = lvl('cuban_government')
    cu_mil   = lvl('cuban_military_security')
    cu_diss  = lvl('cuban_dissidents')
    ru_axis  = lvl('russia_cuba_axis')
    cn_axis  = lvl('china_cuba_axis')
    ir_axis  = lvl('iran_cuba_axis')

    us_pressure      = max(us_gov, us_sanc, us_mil)
    regime_fracture  = max(cu_diss - cu_mil, 0)
    adversary_access = max(ru_axis, cn_axis, ir_axis)

    return {
        'us_pressure':      us_pressure,
        'us_pressure_label': ESCALATION_LEVELS.get(us_pressure, {}).get('label', 'Baseline'),
        'regime_fracture':  regime_fracture,
        'regime_fracture_label': ESCALATION_LEVELS.get(regime_fracture, {}).get('label', 'Baseline'),
        'adversary_access': adversary_access,
        'adversary_access_label': ESCALATION_LEVELS.get(adversary_access, {}).get('label', 'Baseline'),
        # Raw actor levels for So What consumption
        'us_gov':   us_gov,
        'us_sanc':  us_sanc,
        'us_mil':   us_mil,
        'cu_gov':   cu_gov,
        'cu_mil':   cu_mil,
        'cu_diss':  cu_diss,
        'ru_axis':  ru_axis,
        'cn_axis':  cn_axis,
        'ir_axis':  ir_axis,
    }


# ============================================
# CROSS-THEATER READS (context only since Dec 24 2026)
# ============================================
def _apply_crosstheater_reads(actor_results):
    """
    What Russia, Iran and China are doing elsewhere, as context on Cuba's page.
    It lifts nothing: a neighbor's or a partner's level is not Cuba's news
    (SCORING_NOTES.md). Threats aimed at Cuba are read by threat_pairs.py.
    """
    cross = _redis_get(CROSSTHEATER_KEY) or {}
    russia_fp, iran_fp, china_fp = (cross.get(k) or {} for k in ('russia', 'iran', 'china'))
    notes = []

    def note(key, text):
        if isinstance(actor_results.get(key), dict):
            actor_results[key]['crosstheater_context'] = text
            notes.append('%s: %s' % (key, text))

    if russia_fp.get('iran_russia_active') or russia_fp.get('dprk_russia_active'):
        note('russia_cuba_axis', 'Russia is working with Iran or North Korea now')
    if russia_fp.get('nuclear_signaling'):
        note('us_military_posture', 'Russia is making nuclear statements now')
    if (iran_fp.get('irgc_activity_level') or 0) >= 3:
        note('iran_cuba_axis', 'Iran\u2019s Revolutionary Guard is active elsewhere now')
    if (china_fp.get('china_iran_axis_level') or 0) >= 3:
        note('china_cuba_axis', 'China and Iran are working together now')
    print('[Cuba Rhetoric] Cross-theater context (lifts nothing): %s' % ('; '.join(notes) or 'none'))
    return actor_results


# ============================================
# CROSS-THEATER WRITES (expose Cuba signals to other trackers)
# ============================================
def _write_crosstheater_fingerprint(actor_results, vectors, global_signals=None, civ_press_lvl=0, migration_net_mod=0):
    """
    Write Cuba signals to shared Redis cross-theater fingerprint key.
    Readable by Asia, Europe, ME, and (eventually) the Global Pressure Index.

    v2.1: Now writes bidirectional migration + civilian pressure + oil tanker
    fingerprints so the Pressure Index can read them.
    """
    ru_active = actor_results.get('russia_cuba_axis', {}).get('escalation_level', 0) >= 3
    cn_active = actor_results.get('china_cuba_axis',  {}).get('escalation_level', 0) >= 3
    ir_active = actor_results.get('iran_cuba_axis',   {}).get('escalation_level', 0) >= 3

    # Migration surge heuristic (legacy): high dissident activity + elevated US military posture
    migration_surge = (
        actor_results.get('cuban_dissidents', {}).get('escalation_level', 0) >= 3
        and actor_results.get('us_military_posture', {}).get('escalation_level', 0) >= 2
    )

    # v2.1: Pull from global_signals if provided
    gs = global_signals or {}
    migration_out_lvl    = gs.get('migration_out_max', 0)
    migration_return_lvl = gs.get('migration_return_max', 0)
    oil_tanker_lvl       = gs.get('oil_tanker_max', 0)

    fingerprint = {
        'cuba': {
            'updated_at':             datetime.now(timezone.utc).isoformat(),
            'us_pressure_level':      vectors.get('us_pressure', 0),
            'regime_fracture_level':  vectors.get('regime_fracture', 0),
            'adversary_access_level': vectors.get('adversary_access', 0),
            'russia_cuba_active':     ru_active,
            'china_cuba_active':      cn_active,
            'iran_cuba_active':       ir_active,
            'us_escalation_active':   vectors.get('us_pressure', 0) >= 3,
            'migration_surge_signal': migration_surge,  # legacy (kept for compat)
            # ── v2.1: New cross-theater readable signals ──
            'migration_out_level':     migration_out_lvl,
            'migration_return_level':  migration_return_lvl,
            'migration_net_modifier':  migration_net_mod,
            'civilian_pressure_level': civ_press_lvl,
            'civilian_pressure_score': civ_press_lvl * 20,
            'oil_tanker_level':        oil_tanker_lvl,
            'oil_supply_squeezed':     civ_press_lvl >= 3 and oil_tanker_lvl <= 1,
        }
    }

    existing = _redis_get(CROSSTHEATER_KEY) or {}
    existing.update(fingerprint)
    _redis_set(CROSSTHEATER_KEY, existing)
    print(f"[Cuba Rhetoric] Cross-theater fingerprint written: "
          f"us={vectors.get('us_pressure', 0)} "
          f"fracture={vectors.get('regime_fracture', 0)} "
          f"adv={vectors.get('adversary_access', 0)} "
          f"civ_press={civ_press_lvl} "
          f"oil_tanker={oil_tanker_lvl} "
          f"mig_net={migration_net_mod}")


# ============================================
# L5 RESERVATION CONTRACT (v1.0.0 — May 21 2026)
# ============================================

# ============================================================
# CANONICAL SPOKE FINGERPRINT (Rim Emission Pass -- Jul 2026)
# node_class = inbound_target: US pressure (govt/sanctions/military posture)
# vs Russian courtship -- DUAL-MEDDLE convergence on an unstable island.
# Hub-agnostic: Russia wheel today, future USA wheel, SAME key. China as
# bonus third axis. Instability slice = Cuba's own state.
# ============================================================

def _write_canonical_spoke_fingerprint(result):
    actors = result.get('actors') or {}
    def _alvl(*aids):
        return max((actors.get(a, {}).get('escalation_level',
                    actors.get(a, {}).get('level', 0)) for a in aids), default=0)
    us = _alvl('us_government', 'us_sanctions_regulatory', 'us_military_posture')
    ru = _alvl('russia_cuba_axis')
    cn = _alvl('china_cuba_axis')
    fingerprint = {
        'ts':          datetime.now(timezone.utc).isoformat(),
        'country':     'cuba',
        'node_class':  'inbound_target',
        'level':       result.get('theatre_level', 0),
        'score':       result.get('theatre_score', result.get('rhetoric_score', 0)),
        'inbound': {
            'us_level':     us,
            'russia_level': ru,
            'china_level':  cn,
            'dual_meddle':  us >= 2 and ru >= 2,
        },
        'instability': {
            'civilian_pressure': (result.get('civilian_pressure_level')
                                  or result.get('civ_press_level', 0)),
            'migration_out':     result.get('migration_out_level', 0),
            'theatre_score':     result.get('theatre_score', 0),
        },
    }
    try:
        _redis_set('crosstheater:cuba:fingerprint', fingerprint)
        print('[Cuba Rhetoric] Canonical spoke fingerprint written (crosstheater:cuba:fingerprint)')
    except Exception as e:
        print(f'[Cuba Rhetoric] Canonical fingerprint write failed: {e}')


def _compute_cuba_l5_gate(theatre_level, vectors, actor_results, civ_press_lvl, migration_out_lvl, global_signals):
    """
    Per platform L5 Reservation Contract: Cuba L5 "Active Crisis" requires
    an explicit kinetic / humanitarian / economic / diplomatic L5 trigger.

    Cuba is the WHA tracker most likely to genuinely trip L5 in the near term
    (US invasion rhetoric, RU/IR drone deliveries, economic collapse, fuel
    crisis, mass migration surge). Real triggers are wired to existing
    civilian_pressure and migration vectors that Cuba already computes.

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
    reasons = []

    # ── KINETIC L5 (scaffold for now — refine in weekend audit) ──
    # Would fire on: US military invasion-class kinetic posture + sustained
    # Cuban government invasion language. Cuba does not yet have L5-class
    # kinetic detection phrases; this scaffold awaits weekend tripwire audit.
    # Today: never fires.
    # (No real trigger logic yet — kinetic axis remains False)

    # ── HUMANITARIAN L5 (REAL) ──
    # Fires when civilian_pressure detects national grid collapse, famine,
    # mass starvation phrases (CIVILIAN_PRESSURE_TRIGGERS[5]) OR mass migration
    # surge (MIGRATION_OUT_TRIGGERS[5]).
    if civ_press_lvl >= 5:
        gate['humanitarian'] = True
        reasons.append('Humanitarian: civilian pressure at catastrophic level (grid collapse, famine, or mass starvation detected)')
    elif migration_out_lvl >= 5:
        gate['humanitarian'] = True
        reasons.append('Humanitarian: mass migration surge detected')

    # ── ECONOMIC L5 (REAL) ──
    # Fires when civilian_pressure detects currency collapse, medical system
    # collapse, or sustained catastrophic infrastructure failure. Cuba's
    # CIVILIAN_PRESSURE_TRIGGERS[5] includes 'cuba currency collapse',
    # 'peso colapso', 'colapso del peso cubano', 'medical system collapsed cuba'.
    if civ_press_lvl >= 5:
        # If civilian pressure is at L5, that almost certainly includes
        # economic collapse triggers. Check trigger phrases more precisely.
        econ_triggers_detected = False
        for sig in global_signals.get('civilian_pressure_signals', []):
            phrase = (sig.get('phrase') or '').lower()
            if any(k in phrase for k in (
                'currency collapse', 'peso colapso', 'colapso del peso',
                'medical system collapsed', 'sistema de salud colapsado',
                'colapso sanitario', 'hospitales cerrados',
            )):
                econ_triggers_detected = True
                break
        if econ_triggers_detected:
            gate['economic'] = True
            reasons.append('Economic: systemic collapse-class event detected (currency / medical infrastructure)')

    # ── DIPLOMATIC L5 (scaffold for now — refine in weekend audit) ──
    # Would fire on: mutual PNG between US-Cuba, allied embassy mass closure,
    # severance of diplomatic relations. Cuba tracker does not yet have
    # diplomatic L5 detection phrases; this scaffold awaits weekend audit.
    # Today: never fires.
    # (No real trigger logic yet — diplomatic axis remains False)

    gate['any']    = any(gate[k] for k in ('kinetic', 'humanitarian', 'economic', 'diplomatic'))
    gate['reason'] = '; '.join(reasons) if reasons else 'No L5 axis trigger fired'

    return gate


def _build_cuba_signal_text(theatre_level, vectors, civ_press_lvl, civ_press_label,
                              migration_net_label, l5_capped=False):
    """Plain short_text + long_text for Cuba's theatre signal (v1.4.0)."""
    us_p = vectors.get('us_pressure', 0)
    fracture = vectors.get('regime_fracture', 0)
    adv = vectors.get('adversary_access', 0)
    bits = []
    if civ_press_lvl >= 3:
        bits.append('severe blackouts and shortages')
    if us_p >= 3:
        bits.append('heavy US pressure')
    elif us_p >= 2:
        bits.append('steady US pressure')
    if fracture >= 3:
        bits.append('confirmed protest activity')
    if adv >= 3:
        bits.append('Russia / China / Iran activity')
    short = 'Cuba: ' + (', '.join(bits) if bits else 'no strong signal this cycle')
    long_parts = []   # Nov 11 2026: was 'Cuba reads level N this cycle.' -- it only repeated the chip
    if civ_press_lvl >= 2:
        long_parts.append(f'Everyday hardship: {civ_press_label.lower()} (power, fuel, food, medicine).')
    long_parts.append(f'US pressure {us_p}, street protest {fracture}, outside-power activity {adv} '
                      '(each 0-5; volume alone tops out at 2).')
    if migration_net_label and migration_net_label not in ('baseline', 'Quiet'):
        long_parts.append(f'Migration: {migration_net_label.lower()}.')
    if l5_capped:
        long_parts.append('The raw reading reached crisis range without a confirmed crisis event, so it is held one step below.')
    return {'short': short[:230], 'long': ' '.join(long_parts)}


# ============================================
# MAIN SCAN
# ============================================
# ════════════════════════════════════════════════════════════════════
# SPOKES  (v1.5.0 -- Nov 4 2026)
# spoke:{hub}:cuba is the first convention spoke_wheel_reader resolves. Until
# now Cuba reached the wheels only through crosstheater:cuba:fingerprint, which
# carries no China or Iran block -- so those wheels never saw Cuba at all.
# ════════════════════════════════════════════════════════════════════
CUBA_SPOKE_TTL = 30 * 3600     # seconds; outlasts the scan, the reader's 24h gate judges staleness

_CUBA_HUBS = {
    'russia': {'actor': 'russia_cuba_axis', 'relationship': 'patron_ally', 'name': 'Russia',
               'why': ("Havana's oldest patron: oil, wheat and diplomatic cover. Lourdes, the Soviet "
                       "listening post, closed in 2002; US officials say Russian intelligence is back.")},
    'china':  {'actor': 'china_cuba_axis', 'relationship': 'strategic_partner', 'name': 'China',
               'why': ("Lender, solar-park builder and rice donor. US officials say China runs listening "
                       "posts in Cuba (Bejucal and others); Beijing and Havana deny it.")},
    'iran':   {'actor': 'iran_cuba_axis', 'relationship': 'junior_partner', 'name': 'Iran',
               'why': ("A junior partner: diplomatic solidarity and some oil cooperation, now limited by "
                       "Iran's own war with the US and the oil blockade.")},
}


def _write_cuba_spokes(actor_results, result, articles=None):
    now = datetime.now(timezone.utc).isoformat()
    written = []

    def _traj(hub, level):
        prev = _redis_get(f'spoke:{hub}:cuba') or {}
        try:
            p = int(prev.get('level'))
        except (TypeError, ValueError):
            return {'direction': 'holding', 'level': level, 'confidence': 'no_evidence'}
        d = 'expanding' if level > p else ('contracting' if level < p else 'holding')
        return {'direction': d, 'level': level, 'confidence': 'reported'}

    # Oil deliveries are read on their own ladder (not by the axis actors), so a
    # corroborated Russian tanker arrival must reach the Russia spoke from here.
    _OIL_HINTS = {'russia': ('russia', 'rusia', 'ruso', 'rosneft'), 'iran': ('iran',), 'china': ('china', 'chino')}
    oil_by_hub = {}
    for sig in result.get('oil_tanker_signals') or []:
        t = (str(sig.get('article', '')) + ' ' + str(sig.get('phrase', ''))).lower()
        lv = int(sig.get('level', 0) or 0)
        if sig.get('evidence') != 'corroborated':
            lv = min(lv, 2)
        for hub, hints in _OIL_HINTS.items():
            if any(h in t for h in hints):
                if lv > oil_by_hub.get(hub, (0, ''))[0]:
                    oil_by_hub[hub] = (lv, sig.get('evidence', ''))

    for hub, cfg in _CUBA_HUBS.items():
        a = actor_results.get(cfg['actor']) or {}
        lvl = int(a.get('escalation_level', 0) or 0)
        oil_lv, oil_ev = oil_by_hub.get(hub, (0, ''))
        n = int(a.get('statement_count', 0) or 0)
        no = int(a.get('outlet_count', 0) or 0)
        tws = a.get('tripwires') or []
        answer = next((' '.join(x for x in (p['said'], p['did'], p['means']) if x) for p in (result.get('strike_meaning') or {}).get('partners') or []
                       if p['id'] == hub and p['status'] == 'confirmed'), '')
        conf = [t for t in tws if t.get('grade') == 'corroborated']
        once = [t for t in tws if t.get('grade') == 'single_source']
        if oil_lv >= 3 and oil_ev == 'corroborated' and not conf and lvl < 4:
            lvl = max(lvl, 3)
            top = (f"{cfg['name']}-Cuba: a {cfg['name']} oil tanker reached Cuba despite the US blockade "
                   "-- confirmed by 2+ outlets.")
            evidence = 'corroborated'
        elif conf and a.get('act_say') and any(t.get('tripwire') == a.get('escalation_phrase') for t in conf):
            top = f"{cfg['name']}-Cuba: {a['act_say']}"
            evidence = 'corroborated'
        elif conf:
            top = f"{cfg['name']}-Cuba: confirmed by 2+ outlets -- {conf[0]['tripwire'].replace('_', ' ')}."
            evidence = 'corroborated'
        elif once:
            top = f"{cfg['name']}-Cuba: reported by one outlet, not yet confirmed -- {once[0]['tripwire'].replace('_', ' ')}."
            evidence = 'single_source'
        elif answer and lvl < 3:
            top, evidence = f"{cfg['name']}-Cuba: {answer}", 'reported'
        elif n:
            top = (f"{cfg['name']}-Cuba: {n} items from {no} outlet{'s' if no != 1 else ''} -- "
                   + ('busier than usual.' if lvl >= 2 else 'routine ties (oil, aid, visits).'))
            evidence = 'reported'
        else:
            top = f"No {cfg['name']}-Cuba reporting reached the scanners this cycle -- unread, not calm."
            evidence = 'no_evidence'
        tj = _traj(hub, lvl)
        if evidence in ('corroborated', 'single_source', 'no_evidence'):
            tj['confidence'] = evidence
        if _redis_set(f'spoke:{hub}:cuba', {
                'ts': now, 'hub': hub, 'country': 'cuba', 'level': lvl,
                'top_signal': top, 'why': cfg['why'], 'items': n, 'outlets': no,
                'relationship': cfg['relationship'], 'trajectory': tj,
                # v1.7.0: what this hub says it would do if the US moved on Cuba
                'reaction_if_us_moves': (_partner_brief(result.get('regime_change_scenario'), hub)
                                         if _SCENARIO_AVAILABLE else None),
                'source': 'rhetoric_tracker_cuba v1.7.0'}, ttl=CUBA_SPOKE_TTL):
            written.append(hub)

    # The US side: pressure level, raised by the Venezuela-pattern read when
    # final-stage steps are confirmed. The top_signal answers "is Cuba next?".
    vp = result.get('venezuela_pattern') or {}
    us_lvl = max(int(result.get('us_pressure', 0) or 0),
                 int(vp.get('level', 0) or 0) if vp.get('final_confirmed') else 0)
    # Dec 27 2026: a mass departure by sea, or a Russian or Iranian military move in Cuba, is a
    # US matter at once. The US line follows it to L4. No country's own level moves with it.
    big = next((e for k, e in (result.get('l4_events') or {}).items()
                if e.get('level', 0) >= 4 and k != 'army' and e.get('kind') != 'fallen' and (k != 'disaster' or e.get('kind') == 'departure')), None)
    # Dec 28 2026: a US strike or a landing comes first, so an older ship headline cannot stand in for it.
    forces = result.get('us_forces_near_cuba') or {}
    if forces.get('level') == 4:
        big = forces
    if big:
        us_lvl = 4
    us_payload = {
            'ts': now, 'hub': 'us', 'country': 'cuba', 'level': us_lvl,
            'top_signal': ('US-Cuba: ' + big['say']) if big else vp.get('short') or 'US-Cuba: fuel blockade and regime-change pressure.',
            'why': ('Stated US goal is regime change. The checklist tracks the steps that came before '
                    'the Jan 2026 Maduro raid.'),
            'relationship': 'regime_change_pressure', 'trajectory': _traj('us', us_lvl),
            'venezuela_pattern': {k: vp.get(k) for k in ('level', 'in_place', 'total', 'final_confirmed',
                                                         'final_reported_once', 'final_rumour')} if vp else None,
            'source': 'rhetoric_tracker_cuba v1.5.0'}
    # Dec 24 2026: the level stays this tracker's own (the Venezuela-pattern
    # checklist); us_spokes.py adds the sourced headline and the plain sentence.
    try:
        import us_spokes
        us_payload = us_spokes.enrich(us_payload, 'cuba', articles or [], keep_level=True, hostile=True, lean='pressure')
        if big:
            us_payload['top_signal'] = 'US-Cuba: ' + big['say']
    except Exception as e:
        print(f'[Cuba Rhetoric] US spoke headline skipped: {str(e)[:80]}')
    if _redis_set('spoke:us:cuba', _plain_names(us_payload), ttl=CUBA_SPOKE_TTL):
        written.append('us')
    print(f'[Cuba Rhetoric] Spoke keys written: {written}')
    return written


def run_cuba_rhetoric_scan(force=False):
    """Full Cuba rhetoric scan. Returns result dict."""
    global _rhetoric_running

    with _rhetoric_lock:
        if _rhetoric_running and not force:
            print("[Cuba Rhetoric] Scan already running -- returning cached")
            cached = _redis_get(RHETORIC_CACHE_KEY)
            if cached:
                cached['from_cache'] = True
                return cached
            return {'success': False, 'error': 'Scan in progress'}
        _rhetoric_running = True

    try:
        print("[Cuba Rhetoric] Starting scan at " + datetime.now(timezone.utc).isoformat())
        start = time.time()

        # 1. Fetch all articles
        articles = _fetch_all_articles()
        # v1.4.0: stale evidence out before anything is scored
        articles, stale_dropped = drop_stale(articles, MAX_ARTICLE_AGE_DAYS)

        # v1.7.0: scenario feeds (Russian, Spanish, Portuguese, Chinese, English). The
        # scenario reads the whole pool BEFORE split_voice -- it shows state media as
        # what a government wants said, and never counts it as corroboration itself.
        _scn_pool, _scn_counts, _scn_scored = list(articles), {}, []
        if _SCENARIO_AVAILABLE:
            try:
                _scn_extra, _scn_counts = fetch_scenario_articles()
                _scn_extra, _ = drop_stale(_scn_extra, MAX_ARTICLE_AGE_DAYS)
                _seen = {a.get('url') or a.get('title') for a in _scn_pool}
                for _a in _scn_extra:
                    _k = _a.get('url') or _a.get('title')
                    if _k and _k not in _seen:
                        _seen.add(_k)
                        _scn_pool.append(_a)
                        _scn_scored.append(_a)
                _scn_scored, _ = split_voice(_scn_scored)
            except Exception as e:
                print(f"[Cuba Rhetoric] scenario feeds error: {str(e)[:120]}")

        # Dec 28 2026: the list of foreign state voices keeps only the items that name Cuba.
        _, _voice_items = split_voice([a for a in articles if _names_cuba(a)])
        articles, _ = split_voice(articles)      # v1.6.0
        if stale_dropped:
            print(f"[Cuba Rhetoric] Dropped {stale_dropped} items older than {MAX_ARTICLE_AGE_DAYS} days")

        # 2. Classify against 9 actors
        actor_results = _classify_articles(articles)

        # 3. Cross-theater context (Russia/Iran/China fingerprints); lifts nothing
        actor_results = _apply_crosstheater_reads(actor_results)

        # ──────────────────────────────────────────────────────────────────
        # 3a. PHASE 6 — Butterfly bundle (May 16, 2026)
        # Reads US fingerprint + jawboning fingerprints + atomic signals NOT
        # in the shared crosstheater dict. Layers ON TOP of step 3 boosts.
        # Hard-bounded threaded call so scan completes even if ME is slow.
        # ──────────────────────────────────────────────────────────────────
        butterfly_bundle = None
        if BUTTERFLY_AVAILABLE:
            from concurrent.futures import ThreadPoolExecutor, TimeoutError as _BFTimeout
            _bf_executor = ThreadPoolExecutor(max_workers=1)
            try:
                _bf_future = _bf_executor.submit(
                    read_butterfly_signals_via_proxy,
                    consumer_theater='cuba',
                    force=False,
                )
                try:
                    butterfly_bundle = _bf_future.result(timeout=25)
                except _BFTimeout:
                    print("[Cuba Rhetoric] ⏱️ Butterfly reader exceeded 25s — "
                          "abandoning (scan continues, no Phase 6 amplification)")
                    butterfly_bundle = None
                except Exception as e:
                    print(f"[Cuba Rhetoric] ⚠️ Butterfly reader error: "
                          f"{type(e).__name__}: {str(e)[:160]}")
                    butterfly_bundle = None
            finally:
                _bf_executor.shutdown(wait=False)

        butterfly_boosts_applied = []
        butterfly_stressors      = []
        butterfly_context_notes  = []
        if isinstance(butterfly_bundle, dict) and butterfly_bundle.get('success'):
            deltas    = butterfly_bundle.get('amplifier_actor_deltas', {}) or {}
            stressors = butterfly_bundle.get('upstream_stressors', []) or []
            notes     = butterfly_bundle.get('context_notes', []) or []

            # Dec 24 2026 (SCORING_NOTES.md): another country's level is context. It no
            # longer lifts a Cuban actor. The stressors and notes stay on the page.
            butterfly_stressors     = stressors
            butterfly_context_notes = notes

            print(f"[Cuba Rhetoric] Butterfly bundle received as context "
                  f"({len(stressors)} stressors, {len(notes)} notes, {len(deltas)} lifts not applied)")
        elif BUTTERFLY_AVAILABLE:
            print("[Cuba Rhetoric] Butterfly bundle unavailable this scan "
                  "(empty/fail-open) — Phase 6 amplification skipped")
        # ──────────────────────────────────────────────────────────────────
        # End Phase 6 butterfly block. Continue with normal scan flow.
        # ──────────────────────────────────────────────────────────────────

        # Dec 24 2026: US forces moving near Cuba, from the articles above and the
        # scenario feeds. An act, so two outlets are needed for L3.
        _us_forces = _us_forces_near_cuba(articles + _scn_scored)
        _us_forces, _events, _hold = _leaders_and_clock(articles + _scn_scored, _us_forces, _big_events(articles + _scn_scored))
        actor_results = _apply_forces(actor_results, _us_forces)
        print("[Cuba Rhetoric] US forces near Cuba: %s (%s)" % (_us_forces['grade'], ', '.join(_us_forces['outlets'])))
        actor_results = _apply_events(actor_results, _events)
        for _who, _ev in _events.items():
            print("[Cuba Rhetoric] Event: %s, L%d (%s)" % (_ev['act'], _ev['level'], ', '.join(_ev['outlets'])))

        # Dec 28 2026: signs that a strike is being prepared. Reports, not acts: L3 at most.
        _signs = {'signs': {}, 'level': 0, 'banner': None}
        try:
            _signs = _strike_signs(articles + _scn_scored + strike_signs.feeds(strike_signs.CUBA, _feed_bytes, lambda: time.sleep(0.4)), _us_forces)
            actor_results = _apply_signs(actor_results, _signs)
            for _k, _s in _signs['signs'].items():
                print("[Cuba Rhetoric] Strike sign: %s, %s, L%d (%s)" % (_k, _s['grade'], _s['level'], ', '.join(_s['outlets'])))
        except Exception as e:
            print(f"[Cuba Rhetoric] strike signs skipped: {type(e).__name__}: {str(e)[:100]}")

        # 3b. v2.1: Cross-actor signal sweep (migration, civilian pressure, oil tankers)
        global_signals = _classify_global_signals(articles)

        # 4. Compute three composite vectors
        vectors = _compute_vectors(actor_results)

        # 4b. v2.1: Compute migration net modifier + civilian pressure label
        migration_out_modifier_map = {0:0, 1:1, 2:2, 3:4, 4:6, 5:8}
        migration_return_modifier_map = {0:0, 1:-1, 2:-2, 3:-4, 4:-6, 5:-8}
        migration_out_mod    = migration_out_modifier_map.get(global_signals['migration_out_max'], 0)
        migration_return_mod = migration_return_modifier_map.get(global_signals['migration_return_max'], 0)
        migration_net_mod    = migration_out_mod + migration_return_mod

        # Migration net display label
        if global_signals['migration_out_max'] >= 3 and global_signals['migration_return_max'] >= 3:
            migration_net_label = 'Mixed Flows'
        elif global_signals['migration_out_max'] >= 3:
            migration_net_label = 'Outbound Pressure'
        elif global_signals['migration_return_max'] >= 3:
            migration_net_label = 'Return Activity'
        elif global_signals['migration_out_max'] >= 1 or global_signals['migration_return_max'] >= 1:
            migration_net_label = 'Background Movement'
        else:
            migration_net_label = 'Quiet'

        # Civilian Pressure Index — separate from rhetoric, feeds stability page
        civ_press_lvl = global_signals['civilian_pressure_max']
        # Boost civilian pressure if oil supply also flagged (no oil = blackouts)
        if global_signals['oil_tanker_max'] >= 4:
            # Active major shipment — relieves pressure slightly
            civ_press_lvl = max(0, civ_press_lvl - 1)

        civ_press_score = civ_press_lvl * 20  # 0-100 simple mapping
        civ_press_label_map = {
            0: 'Stable', 1: 'Background Strain', 2: 'Visible Strain',
            3: 'Active Crisis', 4: 'Severe Crisis', 5: 'Catastrophic',
        }
        civ_press_label = civ_press_label_map.get(civ_press_lvl, 'Stable')

        _meaning = _strike_meaning(_us_forces, _scn_pool, _events)      # Dec 28 2026: changes no level
        _ties = _us_ties(_scn_pool)
        _ties_words = cuba_us_ties.words(_ties)
        if _meaning:
            _meaning['effects'] = cuba_us_ties.into_effects(_meaning['effects'], _ties_words)
            _meaning['effect_reports'] = cuba_us_ties.effect_reports(_ties, _ties_words)

        # 5. Red Lines + So What (via signal interpreter)
        red_lines_triggered = []
        so_what = None
        if _INTERPRETER_AVAILABLE:
            try:
                red_lines_triggered = check_red_lines([a for a in articles if not _is_havana_media(a)], actor_results, struck=_us_forces['level'] == 4, events=_events,
                                                      strike_outlets=_us_forces['outlets'])
            except Exception as e:
                print(f"[Cuba Rhetoric] Red lines error: {str(e)[:120]}")
            try:
                scan_data_for_so_what = {'actors': actor_results, **vectors,
                                         'civilian_pressure_level': civ_press_lvl,
                                         'migration_out_level': global_signals['migration_out_max'],
                                         'oil_tanker_level': global_signals['oil_tanker_max']}
                historical_matches = build_historical_matches(
                    actor_results, {**vectors, 'civilian_pressure_level': civ_press_lvl}) \
                    if 'build_historical_matches' in globals() else []
                so_what = build_so_what(scan_data_for_so_what, red_lines_triggered, historical_matches,
                                        struck=_us_forces['level'] == 4)
                so_what = cuba_us_ties.into_so_what(cuba_strike_meaning.into_so_what(so_what, _meaning), _ties_words)
            except Exception as e:
                print(f"[Cuba Rhetoric] So What error: {str(e)[:120]}")

        # 6. Compute articles classified count
        articles_classified = sum(
            a.get('statement_count', 0) for a in actor_results.values()
        )

        # 7. Per-source count breakdowns (for Gold Standard pill strip on frontend)
        source_counts = _compute_source_counts(articles)

        scan_time = round(time.time() - start, 1)

        def _lvl(n):
            return ESCALATION_LEVELS.get(n, {}).get('label', 'Baseline')

        # Theatre-level headline score:
        # Cuba's theatre score = max of the three composite vectors
        raw_theatre_level = max(
            vectors.get('us_pressure', 0),
            vectors.get('regime_fracture', 0),
            vectors.get('adversary_access', 0),
            (_events.get('disaster') or {}).get('level', 0),      # Dec 27 2026: a disaster that spreads past Cuba
            (_events.get('unlisted') or {}).get('level', 0),      # ... or an event that no rule names (cuba_l4_acts.py)
            *[(_events.get(k) or {}).get('level', 0) for k in ('leader', 'army', 'five') if (_events.get(k) or {}).get('grade') == 'corroborated'],      # Dec 31 2026: cuba_hold.py
        )

        # ── L5 RESERVATION CONTRACT (v1.0.0 May 21 2026) ──
        # Compute L5 gate FIRST, then cap theatre_level at L4 if gate doesn't fire.
        # Cuba is most likely WHA tracker to trip L5 (econ collapse, humanitarian
        # crisis, US invasion rhetoric). Gate honors civilian_pressure detection.
        civ_press_lvl_for_gate     = global_signals.get('civilian_pressure_max', 0)
        migration_out_lvl_for_gate = global_signals.get('migration_out_max', 0)
        l5_gate = _compute_cuba_l5_gate(
            raw_theatre_level, vectors, actor_results,
            civ_press_lvl_for_gate, migration_out_lvl_for_gate, global_signals,
        )

        if _events.get('five'):                       # Dec 31 2026: the L5 events that the rules name (cuba_hold.py)
            l5_gate.update(kinetic=True, any=True, reason='Two or more outlets report this event: %s' % _events['five']['act'])
        # Cap at L4 if raw >= 5 but gate didn't fire on any axis
        if raw_theatre_level >= 5 and not l5_gate['any']:
            theatre_level = 4
            l5_capped = True
            print(f"[Cuba Rhetoric] L5 gate enforced: raw={raw_theatre_level} capped at L4 "
                  f"(reason: {l5_gate['reason']})")
        else:
            theatre_level = raw_theatre_level
            l5_capped = False

        # ── Build label + signal text for BLUF consumption ──
        label_map_cuba = {0: 'Monitoring', 1: 'Rhetoric', 2: 'Warning',
                          3: 'Direct Threat', 4: 'Coercion', 5: 'Active Crisis'}
        theatre_label = label_map_cuba.get(theatre_level, 'Monitoring')

        # Need civ_press_label + migration_net_label for signal text
        # These get assembled below; build placeholders here
        _civ_press_label_local = _lvl(civ_press_lvl_for_gate)
        _migration_net_label_local = migration_net_label  # already computed earlier

        signal_text = _build_cuba_signal_text(
            theatre_level, vectors, civ_press_lvl_for_gate,
            _civ_press_label_local, _migration_net_label_local, l5_capped,
        )

        # RUMINT read -- rides ALONGSIDE the threat level; never moves the score.
        # The unified `articles` pool already folds in Bluesky (Trump Truth Social
        # mirrors) + Telegram, which is exactly the jawboning corpus we want.
        cuba_rumint = {'active': False, 'band': 'off', 'label': '', 'driver': '',
                       'framing': 0, 'specificity': 0, 'reception': 0, 'corroboration': 0}
        if _INTERPRETER_AVAILABLE:
            try:
                # v1.1.0: reddit reception layer now actually populated (was [])
                _reddit_posts = _fetch_reddit_cuba()
                cuba_rumint = _score_rumint({'rumint_articles': articles,
                                             'rumint_reddit': _reddit_posts})
                if isinstance(cuba_rumint, dict):
                    cuba_rumint['reddit_posts_scanned'] = len(_reddit_posts)
            except Exception as _re:
                print(f"[Cuba Rhetoric] RUMINT error: {str(_re)[:100]}")

        # ── ELITE FRACTURE (v1.1.0 Slice 2) ──────────────────────────────
        # Rides alongside the threat level and NEVER moves it. The street and
        # palace reads are separate instruments answering separate questions;
        # folding one into the other would destroy the divergence that is the
        # whole finding (street calm + elite acute = the Madero shape).
        cuba_elite = {'band': 'unavailable', 'band_label': 'Elite read unavailable',
                      'lit_count': 0, 'composite': 0, 'components': []}
        if _ELITE_FRACTURE_AVAILABLE:
            try:
                cuba_elite = compute_elite_fracture(articles, actor_results,
                                                    country='cuba')
                print("[Cuba Elite] %s -- %d/7 components, composite %.1f"
                      % (cuba_elite.get('band_label', '?'),
                         cuba_elite.get('lit_count', 0),
                         cuba_elite.get('composite', 0)))
            except Exception as _ef:
                print(f"[Cuba Rhetoric] elite_fracture error: {str(_ef)[:120]}")

        # ── PRINCIPAL CADENCE (v1.1.0 Slice 3) ───────────────────────────
        # Record first, then read: today's scan becomes part of the baseline
        # it is judged against. Cadence history accrues in wall-clock time and
        # cannot be backfilled, so the recording runs even while the baseline
        # is still too thin to assert anything.
        cuba_cadence = {'ready': False, 'band': 'unavailable',
                        'prose': 'Cadence engine unavailable.'}
        if _CADENCE_AVAILABLE:
            try:
                _cadence_record(articles, country='cuba')
                cuba_cadence = compute_cadence('cuba')
                if cuba_cadence.get('ready'):
                    print("[Cuba Cadence] band=%s flagged=%s (%d days banked)"
                          % (cuba_cadence.get('band'),
                             cuba_cadence.get('flagged_count', 0),
                             cuba_cadence.get('days_banked', 0)))
                else:
                    print("[Cuba Cadence] baseline accumulating -- %d/%d days"
                          % (cuba_cadence.get('days_banked', 0),
                             cuba_cadence.get('days_required', 10)))
            except Exception as _ce:
                print(f"[Cuba Rhetoric] cadence error: {str(_ce)[:120]}")

        # ── PATRON AXIS (v1.2.0 Slice 4) ─────────────────────────────────
        # Passing civilian pressure enables the compound read: an oil-lifeline
        # patron under external pressure co-occurring with domestic scarcity is
        # a different analytical object from either signal alone, and the two
        # layers come from genuinely independent instruments.
        cuba_patrons = {'band': 'unavailable', 'band_label': 'Patron axis unavailable',
                        'patrons_live': 0, 'reads': []}
        if _PATRON_AXIS_AVAILABLE:
            try:
                cuba_patrons = compute_patron_axis(
                    'cuba', civilian_pressure_level=civ_press_lvl_for_gate)
                print("[Cuba Patrons] %s -- %d/%d live%s"
                      % (cuba_patrons.get('band_label', '?'),
                         cuba_patrons.get('patrons_live', 0),
                         cuba_patrons.get('patrons_total', 0),
                         (' | COMPOUND: ' + cuba_patrons['compound_read']['headline'])
                         if (cuba_patrons.get('compound_read') or {}).get('active') else ''))
            except Exception as _pe:
                print(f"[Cuba Rhetoric] patron_axis error: {str(_pe)[:120]}")

        result = {
            'success':               True,
            'theatre':               'Cuba',
            'theatre_level':         theatre_level,
            'theatre_escalation_label': _lvl(theatre_level),
            'theatre_color':         '#38bdf8',  # arctic scheme accent

            # ── L5 Reservation Contract fields (v1.0.0 May 21 2026) ──
            'theatre_label':         theatre_label,
            'signal_text_short':     signal_text['short'],
            'signal_text_long':      signal_text['long'],
            'l5_gate':               l5_gate,
            'raw_theatre_level':     raw_theatre_level,
            'l5_capped':             l5_capped,
            'source_class':          'hybrid',  # command-node for US/RU/CN/IR reads; absorber for civilian pressure

            # 9 actors
            'actors':                actor_results,
            # The act behind the level, when US forces near Cuba set it (level_reasons.py)
            'us_forces_near_cuba':   {k: _us_forces[k] for k in ('grade', 'level', 'outlets', 'say')},
            'l4_events':             {k: {x: v[x] for x in ('grade', 'level', 'kind', 'act', 'outlets', 'say', 'ripple')} for k, v in _events.items()},
            'level_act':             _level_act(_us_forces, _events, _meaning, _signs, _hold),
            'l4_clock':              cuba_hold.public(_hold),
            'strike_meaning':        _meaning,
            'us_ties':               _ties,          # Dec 28 2026: the US page reads it too

            # 3 composite vectors
            'us_pressure':           vectors.get('us_pressure', 0),
            'us_pressure_label':     vectors.get('us_pressure_label', 'Baseline'),
            'regime_fracture':       vectors.get('regime_fracture', 0),
            'regime_fracture_label': vectors.get('regime_fracture_label', 'Baseline'),
            'adversary_access':      vectors.get('adversary_access', 0),
            'adversary_access_label': vectors.get('adversary_access_label', 'Baseline'),

            # ── v2.1: Bidirectional Migration ──
            'migration_out_level':       global_signals['migration_out_max'],
            'migration_out_label':       _lvl(global_signals['migration_out_max']),
            'migration_return_level':    global_signals['migration_return_max'],
            'migration_return_label':    _lvl(global_signals['migration_return_max']),
            'migration_out_modifier':    migration_out_mod,
            'migration_return_modifier': migration_return_mod,
            'migration_net_modifier':    migration_net_mod,
            'migration_net_label':       migration_net_label,
            'migration_out_signals':     global_signals['migration_out_signals'],
            'migration_return_signals':  global_signals['migration_return_signals'],

            # ── v2.1: Civilian Pressure Index (separate from rhetoric score) ──
            'civilian_pressure_level':   civ_press_lvl,
            'civilian_pressure_score':   civ_press_score,
            'civilian_pressure_label':   civ_press_label,
            'civilian_pressure_signals': global_signals['civilian_pressure_signals'],

            # ── v2.1: Oil Tanker Tracking ──
            'oil_tanker_level':          global_signals['oil_tanker_max'],
            'oil_tanker_label':          _lvl(global_signals['oil_tanker_max']),
            'oil_tanker_signals':        global_signals['oil_tanker_signals'],

            # ── Phase 6: Butterfly bundle (cross-theater upstream signals) ──
            'butterfly_upstream_stressors': butterfly_stressors,
            'butterfly_context_notes':      butterfly_context_notes,
            'butterfly_boosts_applied':     butterfly_boosts_applied,

            # Interpreter output
            'red_lines':             red_lines_triggered,
            'so_what':               so_what,
            'rumint':                cuba_rumint,
            # v1.1.0 Slice 2 -- separate instrument, deliberately NOT folded
            # into regime_fracture or the theatre score.
            'elite_fracture':        cuba_elite,
            'principal_cadence':     cuba_cadence,
            'patron_axis':           cuba_patrons,

            # Metadata
            'total_articles':        len(articles),
            'articles_classified':   articles_classified,
            'source_counts':         source_counts,

            # Gold Standard pill strip fields (on regional dashboard if ever embedded)
            'articles_scanned':      len(articles),

            'scan_time_seconds':     scan_time,
            'scanned_at':            datetime.now(timezone.utc).isoformat(),
            'timestamp':             datetime.now(timezone.utc).isoformat(),
            'from_cache':            False,
            'refresh_triggered':     True,
            'version':               '1.9.0',
            'meanings':              CUBA_MEANINGS if _INTERPRETER_AVAILABLE else {},
            'evidence_rules': {
                'max_article_age_days': MAX_ARTICLE_AGE_DAYS,
                'stale_dropped':        stale_dropped,
                'gate_available':       _EVIDENCE_GATE,
                'note': ('Busier-than-usual reporting tops out at L2. A high-impact event needs two '
                         'separate outlets to count in full; one outlet reads as approaching; rumour '
                         'and hedged wording do not lift the level.'),
            },
        }

        # v1.5.0: "Is Cuba next?" -- the Venezuela-pattern checklist
        result['venezuela_pattern'] = None
        if _INTERPRETER_AVAILABLE and build_venezuela_pattern:
            try:
                result['venezuela_pattern'] = build_venezuela_pattern(
                    [a for a in articles + _scn_scored if not _is_havana_media(a)], struck=_us_forces['level'] == 4, ties=_ties)
            except Exception as e:
                print(f"[Cuba Rhetoric] Venezuela pattern error: {str(e)[:120]}")

        # v1.7.0: "If Washington moves" -- the regime-change scenario, read not forecast
        result['regime_change_scenario'] = None
        if _SCENARIO_AVAILABLE:
            try:
                result['regime_change_scenario'] = build_cuba_scenario(_scn_pool, _scn_counts)
                print(f"[Cuba Scenario] {result['regime_change_scenario']['short']}")
            except Exception as e:
                print(f"[Cuba Rhetoric] scenario error: {str(e)[:120]}")

        # v2.4: Build top_signals[] AFTER result dict (needs theatre_level + so_what)
        top_signals = []
        if _INTERPRETER_AVAILABLE:
            try:
                # Inject overall_level alias for build_top_signals compatibility
                # (interpreter expects overall_level; tracker uses theatre_level)
                result_for_signals = dict(result)
                result_for_signals['overall_level'] = result.get('theatre_level', 0)
                top_signals = build_top_signals(result_for_signals)
                print(f"[Cuba Rhetoric] top_signals: {len(top_signals)} emitted")
            except Exception as e:
                print(f"[Cuba Rhetoric] build_top_signals error: {str(e)[:120]}")
                top_signals = []
        if _SCENARIO_AVAILABLE and result.get('regime_change_scenario'):
            try:
                _ss = _scenario_top_signal(result['regime_change_scenario'])
                if _ss:
                    top_signals = list(top_signals or []) + [_ss]
            except Exception as e:
                print(f"[Cuba Rhetoric] scenario top signal error: {str(e)[:120]}")
        result['top_signals'] = sorted(top_signals or [], key=lambda s_: -int(s_.get('priority', 0) or 0))
        result['top_indicator'] = ''
        if _INTERPRETER_AVAILABLE:
            try:
                result['top_indicator'] = build_top_indicator(result)
            except Exception as e:
                print(f"[Cuba Rhetoric] top indicator error: {str(e)[:120]}")
        result['bluf'] = result['top_indicator']

        _attach_discipline(result, ripples=_RIPPLES.get('cuba'), actors=actor_results,
                           unasked_question=_UNASKED.get('cuba'), voice_items=_voice_items,
                           ripples_as_of=_RIPPLES_AS_OF)

        # Dec 23 2026: the shared level rule (level_gate.py) has the last word on
        # the theatre level, before anything is cached or written for other
        # trackers: volume reaches L2; L3 needs changing rhetoric or converging
        # threads; L4+ needs two kinds of support. The raw level stays in
        # result['level_gate'].
        try:
            import level_gate
            # A US strike or landing, or another L4 event, that two outlets report is its own evidence for L4.
            # Dec 31 2026: so are an L5 event, a leader's exit, and the clock of the last act (cuba_hold.py).
            _least, _why = _floor(_us_forces, _events, _signs, _hold)
            result = level_gate.apply(result, 'cuba', ladder=ESCALATION_LEVELS, floor=_least, floor_reason=_why, articles=articles)
            # Threats aimed at the country (SCORING_NOTES.md): a flag first, and L3 at most from a pattern.
            import threat_pairs
            result = threat_pairs.apply(result, 'cuba', articles + _scn_scored, ladder=ESCALATION_LEVELS)
            theatre_level = result.get('theatre_level', theatre_level)
            theatre_label = label_map_cuba.get(theatre_level, theatre_label)   # BLUF vocab
            result['theatre_label'] = theatre_label
        except Exception as _lg_err:
            print(f"[Cuba Rhetoric] level gate skipped: {str(_lg_err)[:80]}")

        # Dec 28 2026: after the level rule, so these headlines never move Cuba's own level.
        actor_results = _partner_lines(actor_results, articles + _scn_scored)

        if _signs.get('country'):       # after the level rule, so ships and diplomats lift nothing
            result['strike_signs'], result['strike_preparation'] = strike_signs.public(_signs), _signs['banner']

        result = _plain_names(result)   # Dec 27 2026: after every count, so no level can move

        # Write cache + history + fingerprint
        try:
            _last = _redis_get(RHETORIC_CACHE_KEY) or {}
            _was, _ties_new = _last.get('us_cuba_state'), cuba_us_ties.parts(_last.get('us_ties')) != cuba_us_ties.parts(result.get('us_ties'))
            result['us_cuba_state'] = _plain_names(_us_cuba_state(articles + _scn_scored, _was))
            if _us_forces['level'] == 4:       # Jan 2 2027: the source is the report of the strike, and the same one on every page
                result['level_act'] = us_cuba_state.cite(result.get('level_act'), result['us_cuba_state'], _us_forces['say'])
        except Exception as e:
            _was, _ties_new = None, False
            print(f"[Cuba Rhetoric] US strike state skipped: {type(e).__name__}: {str(e)[:100]}")
        _redis_set(RHETORIC_CACHE_KEY, result)
        if result.get('us_cuba_state'):
            _tell_us_page(_was, result['us_cuba_state'], _ties_new)
        _write_canonical_spoke_fingerprint(result)   # Rim Emission Pass
        try:
            result['spokes_written'] = _write_cuba_spokes(actor_results, result, articles)
        except Exception as e:
            print(f"[Cuba Rhetoric] Spoke write error: {str(e)[:120]}")
        # ── Canonical history snapshot (May 22 2026 reconciled schema) ──
        # Universal fields read by wha_regional_bluf.prose_v2:
        #   theatre_level, theatre_score, scanned_at, red_lines_count
        # Plus Cuba-specific vector levels (us_pressure / regime_fracture / adversary_access)
        _redis_lpush_trim(HISTORY_KEY, {
            'theatre_level':    theatre_level,
            'theatre_score':    result.get('theatre_score', 0),
            'scanned_at':       result['scanned_at'],
            'red_lines_count':  len(red_lines_triggered),
            'us_pressure':      vectors.get('us_pressure', 0),
            'regime_fracture':  vectors.get('regime_fracture', 0),
            'adversary_access': vectors.get('adversary_access', 0),
        })
        _write_crosstheater_fingerprint(
            actor_results, vectors,
            global_signals=global_signals,
            civ_press_lvl=civ_press_lvl,
            migration_net_mod=migration_net_mod,
        )

        print(f"[Cuba Rhetoric] Scan complete: theatre=L{theatre_level}, "
              f"us_pressure=L{vectors.get('us_pressure', 0)}, "
              f"fracture=L{vectors.get('regime_fracture', 0)}, "
              f"adversary=L{vectors.get('adversary_access', 0)} "
              f"({scan_time}s, {len(articles)} articles, {len(red_lines_triggered)} red lines)")

        return result

    except Exception as e:
        print(f"[Cuba Rhetoric] Scan error: {str(e)[:200]}")
        import traceback
        traceback.print_exc()
        return {'success': False, 'error': str(e)[:200]}
    finally:
        _rhetoric_running = False


def _compute_source_counts(articles):
    """Count articles per source type for Gold Standard pill strip."""
    counts = {
        'gdelt':    0,
        'rss':      0,
        'newsapi':  0,
        'brave':    0,
        'bluesky':  0,
        'telegram': 0,
        'reddit':   0,
    }
    for art in articles:
        ft = (art.get('feed_type') or '').lower()
        if ft in counts:
            counts[ft] += 1
        else:
            counts['rss'] += 1  # unknown = default to RSS bucket
    return counts


def get_cuba_rhetoric_cache():
    """Convenience: return cached scan result or None."""
    return _redis_get(RHETORIC_CACHE_KEY)


# ============================================
# BACKGROUND REFRESH
# ============================================
def _background_refresh():
    """Background thread: refresh every SCAN_INTERVAL_HOURS hours."""
    time.sleep(90)  # Boot delay (let Render warm up)
    while True:
        try:
            print("[Cuba Rhetoric] Background refresh starting...")
            run_cuba_rhetoric_scan(force=True)
        except Exception as e:
            print(f"[Cuba Rhetoric] Background refresh error: {str(e)[:80]}")
        time.sleep(SCAN_INTERVAL_HOURS * 3600)


def start_background_refresh():
    t = threading.Thread(target=_background_refresh, daemon=True)
    t.start()
    print("[Cuba Rhetoric] Background refresh thread started")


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


def register_cuba_rhetoric_endpoints(app):
    """Register /api/rhetoric/cuba endpoints on the Flask app."""

    @app.route('/api/rhetoric/cuba', methods=['GET'])
    def cuba_rhetoric():
        force = request.args.get('force', '').lower() in ('true', '1', 'yes')
        if force and not _force_allowed():
            force = False   # v1.4.0: one forced scan per 15 minutes

        if not force:
            cached = _redis_get(RHETORIC_CACHE_KEY)
            if cached:
                cached['from_cache'] = True
                return jsonify(cached)

        # Non-blocking scan with 25s timeout -- return cached if scan takes longer
        from concurrent.futures import ThreadPoolExecutor
        executor = ThreadPoolExecutor(max_workers=1)
        future = executor.submit(run_cuba_rhetoric_scan, True)
        executor.shutdown(wait=False)

        try:
            result = future.result(timeout=25)
            return jsonify(result)
        except Exception:
            cached = _redis_get(RHETORIC_CACHE_KEY)
            if cached:
                cached['from_cache'] = True
                cached['scan_triggered'] = True
                return jsonify(cached)
            return jsonify({'success': False, 'error': 'Scan timeout, no cache available'}), 503

    @app.route('/api/rhetoric/cuba/summary', methods=['GET'])
    def cuba_rhetoric_summary():
        cached = _redis_get(RHETORIC_CACHE_KEY)
        if not cached:
            return jsonify({'success': False, 'error': 'No data yet -- trigger a scan first'}), 404

        actors = cached.get('actors', {})
        return jsonify({
            'success':                True,
            'theatre_level':          cached.get('theatre_level', 0),
            'us_pressure':            cached.get('us_pressure', 0),
            'regime_fracture':        cached.get('regime_fracture', 0),
            'adversary_access':       cached.get('adversary_access', 0),
            'us_government_level':    actors.get('us_government',        {}).get('escalation_level', 0),
            'us_sanctions_level':     actors.get('us_sanctions_regulatory',{}).get('escalation_level', 0),
            'us_military_level':      actors.get('us_military_posture',  {}).get('escalation_level', 0),
            'cuban_government_level': actors.get('cuban_government',     {}).get('escalation_level', 0),
            'cuban_military_level':   actors.get('cuban_military_security',{}).get('escalation_level', 0),
            'cuban_dissidents_level': actors.get('cuban_dissidents',     {}).get('escalation_level', 0),
            'russia_cuba_level':      actors.get('russia_cuba_axis',     {}).get('escalation_level', 0),
            'china_cuba_level':       actors.get('china_cuba_axis',      {}).get('escalation_level', 0),
            'iran_cuba_level':        actors.get('iran_cuba_axis',       {}).get('escalation_level', 0),
            'red_lines_count':        len(cached.get('red_lines', [])),
            'scenario':               (cached.get('so_what') or {}).get('scenario', ''),
            'scanned_at':             cached.get('scanned_at', ''),
            'from_cache':             True,
        })

    @app.route('/api/rhetoric/cuba/history', methods=['GET'])
    def cuba_rhetoric_history():
        # v1.4.0: history is a Redis LIST (lpush); GET on a list always failed.
        history = []
        try:
            r = requests.get(f"{UPSTASH_REDIS_URL}/lrange/{HISTORY_KEY}/0/-1",
                             headers={'Authorization': f'Bearer {UPSTASH_REDIS_TOKEN}'}, timeout=5)
            for e in (r.json().get('result') or []):
                try:
                    history.append(json.loads(e))
                except (TypeError, ValueError):
                    continue
        except Exception as e:
            print(f"[Cuba Rhetoric] history read error: {str(e)[:80]}")
        return jsonify({'success': True, 'history': history, 'count': len(history)})

    print("[Cuba Rhetoric] Endpoints registered: /api/rhetoric/cuba, /summary, /history")
