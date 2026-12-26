"""
rhetoric_tracker_el_salvador.py -- El Salvador Rhetoric & Pressure Tracker v1.0.0
Asifah Analytics -- WHA backend -- built Dec 26 2026 (shared engine: wha_rhetoric_engine.py 1.3.0)

THE SO WHAT (why El Salvador matters)
  Local:    President Nayib Bukele asks for a third term on Feb 28 2027. The homicide
            rate fell by about 97% on police figures, and more than 90,000 people were
            jailed under emergency powers that Congress renews every 30 days.
  Regional: The "Bukele model" of mass arrests is copied or promised across Latin
            America. Since October 2026 it also fights abroad, in Haiti.
  Global:   The United States has paid El Salvador to hold people it deports, and about 27%
            of the economy is money that Salvadorans abroad send home.
  Unasked question: if Bukele pulls his troops out of Haiti after his vote, who holds
            the ground before Haiti votes on July 18, 2027?

THE LEVEL
  El Salvador starts at L2 (Rachel, Dec 26 2026), its own level: the fighting is not on
  its soil. While its army fights in Haiti the level does not go below L2. A loss of a
  few soldiers in Haiti is an L2 event here. L3 needs an event at home or a heavy loss.

A SMALL HUB, on purpose: lines to Haiti, Haiti's gangs, the United States and the
Dominican Republic. No Chinese or Russian line; China is a trade note on the page.

Honesty rules
  * Homicide figures are the police's own and use a narrow definition. Say so.
  * Prison deaths and torture reports are attributed to the groups that report them.
  * No report says that El Salvador plans to leave Haiti after February.
  * Asifah does not make its own predictions. This tracker reads what open sources
    report, to help inform geopolitical analysts.

Facts as of Dec 26 2026 (re-verify ~Feb 9 2027). Sources: Supreme Electoral Tribunal
(vote Feb 28 2027, five candidates); Legislative Assembly (58th extension of the state
of exception, Dec 23 2026, to Jan 25 2027; law of Sep 29 2026 on troops abroad); BCR
(remittances US$9,289.5 million Jan to Nov 2026); IMF (US$1.4 billion programme, Feb
2025); Congressional Research Service; EFE and Rio Times (Haiti rotation, Dec 2026).

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

import re

import haiti_hold
from wha_rhetoric_engine import CountryRhetoricTracker
from wha_ripples import RIPPLES, UNASKED, RIPPLES_AS_OF
from wha_migration_watch import (migration_actor, migration_read, migration_signal,
                                 MIGRATION_TRIPWIRE_PLAIN)

VERSION = '1.0.2'


def _p(*patterns):
    """Patterns for folded text: lower case, no accents."""
    return [re.compile(p) for p in patterns]


def haiti_mission_hold(articles, redis_get, redis_set, now=None):
    """L2 while El Salvador's army fights in Haiti. haiti_hold.py writes 'sv_left' when
    two outlets report that the troops came home; the hold then ends."""
    record = redis_get('haiti:hold_state')
    record = record if isinstance(record, dict) else {}
    if record.get('sv_left'):
        return {'floor': None, 'reason': '', 'info': {'floor': None, 'line': 'The troops came home from Haiti, so nothing holds the level.'}}
    return {'floor': 2, 'reason': 'its army fights in Haiti, and its own president asks for a new term on February 28, 2027' if _before_vote(now)
            else 'its army fights in Haiti',
            'info': {'floor': 2, 'line': 'The level does not go below L2 while El Salvador\u2019s army fights in Haiti.'}}


def _before_vote(now=None):
    from datetime import datetime, timezone
    return (now or datetime.now(timezone.utc)) < datetime(2027, 3, 1, 6, tzinfo=timezone.utc)


_SV = r"(?:salvadoran|salvadoren\w+|salvadorien\w*|el salvador(?:'s)?)"

ACTORS = {
    'bukele': {
        'name': 'President Bukele & the Government', 'flag': '🇸🇻', 'icon': '🏛️', 'vector': 'politics',
        'role': 'President Nayib Bukele, his party Nuevas Ideas, the Assembly it controls, and the cabinet',
        'baseline': 9,
        'keywords': ['bukele', 'nuevas ideas', 'asamblea legislativa', 'legislative assembly', 'casa presidencial', 'gustavo villatoro', 'merino monroy',
                     'felix ulloa'],
        'tripwires': [
            ('power_step', 3, _p(r"\b(?:dissolves|disuelve)\b[^.]{0,30}\b(?:assembly|asamblea|court|corte|party|partido)\b", r"\b(?:bans|proscribe|cancela)\b[^.]{0,30}\b(?:opposition party|opposition parties|partido\w* de oposicion|arena|fmln)\b")),
            ('leader_attack', 4, _p(r"\b(?:assassination attempt|atentado)\b[^.]{0,40}\bbukele\b", r"\bbukele\b[^.]{0,30}\b(?:shot|assassinated|baleado|asesinado)\b")),
        ],
    },
    'haiti_mission': {
        'name': 'The Army in Haiti', 'flag': '🇭🇹', 'icon': '🪖', 'vector': 'haiti',
        'role': 'About 2,000 to 2,500 Salvadoran soldiers who fight the gangs in Port-au-Prince. The first arrived on October 22, 2026',
        'baseline': 7,
        'keywords': ['haiti', 'port-au-prince', 'puerto principe', 'fuerza armada', 'tropas', 'troops', 'soldados', 'soldiers', 'tecnicos secuestrados',
                     'gang suppression force'],
        'requires_any': ['haiti', 'haitian', 'haitiano', 'haitianos', 'haitiana', 'haitianas', 'port-au-prince', 'puerto principe'],
        'tripwires': [
            ('heavy_losses', 3, _p(r"\b(?:1\d|[2-9]\d|dozens of|decenas de)\b[^.]{0,20}\b(?:salvadoran (?:soldiers|troops)|soldados salvadorenos|militares salvadorenos)\b[^.]{0,30}\b(?:killed|dead|muert\w+|murier\w+|fallec\w+)\b",
                                   r"\b(?:kills?|killed)\s+(?:at least )?(?:1\d|[2-9]\d|dozens of)\s+salvadoran (?:soldiers|troops)\b")),
            ('soldiers_killed', 2, _p(r"\bsalvadoran (?:soldiers?|troops?)\b[^.]{0,25}\b(?:killed|dead|die|dies|died)\b", r"\b(?:kill\w*|death of)\b[^.]{0,25}\bsalvadoran (?:soldiers?|troops?)\b",
                                      r"\b(?:soldados?|militares) salvadoren\w+\b[^.]{0,25}\b(?:muert\w+|muere\w*|murier\w+|fallec\w+|caid\w+)\b", r"\b(?:mueren?|murieron|fallece\w*)\b[^.]{0,30}\b(?:soldados?|militares)\b[^.]{0,30}\bhaiti\b")),
            ('troops_home', 2, _p(r"\b(?:bukele|el salvador)\b[^.]{0,40}\b(?:withdraws|withdrew|pulls out|retira|retiro)\b[^.]{0,40}\bhaiti\b", r"\b(?:last|all) (?:of the )?salvadoran (?:troops|soldiers)\b[^.]{0,30}\b(?:leave|left|home)\b") + haiti_hold.SV_EXIT),
            ('more_troops', 2, _p(r"\b(?:sends?|envia\w*|deploy\w*|despliega)\b[^.]{0,30}\b(?:more|additional|mas|\d{3,4}|\d,\d{3})\b[^.]{0,30}\b(?:troops|soldiers|soldados|tropas)\b[^.]{0,40}\bhaiti\b")),
            ('technicians_freed', 2, _p(r"\b(?:technicians|tecnicos)\b[^.]{0,40}\b(?:freed|rescued|released|found alive|liberad\w+|rescatad\w+)\b", r"\b(?:freed|rescued|released|liberan?|rescatan?)\b[^.]{0,30}\b(?:technicians|tecnicos)\b")),
        ],
    },
    'election': {
        'name': 'The Vote & the Opposition', 'flag': '🗳️', 'icon': '🗳️', 'vector': 'politics',
        'role': 'The February 28, 2027 vote: Bukele against four others, with no limit on terms since July 2025',
        'baseline': 6,
        'keywords': ['elecciones', 'election', 'elections', 'tse', 'tribunal supremo electoral', 'arena', 'fmln', 'reeleccion', 're-election', 'reelection', 'candidato',
                     'candidate', 'encuesta', 'poll', 'oposicion', 'opposition', 'third term', 'tercer mandato', 'voto en el exterior'],
        'tripwires': [
            ('deadly_unrest', 3, _p(r"\b(?:protest\w*|manifesta\w*|riot\w*|disturbios)\b[^.]{0,40}\b(?:killed|dead|muert\w+)\b", r"\b(?:killed|dead|muert\w+)\b[^.]{0,30}\b(?:protest\w*|manifesta\w*|disturbios)\b")),
            ('candidate_barred', 3, _p(r"\b(?:candidate|candidat[oa]|opposition leader)\b[^.]{0,30}\b(?:arrested|barred|disqualified|detained|capturad[oa]|inhabilitad[oa]|detenid[oa]|arrestad[oa])\b")),
            ('fraud_claim', 2, _p(r"\b(?:fraud|fraude|irregularit\w+|irregularidad\w*)\b[^.]{0,40}\b(?:election|elections|vote|elecciones|electoral|votacion)\b")),
        ],
    },
    'exception_state': {
        'name': 'Emergency Powers, Prisons & Gangs', 'flag': '⛓️', 'icon': '🔒', 'vector': 'security',
        'role': 'The state of exception since March 2022, the CECOT prison, MS-13 and Barrio 18, and reports of deaths in custody',
        'baseline': 7,
        'keywords': ['regimen de excepcion', 'estado de excepcion', 'state of exception', 'state of emergency', 'cecot', 'prison', 'carcel', 'penal', 'pandilla', 'pandillas',
                     'gang', 'gangs', 'ms-13', 'mara salvatrucha', 'barrio 18', 'homicidios', 'homicides', 'cristosal', 'human rights', 'derechos humanos', 'detenidos',
                     'tortura', 'torture'],
        'tripwires': [
            ('massacre_home', 3, _p(r"\b(?:massacre|masacre)\b[^.]{0,40}\bel salvador\b", r"\bel salvador\b[^.]{0,40}\b(?:massacre|masacre)\b", r"\b(?:prison riot|motin)\b[^.]{0,40}\b(?:killed|dead|muert\w+)\b")),
            ('exception_extended', 1, _p(r"\b(?:prorroga\w*|extends?|extended|amplia\w*|renews?)\b[^.]{0,30}\b(?:regimen de excepcion|estado de excepcion|state of (?:exception|emergency))\b")),
            ('exception_ends', 1, _p(r"\b(?:ends?|lifts?|levanta|termina|fin del)\b[^.]{0,20}\b(?:regimen de excepcion|estado de excepcion|state of (?:exception|emergency))\b")),
            ('critic_jailed', 2, _p(r"\b(?:journalist|lawyer|activist|periodista|abogad[oa]|activista|defensor[a]?)\b[^.]{0,30}\b(?:arrested|detained|jailed|capturad[oa]|detenid[oa]|arrestad[oa]|encarcelad[oa])\b")),
        ],
    },
    'us_el_salvador': {
        'name': 'The United States', 'flag': '🇺🇸', 'icon': '🦅', 'vector': 'us',
        'role': 'The deportation and prison deal, trade and a 10% tariff, protected status for Salvadorans, and support for the Haiti mission',
        'baseline': 6,
        'keywords': ['estados unidos', 'eeuu', 'ee.uu.', 'united states', 'washington', 'trump', 'rubio', 'embajada', 'embassy', 'deportados', 'deportees', 'cecot',
                     'tps', 'aranceles', 'tariffs', 'comalapa'],
        'requires_home': True,
        'requires_any': ['estados unidos', 'eeuu', 'ee.uu.', 'united states', 'u.s.', 'us', 'washington', 'trump', 'rubio', 'american', 'americans', 'estadounidense'],
        'tripwires': [
            ('us_rupture', 3, _p(r"\b(?:us|u\.s\.|united states|washington|trump|estados unidos)\b[^.]{0,40}\bsan(?:ctions?|ctioned|ciona\w*)\b[^.]{0,40}\b(?:bukele|el salvador|salvadoran|salvadoren\w+)\b", r"\b(?:us|u\.s\.|washington|estados unidos)\b[^.]{0,30}\b(?:suspends?|cuts?|suspende|corta)\b[^.]{0,20}\b(?:aid|visas?|ayuda)\b[^.]{0,30}\bel salvador\b")),
            ('us_deal', 2, _p(r"\b(?:signs?|signed|firma\w*|agreement|acuerdo|deal)\b[^.]{0,50}\b(?:united states|estados unidos|washington|trump)\b[^.]{0,40}\b(?:el salvador|bukele)\b", r"\b(?:el salvador|bukele)\b[^.]{0,40}\b(?:signs?|signed|firma\w*|deal|acuerdo)\b[^.]{0,40}\b(?:united states|estados unidos|washington|trump)\b")),
        ],
    },
    'migration': migration_actor('el_salvador', 'El Salvador', flag='🧳',
                                 demonyms=['salvadoreños', 'salvadorenos', 'salvadorans'],
                                 extra_keywords=['hermanos lejanos', 'diaspora', 'diáspora'], baseline=6),
    'economy': {
        'name': 'Money: the IMF, Bitcoin & Debt', 'flag': '💵', 'icon': '🏦', 'vector': 'economy',
        'role': 'The US$1.4 billion IMF programme, public debt, bitcoin holdings, exports of clothing, sugar and coffee',
        'baseline': 4,
        'keywords': ['fmi', 'imf', 'bitcoin', 'deuda', 'debt', 'bonos', 'bonds', 'bcr', 'banco central de reserva', 'exportaciones', 'exports', 'coffee', 'cafe',
                     'mineria', 'mining', 'gold', 'oro', 'inversion', 'investment'],
        'tripwires': [
            ('imf_break', 3, _p(r"\b(?:imf|fmi)\b[^.]{0,40}\b(?:suspends?|suspended|halts?|cancels?|suspende|cancela|congela)\b[^.]{0,40}\b(?:el salvador|program\w*|programa)\b", r"\bel salvador\b[^.]{0,40}\b(?:default|defaults|impago)\b")),
            ('imf_step', 1, _p(r"\b(?:imf|fmi)\b[^.]{0,40}\b(?:approves?|approved|disburs\w*|completes?|aprueba|desembols\w*)\b")),
            ('mining_step', 2, _p(r"\b(?:mining (?:concession|contract|licen[cs]e)|concesion minera|contrato minero|licencia minera)\b[^.]{0,60}\bel salvador\b", r"\bel salvador\b[^.]{0,60}\b(?:mining (?:concession|contract|licen[cs]e)|concesion minera|contrato minero)\b")),
        ],
    },
}

VECTORS = {
    'haiti': {'name': 'The War in Haiti', 'plain': 'the army in Haiti', 'actors': ['haiti_mission']},
    'politics': {'name': 'Bukele & the Vote', 'plain': 'Bukele and the vote', 'actors': ['bukele', 'election']},
    'security': {'name': 'Emergency Powers & Prisons', 'plain': 'emergency powers, prisons and gangs', 'actors': ['exception_state']},
    'us': {'name': 'The United States', 'plain': 'ties with the United States', 'actors': ['us_el_salvador']},
    'migration': {'name': 'Migration & Remittances', 'plain': 'migration and money sent home', 'actors': ['migration']},
    'economy': {'name': 'Money & Debt', 'plain': 'the IMF, debt and bitcoin', 'actors': ['economy']},
}

RED_LINES = [
    {'id': 'heavy_losses', 'label': 'A heavy loss in Haiti (10 or more soldiers)', 'tripwires': ['heavy_losses'],
     'why': 'Six Salvadoran soldiers have died in Haiti so far. A heavy loss before February 28 would test support for the mission at home.'},
    {'id': 'massacre', 'label': 'A massacre or a deadly prison riot at home', 'tripwires': ['massacre_home'],
     'why': 'In March 2022, 87 killings in one weekend led to the emergency powers that are still in force.'},
    {'id': 'vote', 'label': 'Deaths at a protest, or a rival candidate jailed or barred', 'tripwires': ['deadly_unrest', 'candidate_barred'],
     'why': 'The vote is legal because the Assembly removed term limits in July 2025. How rivals are treated is the test that is left.'},
    {'id': 'us_break', 'label': 'A break with the United States', 'tripwires': ['us_rupture'],
     'why': 'About nine of every ten dollars sent home come from the United States, and it is the largest export market.'},
    {'id': 'imf', 'label': 'The IMF programme stops, or a default', 'tripwires': ['imf_break'],
     'why': 'The programme is what keeps other lenders at the table while the country pays for a war abroad.'},
]
GREEN_LINES = [
    {'id': 'technicians', 'label': 'The four technicians come home', 'tripwires': ['technicians_freed'],
     'why': 'Bukele says that the troops leave Haiti that same day.'},
    {'id': 'exception_ends', 'label': 'The state of exception ends', 'tripwires': ['exception_ends'],
     'why': 'Normal courts and the right to a lawyer would return after almost five years.'},
    {'id': 'imf_step', 'label': 'The IMF approves the next payment', 'tripwires': ['imf_step'],
     'why': 'It shows that lenders still accept the budget, the war in Haiti included.'},
]

MEANINGS = {
    'politics': {
        'plain': ('Nayib Bukele has been president since 2019. The Assembly, which his party controls, removed the limit on terms in July 2025. '
                  'He now runs against four others on February 28, 2027 for a six-year term. Polls put him at about 55% to 60%.'),
        'global': 'Leaders across Latin America promise to copy his mass arrests. A third term makes the model look permanent.',
        'not_implied': 'High approval is not proof of a free contest. A rival who is jailed or barred is a sign that it is not.',
    },
    'haiti': {
        'plain': ('El Salvador sent about 2,000 to 2,500 soldiers to Haiti after an ambush on its technicians on October 18, 2026. Six soldiers have '
                  'died and four technicians are still missing. A law lets the troops stay to October 2027, and El Salvador says that it pays 90% of the cost.'),
        'global': 'It is a small state that fights far from home, by its own choice, with most of its force outside UN command.',
        'not_implied': 'On December 23, 293 soldiers chose to go home and others took their places. That is a rotation, not a pull-out.',
    },
    'security': {
        'plain': ('Congress first gave the emergency powers in March 2022 and renewed them for the 58th time on December 23, 2026. Police say that homicides '
                  'are down about 97% from 2019. Rights groups count more than 500 deaths in prison and many arrests with no proof.'),
        'global': 'The homicide count is the police\'s own and leaves out some killings, such as those by the police.',
        'not_implied': 'One more monthly extension is routine. An end to the powers, or a massacre, is not.',
    },
    'us': {
        'plain': ('The United States sends deportees to El Salvador and has paid it to hold some in the CECOT prison. Washington charges a 10% tariff on most '
                  'Salvadoran goods, but not on clothing. Protected status for Salvadorans expired on September 9, 2026, and no final decision is public.'),
        'global': 'Washington treats El Salvador as a model partner. That gives Bukele cover on elections and rights.',
        'not_implied': 'Praise is not a deal. A signed agreement, a sanction or a decision on protected status is.',
    },
    'migration': {
        'plain': ('Salvadorans abroad sent home US$9.3 billion from January to November 2026, up 2.9%. That money was about 27% of the economy in 2025, '
                  'and about 92% of it comes from the United States.'),
        'regional': 'Honduras and Guatemala live with the same risk: one decision in Washington can cut the largest source of income.',
        'not_implied': 'Stories about migrants are constant. A fall in money sent home, or an end to protected status, is the signal.',
    },
    'economy': {
        'plain': ('El Salvador uses the US dollar and holds bitcoin. A US$1.4 billion IMF programme started in February 2025. The IMF expected growth of about '
                  '4.5% in 2026. The Assembly added US$11.9 million for defence on December 17.'),
        'global': 'It was the first country to make bitcoin legal tender, and then gave most of that up to get the IMF loan.',
        'not_implied': 'A bitcoin purchase is not a policy change. A missed IMF review is.',
    },
}

TRIPWIRE_PLAIN = {
    'power_step': ('a move to close or ban an institution or a party', 'governance'),
    'leader_attack': ('an attack on the president', 'kinetic'),
    'heavy_losses': ('a heavy loss of Salvadoran soldiers in Haiti', 'kinetic'),
    'soldiers_killed': ('Salvadoran soldiers killed in Haiti', 'kinetic'),
    'troops_home': ('Salvadoran troops leaving Haiti', 'kinetic'),
    'more_troops': ('more Salvadoran troops for Haiti', 'kinetic'),
    'technicians_freed': ('the missing technicians freed', 'diplomatic'),
    'deadly_unrest': ('deaths at a protest', 'kinetic'),
    'candidate_barred': ('a candidate arrested or barred', 'governance'),
    'fraud_claim': ('claims of fraud in the vote', 'governance'),
    'massacre_home': ('a massacre or a deadly prison riot in El Salvador', 'kinetic'),
    'exception_extended': ('one more extension of the emergency powers', 'governance'),
    'exception_ends': ('an end to the emergency powers', 'governance'),
    'critic_jailed': ('a journalist, lawyer or activist jailed', 'governance'),
    'us_rupture': ('US sanctions or an aid cut', 'diplomatic'),
    'us_deal': ('a new deal with the United States', 'diplomatic'),
    'imf_break': ('a stop to the IMF programme, or a default', 'economic'),
    'imf_step': ('an IMF approval', 'economic'),
    'mining_step': ('a new mining licence or contract', 'economic'),
}
TRIPWIRE_PLAIN.update(MIGRATION_TRIPWIRE_PLAIN)

TRIPWIRE_MEANING = {
    'power_step': 'politics', 'leader_attack': 'politics', 'deadly_unrest': 'politics', 'candidate_barred': 'politics', 'fraud_claim': 'politics',
    'heavy_losses': 'haiti', 'soldiers_killed': 'haiti', 'troops_home': 'haiti', 'more_troops': 'haiti', 'technicians_freed': 'haiti',
    'massacre_home': 'security', 'exception_extended': 'security', 'exception_ends': 'security', 'critic_jailed': 'security',
    'us_rupture': 'us', 'us_deal': 'us', 'imf_break': 'economy', 'imf_step': 'economy', 'mining_step': 'economy',
    'mass_deportation_step': 'migration', 'tps_decision': 'migration', 'remittance_shock': 'migration', 'caravan_departs': 'migration',
    'third_country_deal': 'us',
}

SO_WHAT_RULES = [
    {'tripwires': ['leader_attack'], 'weight': 8.0,
     'confirmed': 'Two or more outlets report an attack on the president. Power in El Salvador sits with one man, so the question is who gives orders now, in San Salvador and in Haiti.'},
    {'tripwires': ['heavy_losses'], 'weight': 7.0,
     'confirmed': 'El Salvador took a heavy loss in Haiti. Watch whether Bukele sends more troops or sets a date to leave.'},
    {'tripwires': ['troops_home'], 'weight': 6.8,
     'confirmed': 'Salvadoran troops are leaving Haiti. Watch who takes over their positions before Haiti votes on July 18.',
     'single': 'One outlet reports that Salvadoran troops are leaving Haiti. No second outlet confirms it yet.'},
    {'tripwires': ['massacre_home'], 'weight': 6.4,
     'confirmed': 'Mass violence is back at home. The last time, in March 2022, it led to the emergency powers within one day.'},
    {'tripwires': ['deadly_unrest', 'candidate_barred', 'power_step'], 'weight': 6.0,
     'confirmed': 'The contest changed: deaths at a protest, or a rival arrested or barred. Watch whether Washington says anything.'},
    {'tripwires': ['us_rupture', 'remittance_shock', 'tps_decision'], 'weight': 5.6,
     'confirmed': 'A US step touches the money that Salvadorans send home, or their right to stay. That money is about 27% of the economy.'},
    {'tripwires': ['imf_break'], 'weight': 5.4,
     'confirmed': 'The IMF programme is in doubt. The country pays most of the cost of its war in Haiti from the same budget.'},
    {'tripwires': ['technicians_freed'], 'weight': 5.2,
     'confirmed': 'The technicians are free. Bukele said that his troops leave Haiti that same day, so watch for a date.'},
    {'tripwires': ['soldiers_killed'], 'weight': 4.6,
     'confirmed': 'Salvadoran soldiers died in Haiti. Each loss before February 28 tests how voters see the mission.'},
]
VECTOR_SO_WHAT = {
    'haiti': (3.6, 'There is more news than usual about the army in Haiti. ' + MEANINGS['haiti']['not_implied']),
    'politics': (3.4, 'There is more news than usual about Bukele and the vote. ' + MEANINGS['politics']['not_implied']),
    'security': (3.0, 'There is more news than usual about emergency powers and prisons. ' + MEANINGS['security']['not_implied']),
    'us': (2.8, 'There is more news than usual about ties with the United States. ' + MEANINGS['us']['not_implied']),
    'migration': (2.6, 'There is more news than usual about migration. ' + MEANINGS['migration']['not_implied']),
    'economy': (2.4, 'There is more news than usual about money and debt. ' + MEANINGS['economy']['not_implied']),
}
STANDING_SO_WHAT = [
    ('The question that few people ask: if Bukele pulls his troops out of Haiti after his vote on February 28, who holds the ground before Haiti votes '
     'on July 18? No report says that he plans to. The law lets them stay to October 2027, but he has tied their return to four missing technicians.'),
    'Asifah does not make its own predictions. This tracker reads what open sources report about El Salvador, to help inform geopolitical analysts.',
]

CONFIG = {
    'unasked_question': UNASKED['el_salvador'], 'ripples': RIPPLES['el_salvador'], 'ripples_as_of': '2026-12-26',
    'slug': 'el_salvador', 'name': 'El Salvador', 'flag': '🇸🇻', 'version': VERSION, 'facts_as_of': '2026-12-26',
    'hold': haiti_mission_hold,
    'actors': ACTORS, 'vectors': VECTORS,
    'rss_feeds': {},
    'google_queries': [
        ('Bukele', 'es-419', 'US'), ('El Salvador elecciones 2027', 'es-419', 'US'), ('soldados salvadoreños Haití', 'es-419', 'US'),
        ('régimen de excepción El Salvador', 'es-419', 'US'), ('remesas El Salvador', 'es-419', 'US'), ('El Salvador FMI deuda', 'es-419', 'US'),
        ('El Salvador Estados Unidos deportados', 'es-419', 'US'),
        ('Bukele', 'en-US', 'US'), ('El Salvador election', 'en-US', 'US'), ('Salvadoran troops Haiti', 'en-US', 'US'), ('El Salvador prison CECOT', 'en-US', 'US'),
        ('site:elsalvador.com', 'es-419', 'US'), ('site:laprensagrafica.com', 'es-419', 'US'), ('site:elfaro.net', 'es-419', 'US'),
        ('site:diario.elmundo.sv', 'es-419', 'US'),
    ],
    'gdelt_en': ['Bukele El Salvador', 'Salvadoran troops Haiti'],
    'gdelt_es': ['Bukele', 'El Salvador elecciones'],
    'newsapi_queries': ['Bukele', 'El Salvador election', 'El Salvador Haiti troops'],
    'brave_queries': ['El Salvador news', 'Bukele election', 'El Salvador Haiti troops'],
    # A copper-mining town in Chile and streets elsewhere carry the name.
    'scrub': ['mina el salvador', 'el salvador, chile', 'division salvador', 'codelco salvador', 'salvador, brazil', 'salvador de bahia'],
    'context_terms': ('el salvador', 'salvadoran', 'salvadorans', 'salvadoreño', 'salvadoreños', 'salvadoreña', 'salvadoreñas', 'san salvador', 'bukele',
                      'cecot', 'nuevas ideas', 'tecoluca', 'comalapa'),
    'own_outlets': ('elsalvador.com', 'el diario de hoy', 'la prensa grafica', 'laprensagrafica', 'el faro', 'elfaro.net', 'diario el mundo', 'elmundo.sv',
                    'diario el salvador', 'diarioelsalvador', 'diario co latino', 'contrapunto', 'gatoencerrado', 'revista factum', 'la noticia sv'),
    'own_tld': '.sv/',
    'foreign_markers': ('honduras', 'guatemala', 'nicaragua', 'costa rica', 'mexico', 'venezuela', 'colombia', 'argentina', 'milei', 'ecuador', 'noboa'),
    'exclusions': {
        'massacre_home': _p(r"\banniversar\w*|\baniversario|\bhaiti\w*|\bmozote\b|\b19[78]\d\b|\bhonduras\b|\bmexico\b|\becuador\b|\bguatemala\b"),
        'troops_home': _p(r"\bwill\b|\bwould\b|\bcould\b|\bif\b|\bwhen\b|\buntil\b|\breplac\w*|\breempla\w*|\brelev\w*|\brotat\w*|\bvolunt\w*|\bchose\b|\boptar\w*|\bcuando\b|\bhasta\b") + [haiti_hold._NOT_PULLOUT],
        'technicians_freed': _p(r"\buntil\b|\bwhen\b|\bunless\b|\bif\b|\bdemand\w*|\bstill missing\b|\bhasta\b|\bcuando\b"),
        'candidate_barred': _p(r"\bhonduras\b|\bguatemala\b|\bperu\b|\bvenezuela\b|\bcolombia\b|\bnicaragua\b|\bbrazil\b|\bbrasil\b"),
        'deadly_unrest': _p(r"\bhaiti\w*|\bperu\b|\bmexico\b|\bhonduras\b"),
        'us_rupture': _p(r"\bcuba\b|\bvenezuela\b|\bnicaragua\b|\blifts?\b|\blevanta\b|\bhaiti\w*"),
        'critic_jailed': _p(r"\bnicaragua\b|\bvenezuela\b|\bguatemala\b|\bhonduras\b"),
        'imf_break': _p(r"\bargentina\b|\becuador\b|\bhonduras\b"),
        'imf_step': _p(r"\bargentina\b|\becuador\b|\bhonduras\b"),
    },
    'red_lines': RED_LINES, 'green_lines': GREEN_LINES,
    'meanings': MEANINGS, 'tripwire_plain': TRIPWIRE_PLAIN, 'tripwire_meaning': TRIPWIRE_MEANING,
    'actor_meaning': {'bukele': 'politics', 'election': 'politics', 'haiti_mission': 'haiti', 'exception_state': 'security', 'us_el_salvador': 'us',
                      'migration': 'migration', 'economy': 'economy'},
    'vector_pressure': {'haiti': 'kinetic', 'politics': 'governance', 'security': 'governance', 'us': 'diplomatic', 'migration': 'humanitarian',
                        'economy': 'economic'},
    'so_what_rules': SO_WHAT_RULES, 'vector_so_what': VECTOR_SO_WHAT, 'standing_so_what': STANDING_SO_WHAT,
    'quiet_so_what': ('The news on El Salvador is quiet in this scan. These events would change that: a heavy loss in Haiti, a rival candidate arrested, '
                      'a massacre at home, or a US decision on protected status.'),
    'background': MEANINGS['politics']['plain'],
    'spokes': [
        ('us', 'us_el_salvador', 'hemispheric_partner',
         'Washington has paid El Salvador to hold people it deports, and about 92% of the money sent home comes from the United States.'),
        ('haiti_gangs', 'haiti_mission', 'adversary',
         'Gangs in Haiti ambushed four Salvadoran technicians in October 2026. El Salvador\'s army now fights the gangs in Port-au-Prince.'),
        ('dominican_republic', 'haiti_mission', 'security_partner',
         'The Dominican Republic gives El Salvador\'s troops logistics and intelligence. It is the closest friendly ground to the fight in Haiti.'),
    ],
    'spoke_options': {
        'haiti_gangs': {'hostile': True, 'lines': {
            'pressure': 'El Salvador\'s soldiers and Haiti\'s gangs are fighting, and it is in the news.',
            'mixed': 'El Salvador\'s fight with Haiti\'s gangs is in the news, and so is talk of a deal.',
            'talks': 'Talk of a deal between El Salvador and Haiti\'s gangs is in the news.',
            'support': 'El Salvador and Haiti\'s gangs are named together in the news.'}},
        'dominican_republic': {'lines': {
            'support': 'Dominican help for El Salvador\'s troops in Haiti is in the news.',
            'talks': 'El Salvador and the Dominican Republic are talking about Haiti.',
            'migration': 'Deportations to Haiti are in the news beside El Salvador\'s mission.'}},
    },
    'hub_names': {'us': 'US', 'haiti_gangs': "Haiti's gangs", 'dominican_republic': 'Dominican Republic'},
    'fingerprints': {'el_salvador_haiti_exit': ['troops_home'], 'el_salvador_heavy_losses': ['heavy_losses'],
                     'el_salvador_us_rupture': ['us_rupture']},
    'extra_reads': {'migration': migration_read('el_salvador')},
    'extra_signals': [migration_signal('el_salvador', 'migration', actor='migration')],
}

tracker = CountryRhetoricTracker(CONFIG)


def scan_el_salvador_rhetoric(force=False):
    return tracker.scan(force=force)


def register_el_salvador_rhetoric_endpoints(app, force_gate=None, start_background=True):
    tracker.register(app, force_gate=force_gate, start_background=start_background, warmup_seconds=660)
