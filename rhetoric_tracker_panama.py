"""
rhetoric_tracker_panama.py -- Panama Rhetoric & Pressure Tracker v1.0.0
Asifah Analytics -- WHA backend -- built Dec 6 2026 (shared engine: wha_rhetoric_engine.py 1.1.1)

THE SO WHAT (why Panama matters)
  Local:    a small dollarised trade-and-banking state run by President José
            Raúl Mulino (since July 2024), with no army since 1990, a mining
            fight (Cobre Panamá) that brought the country to a standstill in
            2023, and a canal whose water also supplies half the population.
  Regional: the hinge of the hemisphere -- the Darién Gap (the migrant route
            that collapsed in 2025), cocaine routes from Colombia, and the
            Colón Free Zone.
  Global:   the canal. About 5% of world seaborne trade; the main route for
            US Gulf grain and LNG to Asia. And since 2025 the front line of
            the US-China contest in the Americas: Panama left the Belt and
            Road (Feb 2025), signed a security MOU letting US troops rotate
            through canal-area facilities without permanent bases (Apr 2025),
            and its Supreme Court annulled CK Hutchison's port concessions at
            Balboa and Cristóbal (Jan 2026). Beijing warned of a "heavy price";
            Hutchison went to arbitration.
  Unasked question: if El Niño squeezes the canal while Washington and
            Beijing fight over its ports, who does Panama keep happy -- and
            who pays more to ship?

LANGUAGES (Rachel, Dec 6 2026: scan in every language of those who engage in
Panama): English and Spanish everywhere; Chinese (simplified and
traditional) on Google News for Beijing's and Hong Kong's side of the ports
fight. Articles stay in their original language on the page.

Honesty rules
  * Panama has had no army since 1990. Security reporting means the police,
    SENAFRONT (border) and SENAN (coast guard) -- and US forces under the MOU.
  * "Taking back the canal" rhetoric is not an event. A US deployment, a
    Panamanian protest that turns deadly, or a canal restriction is.
  * The canal's water state comes from panama_canal_watch.py (ACP data) and
    is read here as context; reporting volume never sets the canal's state.

Dated facts (re-verify ~Jan 6 2027): Mulino president since Jul 1 2024; BRI exit
announced Feb 2025; US-Panama security MOU Apr 9 2025 (rotational access, no
permanent bases); Hutchison port concessions annulled by the Supreme Court
Jan 29 2026, terminals handed to interim operators (Maersk / MSC units) Feb 23
2026; Cobre Panamá idle since Nov 2023, stockpile processing under a separate
permit, restart talks authorised, a state partnership recommended Sep 30 2026;
Darién crossings ~280 in Jun 2025-May 2026 vs ~166,000 a year earlier; El Niño
draft restrictions at the Neopanamax locks from Aug 2026.

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

from wha_rhetoric_engine import CountryRhetoricTracker
from wha_ripples import RIPPLES, UNASKED, RIPPLES_AS_OF

VERSION = '1.0.0'

ACTORS = {
    'mulino_government': {
        'name': 'The Presidency (Mulino)', 'flag': '🇵🇦', 'icon': '🏛️', 'vector': 'governance',
        'role': 'President José Raúl Mulino (since Jul 2024), the cabinet, the National Assembly, the social-security (CSS) reform fight',
        'baseline': 6,
        'keywords': ['mulino', 'presidente de panama', 'panamanian president', 'asamblea nacional', 'gabinete',
                     'caja de seguro social', 'css', 'ley 462', 'huelga', 'strike', 'protesta', 'protest', 'sindicato',
                     'suntracs', 'estado de urgencia', 'state of emergency', 'bocas del toro', 'contraloria'],
        'tripwires': [
            ('state_of_emergency', 3, ['declara estado de urgencia', 'declara estado de emergencia',
                                       'declares state of emergency', 'suspende garantias', 'suspends constitutional guarantees']),
            ('deadly_protest', 3, ['muerto en protesta', 'muertos en protestas', 'killed in protest', 'protester killed',
                                   'muere manifestante', 'deaths during protests']),
            ('general_strike', 2, ['huelga general', 'general strike', 'paro nacional', 'national strike', 'huelga indefinida']),
            ('cabinet_crisis', 2, ['renuncia el ministro', 'renuncia la ministra', 'minister resigns', 'crisis de gabinete']),
            # Dec 27 2026, the ripple sets the level (leader_exit.py).
            ('impeachment_move', 2, ['juicio politico', 'impeachment', 'revocatoria de mandato']),
        ],
    },
    'canal_operations': {
        'name': 'The Canal: Water & Operations', 'flag': '🚢', 'icon': '💧', 'vector': 'canal',
        'role': 'The Panama Canal Authority (ACP): Gatun Lake, draft and transit limits, El Niño, tolls, the Río Indio reservoir',
        'baseline': 7,
        'keywords': ['panama canal', 'canal de panama', 'canal authority', 'autoridad del canal', 'acp', 'gatun', 'gatún',
                     'alhajuela', 'neopanamax', 'panamax', 'calado', 'draft restriction', 'transitos diarios', 'daily transits',
                     'el nino', 'el niño', 'rio indio', 'río indio', 'peajes', 'tolls', 'slot auction', 'subasta de cupos',
                     'esclusas', 'locks', 'vazquez', 'espino de marotta', '巴拿马运河', '巴拿馬運河'],
        'requires_any': ['canal', 'gatun', 'gatún', 'neopanamax', 'panamax', 'esclusas', 'rio indio', 'río indio',
                         '运河', '運河'],
        'tripwires': [
            ('canal_transit_cut', 4, ['reduce los transitos diarios', 'recorta los transitos', 'cuts daily transits',
                                      'reduces daily transits', 'limits daily transits', 'transit restrictions panama canal',
                                      'reduce el numero de transitos']),
            ('canal_draft_cut', 3, ['reduce el calado', 'restriccion de calado', 'restricciones de calado',
                                    'draft restriction', 'draft restrictions', 'reduces draft', 'cuts draft', 'lowers draft',
                                    'maximum draft', 'neopanamax draft', 'cuts neopanamax draft', 'calado maximo',
                                    'calado a', 'draft limit', 'draft limits']),
            ('canal_closure', 4, ['canal closed', 'cierra el canal', 'cierre del canal', 'canal blocked', 'bloqueo del canal',
                                  'esclusas cerradas']),
            ('canal_water_alert', 2, ['nivel del lago gatun', 'gatun lake level', 'water-saving measures', 'medidas de ahorro de agua',
                                      'sequia canal', 'drought panama canal']),
            ('canal_restrictions_lifted', 2, ['levanta las restricciones', 'lifts restrictions', 'eases draft', 'aumenta el calado',
                                              'increases daily transits', 'aumenta los transitos']),
        ],
    },
    'china_panama': {
        'name': 'China-Panama: the Ports Fight', 'flag': '🇨🇳', 'icon': '🐉', 'vector': 'china',
        'role': 'CK Hutchison\'s annulled Balboa and Cristóbal concessions, the arbitration, the new tender, Beijing\'s "heavy price", the BRI exit',
        'baseline': 5,
        'keywords': ['hutchison', 'ck hutchison', 'panama ports company', 'panama ports', 'balboa', 'cristobal', 'cristóbal',
                     'arbitraje', 'arbitration', 'licitacion de puertos', 'port tender', 'ruta de la seda', 'belt and road',
                     'franja y la ruta', 'embajada china', 'chinese embassy', 'china panama', 'beijing', 'pekin', 'pekín',
                     'heavy price', 'precio alto', 'cuarto puente', 'fourth bridge', 'colon free zone', 'zona libre de colon',
                     '和记港口', '和記港口', '长江和记', '長江和記', '巴拿马港口', '巴拿馬港口', '一带一路', '巴拿马', '巴拿馬'],
        'requires_any': ['china', 'chino', 'china', 'chinese', 'beijing', 'pekin', 'pekín', 'hutchison', 'panama ports',
                         'belt and road', 'ruta de la seda', 'franja y la ruta', '中国', '中國', '和记', '和記', '一带一路'],
        'tripwires': [
            ('china_retaliation', 3, ['china sanciona a panama', 'china sanctions panama', 'china retaliates against panama',
                                      'represalia china', 'restricts imports from panama', 'suspende importaciones de panama',
                                      'pays a heavy price', 'pagara un alto precio', '对巴拿马采取反制', '反制措施']),
            ('arbitration_move', 2, ['arbitraje hutchison', 'hutchison arbitration', 'arbitration against panama',
                                     'demanda de arbitraje', 'tribunal arbitral', 'icc arbitration']),
            ('port_tender_step', 2, ['licitacion de los puertos de balboa', 'licitacion de balboa y cristobal', 'port tender',
                                     'new concession balboa', 'nueva concesion portuaria', 'adjudica la concesion']),
            ('hutchison_deal', 2, ['blackrock hutchison', 'hutchison sale', 'venta de puertos hutchison', 'msc blackrock']),
            ('taiwan_relink', 3, ['restablece relaciones con taiwan', 'relaciones diplomaticas con taiwan',
                                  'restores ties with taiwan', 'recognise taiwan', 'recognize taiwan']),
        ],
    },
    'us_panama': {
        'name': 'US-Panama: Sovereignty & Security', 'flag': '🇺🇸', 'icon': '🦅', 'vector': 'us',
        'role': '"Take back the canal" rhetoric, the 2025 security MOU (rotational US troops, no permanent bases), free passage for US warships, SOUTHCOM',
        'baseline': 6,
        'keywords': ['estados unidos panama', 'us panama', 'trump panama', 'rubio panama', 'hegseth', 'southcom', 'comando sur',
                     'tropas estadounidenses', 'us troops', 'memorandum de entendimiento', 'memorandum of understanding',
                     'tratado de neutralidad', 'neutrality treaty', 'soberania del canal', 'canal sovereignty', 'take back the canal',
                     'retomar el canal', 'panamax 2026', 'buques de guerra', 'warships', 'fort sherman', 'howard'],
        'requires_any': ['estados unidos', 'eeuu', 'ee.uu.', 'united states', 'u.s.', 'us troops', 'us military', 'washington', 'trump', 'rubio',
                         'hegseth', 'southcom', 'comando sur', 'pentagon', 'pentagono'],
        'tripwires': [
            ('us_force_threat', 3, ['military force to take the canal', 'fuerza militar para tomar el canal',
                                    'not rule out military force panama', 'no descarta la fuerza militar']),
            ('us_deployment', 3, ['despliegue de tropas estadounidenses en panama', 'us troops deploy to panama',
                                  'us troops arrive in panama', 'llegan tropas estadounidenses', 'us marines panama']),
            ('us_base_push', 3, ['bases militares permanentes', 'permanent us bases', 'permanent military bases in panama',
                                 'base militar estadounidense en panama']),
            ('sovereignty_protest', 2, ['protesta soberania', 'protest over sovereignty', 'marcha contra el memorandum',
                                        'protesta contra tropas', 'anti-us protest panama']),
            ('free_passage_deal', 2, ['paso gratuito', 'free passage', 'first and free', 'exencion de peajes', 'toll-free passage']),
        ],
    },
    'cobre_mining': {
        'name': 'Cobre Panamá & Mining', 'flag': '⛏️', 'icon': '🟧', 'vector': 'economy',
        'role': 'The idled Cobre Panamá copper mine (First Quantum), restart talks, the state-partnership option, the mining moratorium, protest risk',
        'baseline': 5,
        'keywords': ['cobre panama', 'cobre panamá', 'first quantum', 'minera panama', 'minera panamá', 'mina de cobre',
                     'copper mine', 'moratoria minera', 'mining moratorium', 'reapertura de la mina', 'mine restart', 'molto',
                     'moltó', 'donoso', 'mineria'],
        'tripwires': [
            ('mine_restart_deal', 3, ['acuerdo para reabrir la mina', 'reapertura de cobre panama aprobada', 'agreement to restart',
                                      'deal to reopen cobre panama', 'cobre panama restart agreed', 'firma el acuerdo minero']),
            ('mining_protest', 3, ['protestas contra la mineria', 'protestas contra la mina', 'anti-mining protest',
                                   'protests against the mine', 'marcha contra la mina']),
            ('mine_talks_step', 2, ['negociacion con first quantum', 'talks with first quantum', 'empresa minera estatal',
                                    'state mining company', 'auditoria de cobre panama', 'cobre panama audit']),
        ],
    },
    'darien_migration': {
        'name': 'Darién & Migration', 'flag': '🌿', 'icon': '🚶', 'vector': 'migration',
        'role': 'The Darién Gap (near-empty since 2025), the southbound "reverse flow" by boat, deportation flights, SENAFRONT',
        'baseline': 4,
        'keywords': ['darien', 'darién', 'tapon del darien', 'darien gap', 'migrantes', 'migrants', 'flujo inverso',
                     'reverse flow', 'senafront', 'migracion', 'deportacion', 'deportation', 'lajas blancas', 'bajo chiquito',
                     'puerto obaldia', 'necocli', 'guna yala'],
        'requires_any': ['darien', 'darién', 'migra', 'migrant', 'deport', 'senafront', 'flujo inverso', 'reverse flow'],
        'tripwires': [
            ('darien_surge', 3, ['aumento de migrantes por el darien', 'repunte de migrantes en el darien',
                                 'surge of migrants darien', 'migrants return to the darien', 'darien crossings rise']),
            ('migrant_deaths', 3, ['migrantes muertos', 'naufragio de migrantes', 'migrants drowned', 'migrant boat capsized',
                                   'mueren migrantes']),
            ('deportation_flights', 2, ['vuelo de deportacion', 'deportation flight', 'vuelos de repatriacion']),
        ],
    },
    'crime_security': {
        'name': 'Crime, Cocaine & Money', 'flag': '💀', 'icon': '🔫', 'vector': 'security',
        'role': 'Cocaine through ports and the Pacific, Colón gangs (Bagdad, Calor Calor), money laundering, the FATF watch',
        'baseline': 5,
        'keywords': ['narcotrafico', 'narcotráfico', 'cocaina', 'cocaína', 'cocaine', 'incautacion', 'incautación', 'seizure',
                     'pandilla', 'pandillas', 'gang', 'bagdad', 'calor calor', 'homicidios', 'homicides', 'lavado de dinero',
                     'money laundering', 'gafi', 'fatf', 'lista gris', 'grey list', 'senan', 'policia nacional',
                     'clan del golfo', 'gulf clan'],
        'tripwires': [
            ('major_seizure', 2, ['toneladas de cocaina', 'tons of cocaine', 'tonnes of cocaine', 'record seizure',
                                  'incautacion record']),
            ('gang_violence_spike', 3, ['masacre', 'massacre', 'ola de violencia', 'wave of violence', 'toque de queda',
                                        'curfew colon']),
            ('fatf_listing', 3, ['lista gris del gafi', 'fatf grey list panama', 'panama added to grey list',
                                 'regresa a la lista gris', 'eu blacklist panama', 'lista negra de la ue']),
        ],
    },
}

VECTORS = {
    'governance': {'name': 'Governance & the Street', 'plain': 'politics and protest', 'actors': ['mulino_government']},
    'canal': {'name': 'The Canal', 'plain': 'the canal\'s water and operations', 'actors': ['canal_operations']},
    'china': {'name': 'China & the Ports', 'plain': 'China and the canal ports', 'actors': ['china_panama']},
    'us': {'name': 'US Alignment & Sovereignty', 'plain': 'US-Panama relations', 'actors': ['us_panama']},
    'economy': {'name': 'Copper & the Economy', 'plain': 'Cobre Panamá and the economy', 'actors': ['cobre_mining']},
    'migration': {'name': 'Darién & Migration', 'plain': 'the Darién and migration', 'actors': ['darien_migration']},
    'security': {'name': 'Crime & Money', 'plain': 'crime and illicit money', 'actors': ['crime_security']},
}

RED_LINES = [
    {'id': 'canal_cut', 'label': 'The canal cuts daily transits or closes', 'tripwires': ['canal_transit_cut', 'canal_closure'],
     'why': 'A transit cut is a global shipping event: in 2023-24 it sent slot auction prices to records and ships round South America.'},
    {'id': 'china_price', 'label': 'China retaliates against Panama over the ports', 'tripwires': ['china_retaliation'],
     'why': 'Beijing promised a "heavy price". Whether it pays out -- trade, investment, ships -- tells every small state what siding with Washington costs.'},
    {'id': 'us_force', 'label': 'US talk of force or a deployment beyond the MOU', 'tripwires': ['us_force_threat', 'us_base_push'],
     'why': 'The 2025 MOU allows rotational US troops but no permanent bases. Pushing past it reopens the sovereignty fight that defined Panama for a century.'},
    {'id': 'street', 'label': 'A state of emergency or deaths at protests', 'tripwires': ['state_of_emergency', 'deadly_protest'],
     'why': 'The 2023 mining protests shut the country for weeks. Water, the mine and the US presence are all street issues.'},
]
GREEN_LINES = [
    {'id': 'canal_eases', 'label': 'Canal restrictions lifted or eased', 'tripwires': ['canal_restrictions_lifted'],
     'why': 'Water back, draft back, slots back: the canal returns to full capacity.'},
]

MEANINGS = {
    'politics': {
        'plain': ('José Raúl Mulino has been president since July 2024. His term runs to 2029; Panama\'s presidents serve one '
                  'five-year term. Pension reform (2025) and the Cobre Panamá mine have both put people in the streets.'),
        'not_implied': 'Strikes and marches are normal Panamanian politics; deaths and emergency decrees are not.',
    },
    'canal': {
        'plain': ('The canal runs on fresh water from Gatun Lake. In a dry year the Panama Canal Authority cuts the maximum draft '
                  '(ships carry less) and then the number of daily transits. A severe El Niño was forecast for late 2026 and '
                  'draft limits at the Neopanamax locks began tightening in August 2026.'),
        'global': ('About 5% of world seaborne trade and the main route for US Gulf grain and LNG to Asia. When the canal tightens, '
                   'freight costs rise and ships reroute via the Strait of Magellan or Suez.'),
        'not_implied': 'A busy news week about the canal is not a restriction. Only an ACP notice or the lake level changes the read.',
    },
    'china': {
        'plain': ('Panama left China\'s Belt and Road in February 2025. In January 2026 its Supreme Court annulled CK Hutchison\'s '
                  'concessions at Balboa and Cristóbal, the ports at each end of the canal; interim operators took over in February '
                  'and Hutchison went to arbitration. Beijing warned Panama would pay a "heavy price".'),
        'global': ('Whether Beijing\'s price is ever paid -- and how -- is read by every small state weighing Washington against Beijing.'),
        'not_implied': 'Angry statements from Beijing are not retaliation. A trade measure, a sanction or a cancelled deal is.',
    },
    'us': {
        'plain': ('Washington made the canal a first-term priority of the second Trump administration. An April 2025 MOU lets US '
                  'troops rotate through Panamanian facilities for training and exercises; Panama refused permanent bases.'),
        'global': ('The canal is the clearest test of the administration\'s Western Hemisphere doctrine: influence without '
                   'occupation, or something more.'),
        'not_implied': '"Take back the canal" rhetoric is not an event. A deployment, a base request or a sovereignty protest is.',
    },
    'economy': {
        'plain': ('Cobre Panamá (First Quantum) was about 1.5% of world copper before the Supreme Court shut it in November 2023 '
                  'after nationwide protests. Stockpiled ore is being processed under a separate permit (to about mid-2027); a '
                  'government commission recommended a restart through a state partnership in September 2026.'),
        'global': 'A restart adds copper to a tight world market; a botched one brings back the 2023 protests.',
        'not_implied': 'Talks are not a restart. A signed agreement or a permit is.',
    },
    'migration': {
        'plain': ('The Darién Gap carried a record 520,000 people north in 2023. After the 2025 US crackdown it emptied: officials '
                  'counted about 280 crossings from June 2025 to May 2026, against about 166,000 a year earlier. The flow now runs '
                  'south, by boat along the Caribbean coast.'),
        'regional': 'A rise in Darién crossings would be the first sign that northbound migration is restarting anywhere in the hemisphere.',
        'not_implied': 'Stories about the Darién\'s past are background. Only new crossing numbers or deaths change the read.',
    },
    'security': {
        'plain': ('Panama sits on the cocaine route from Colombia; its ports and Pacific coast see some of the world\'s largest '
                  'seizures. Colón\'s gangs drive most violent crime. The country left the FATF grey list in 2023.'),
        'not_implied': 'Big seizures are routine here and are partly a sign of enforcement, not of collapse.',
    },
}

TRIPWIRE_PLAIN = {
    'state_of_emergency': ('a state of emergency', 'governance'),
    'deadly_protest': ('deaths at a protest', 'kinetic'),
    'general_strike': ('a general strike', 'governance'),
    'cabinet_crisis': ('a cabinet crisis', 'governance'),
    'impeachment_move': ('an impeachment or recall move', 'governance'),
    'canal_transit_cut': ('the canal cutting daily transits', 'economic'),
    'canal_draft_cut': ('the canal cutting the maximum draft', 'economic'),
    'canal_closure': ('the canal closed or blocked', 'economic'),
    'canal_water_alert': ('a canal water alert', 'economic'),
    'canal_restrictions_lifted': ('canal restrictions eased', 'economic'),
    'china_retaliation': ('Chinese retaliation against Panama', 'diplomatic'),
    'arbitration_move': ('a step in Hutchison\'s arbitration', 'diplomatic'),
    'port_tender_step': ('a step in the new port tender', 'economic'),
    'hutchison_deal': ('a move on the Hutchison ports sale', 'economic'),
    'taiwan_relink': ('talk of restoring ties with Taiwan', 'diplomatic'),
    'us_force_threat': ('US talk of force over the canal', 'kinetic'),
    'us_deployment': ('a US troop deployment to Panama', 'kinetic'),
    'us_base_push': ('a push for permanent US bases', 'diplomatic'),
    'sovereignty_protest': ('a sovereignty protest', 'governance'),
    'free_passage_deal': ('a free-passage deal for US warships', 'diplomatic'),
    'mine_restart_deal': ('a deal to restart Cobre Panamá', 'economic'),
    'mining_protest': ('protests against mining', 'governance'),
    'mine_talks_step': ('a step in the Cobre Panamá talks', 'economic'),
    'darien_surge': ('a rise in Darién crossings', 'humanitarian'),
    'migrant_deaths': ('migrant deaths', 'humanitarian'),
    'deportation_flights': ('deportation flights', 'humanitarian'),
    'major_seizure': ('a major cocaine seizure', 'kinetic'),
    'gang_violence_spike': ('a spike in gang violence', 'kinetic'),
    'fatf_listing': ('a money-laundering listing (FATF / EU)', 'economic'),
}
TRIPWIRE_MEANING = {
    'state_of_emergency': 'politics', 'deadly_protest': 'politics', 'general_strike': 'politics',
    'cabinet_crisis': 'politics', 'impeachment_move': 'politics', 'sovereignty_protest': 'us',
    'canal_transit_cut': 'canal', 'canal_draft_cut': 'canal', 'canal_closure': 'canal', 'canal_water_alert': 'canal',
    'canal_restrictions_lifted': 'canal', 'china_retaliation': 'china', 'arbitration_move': 'china',
    'port_tender_step': 'china', 'hutchison_deal': 'china', 'taiwan_relink': 'china', 'us_force_threat': 'us',
    'us_deployment': 'us', 'us_base_push': 'us', 'free_passage_deal': 'us', 'mine_restart_deal': 'economy',
    'mining_protest': 'economy', 'mine_talks_step': 'economy', 'darien_surge': 'migration',
    'migrant_deaths': 'migration', 'deportation_flights': 'migration', 'major_seizure': 'security',
    'gang_violence_spike': 'security', 'fatf_listing': 'security',
}

SO_WHAT_RULES = [
    {'tripwires': ['canal_transit_cut', 'canal_closure'], 'weight': 7.0,
     'confirmed': ('The canal is cutting traffic, confirmed by 2+ outlets. That is a global shipping event: higher freight for US '
                   'grain and LNG to Asia, more ships via Magellan, and a water fight inside Panama.'),
     'single': 'One outlet reports the canal cutting traffic; check the ACP\'s own notices before treating it as confirmed.'},
    {'tripwires': ['china_retaliation'], 'weight': 6.4,
     'confirmed': ('Beijing\'s "heavy price" is being paid, confirmed by 2+ outlets. Every small state weighing Washington against '
                   'Beijing is watching what siding with the US costs.'),
     'single': 'One outlet reports Chinese retaliation against Panama; not yet corroborated.'},
    {'tripwires': ['us_force_threat', 'us_deployment', 'us_base_push'], 'weight': 6.0,
     'confirmed': ('A US security step beyond rhetoric is confirmed. The line Panama drew in 2025 was rotational troops yes, '
                   'permanent bases no -- watch whether that line holds.')},
    {'tripwires': ['state_of_emergency', 'deadly_protest', 'mining_protest'], 'weight': 5.6,
     'confirmed': ('Street pressure is confirmed. In Panama the street has stopped a mine (2023) before; water, copper and the '
                   'US presence are all issues that can bring people out.')},
    {'tripwires': ['canal_draft_cut', 'canal_water_alert'], 'weight': 4.8,
     'confirmed': ('Draft limits or water alerts are confirmed: the first step of the 2023 pattern. Ships carry less cargo per '
                   'transit before any slot is cut.')},
    {'tripwires': ['mine_restart_deal'], 'weight': 4.6,
     'confirmed': ('A Cobre Panamá restart deal is confirmed: copper back on a tight world market, and the protest question reopened.')},
    {'tripwires': ['darien_surge', 'migrant_deaths'], 'weight': 4.4,
     'confirmed': ('The Darién is moving again. A rise in crossings would be the first sign northbound migration is restarting in '
                   'the hemisphere.')},
    {'tripwires': ['arbitration_move', 'port_tender_step', 'hutchison_deal'], 'weight': 3.8,
     'confirmed': 'The ports file moved. Who runs Balboa and Cristóbal next decides whether the canal\'s two ends are US-aligned for decades.'},
]
VECTOR_SO_WHAT = {
    'canal': (3.4, 'Canal reporting is busier than usual. ' + MEANINGS['canal']['not_implied']),
    'china': (3.2, 'China-Panama reporting is busier than usual -- watch for a trade measure, not just words.'),
    'us': (3.0, 'US-Panama reporting is busier than usual. ' + MEANINGS['us']['not_implied']),
    'migration': (2.8, 'Darién and migration reporting is up. ' + MEANINGS['migration']['not_implied']),
}
STANDING_SO_WHAT = [
    ('The unasked question: if El Niño squeezes the canal while Washington and Beijing fight over its ports, who does Panama '
     'keep happy -- and who pays more to ship?'),
    ('The canal\'s water comes first: the lake moves weeks before the ships do. The canal-watch card on the stability page '
     'reads the Panama Canal Authority\'s own lake data.'),
]
DRIFT_PROFILE = {
    'inroad_actor': 'china_panama', 'counter_actor': 'us_panama',
    'inroad_tripwires': ('china_retaliation', 'arbitration_move', 'taiwan_relink'),
    'counter_tripwires': ('us_deployment', 'free_passage_deal', 'port_tender_step', 'us_base_push'),
    'so_what': {
        'US-anchored': ('Panama reads US-anchored this cycle: out of the Belt and Road, the Hutchison ports gone, US troops '
                        'rotating through. China is a customer and a litigant, not a pull.'),
        'Contested': ('China and the US are both active on Panama this cycle -- Beijing through the arbitration and trade, '
                      'Washington through security. Panama is trying to keep both from setting the terms.'),
        'Drifting': ('Chinese moves on Panama are outpacing Washington\'s this cycle. After the ports ruling, that would mean '
                     'Beijing is collecting its "heavy price" or rebuilding its position.'),
        'Realigning': ('Sustained Chinese pressure with little US response would test whether Panama\'s 2025-26 turn holds.'),
    },
    'leading_indicators': [
        'The port tender -- who wins Balboa and Cristóbal long term',
        'The Hutchison arbitration -- a ruling or a settlement',
        'Chinese trade measures against Panama, if any',
        'US troop rotations under the 2025 MOU -- and any base request',
        'Canal tolls or priority for US warships',
    ],
}


def _canal_read(redis_get):
    return redis_get('panama:canal:watch') or {}


def _canal_signal(t, ctx):
    r = ctx['extras'].get('canal') or {}
    st = r.get('state')
    lvl = {'disrupted': 4, 'restricted': 3, 'early_warning': 2, 'watch': 1}.get(st)
    if not lvl:
        return []
    water = r.get('water') or {}
    return [t.sig('canal_watch', lvl, 'Panama Canal: ' + (r.get('headline') or st.replace('_', ' ')),
                  ' '.join(x for x in (water.get('reading'), r.get('so_what')) if x), 'economic', 'canal',
                  actor='canal_operations', kind='canal_data',
                  sources=[{'title': 'Panama Canal Authority -- Gatun Lake water data', 'url': water.get('source_page', ''),
                            'source': 'ACP'}])]


CONFIG = {
    'unasked_question': UNASKED['panama'], 'ripples': RIPPLES['panama'], 'ripples_as_of': RIPPLES_AS_OF,
    'slug': 'panama', 'name': 'Panama', 'flag': '🇵🇦', 'version': VERSION, 'facts_as_of': '2026-12-06',
    'actors': ACTORS, 'vectors': VECTORS,
    'rss_feeds': {
        'prensa': {'url': 'https://www.prensa.com/arc/outboundfeeds/rss/?outputType=xml', 'name': 'La Prensa (Panamá)',
                   'language': 'es', 'max': 60},
        'newsroom_panama': {'url': 'https://www.newsroompanama.com/feed', 'name': 'Newsroom Panama', 'language': 'en', 'max': 40},
    },
    'google_queries': [
        ('Panamá Mulino', 'es-419', 'PA'), ('Canal de Panamá', 'es-419', 'PA'), ('Cobre Panamá', 'es-419', 'PA'),
        ('Darién migrantes', 'es-419', 'PA'), ('Panamá Hutchison puertos', 'es-419', 'PA'),
        ('Panamá Estados Unidos canal soberanía', 'es-419', 'PA'), ('Panamá narcotráfico Colón', 'es-419', 'PA'),
        ('Panama Canal', 'en-US', 'US'), ('Panama Mulino', 'en-US', 'US'), ('Panama Hutchison ports arbitration', 'en-US', 'US'),
        ('Cobre Panama First Quantum', 'en-US', 'US'), ('Panama China canal', 'en-US', 'US'),
        # Chinese-language side of the ports fight (Beijing and Hong Kong); the 4th item is Google's edition code
        ('巴拿马 港口 长江和记', 'zh-CN', 'HK', 'HK:zh-Hant'), ('巴拿马运河', 'zh-CN', 'HK', 'HK:zh-Hant'),
        ('巴拿馬 和記 港口', 'zh-TW', 'TW', 'TW:zh-Hant'),
    ],
    'gdelt_en': ['Panama Canal', 'Panama Mulino', 'Cobre Panama', 'Darien Gap'],
    'gdelt_es': ['Canal de Panamá', 'Panamá Mulino'],
    'newsapi_queries': ['Panama Canal', 'Panama Mulino', 'Cobre Panama'],
    'brave_queries': ['Panama Canal news', 'Panama Mulino news', 'Panama ports Hutchison'],
    # Look-alikes that are not Panama: a Florida city, a Connecticut town, a 2016 leak.
    'scrub': ['panama city beach', 'panama city, florida', 'panama city, fla', 'panama city fl', 'panama city florida',
              'bay county', 'darien, connecticut', 'darien ct', 'darien, ct', 'darien, illinois', 'darien, georgia',
              'panama papers', 'panama hat', 'panama hats'],
    'context_terms': ('panama', 'panamá', 'panameno', 'panameño', 'panamena', 'panameña', 'panamanian', 'panamanians',
                      'mulino', 'canal de panama', 'panama canal', 'gatun', 'gatún', 'colon free zone', 'zona libre de colon',
                      'cobre panama', 'darien', 'darién', 'senafront', 'senan',
                      'bocas del toro', 'chiriqui', 'chiriquí', 'veraguas', 'guna yala', '巴拿马', '巴拿馬'),
    'own_outlets': ('la prensa (panama)', 'prensa.com', 'newsroom panama', 'newsroompanama', 'tvn', 'tvn-2.com',
                    'la estrella de panama', 'laestrella.com.pa', 'telemetro', 'critica.com.pa', 'panamaamerica'),
    'own_tld': '.com.pa/',
    'foreign_markers': ('mexico', 'colombia elecciones', 'venezuela', 'argentina', 'milei', 'chile', 'peru', 'costa rica elecciones'),
    'exclusions': {
        'canal_closure': ('suez', 'canal de suez', 'canal de isabel', 'kiel', 'erie'),
        'deadly_protest': ('2023', 'aniversario', 'anniversary', 'kenya', 'nepal'),
        'china_retaliation': ('australia', 'japon', 'japan', 'philippines', 'filipinas', 'lituania', 'lithuania'),
        'us_force_threat': ('greenland', 'groenlandia', 'venezuela', 'iran'),
        'migrant_deaths': ('mediterraneo', 'mediterranean', 'canarias', 'rio grande', 'texas'),
        'darien_surge': ('2023', '2022'),
        'fatf_listing': ('removed from', 'sale de la lista', 'exits the grey list', 'salio de la lista'),
    },
    'red_lines': RED_LINES, 'green_lines': GREEN_LINES,
    'meanings': MEANINGS, 'tripwire_plain': TRIPWIRE_PLAIN, 'tripwire_meaning': TRIPWIRE_MEANING,
    'actor_meaning': {'mulino_government': 'politics', 'canal_operations': 'canal', 'china_panama': 'china',
                      'us_panama': 'us', 'cobre_mining': 'economy', 'darien_migration': 'migration',
                      'crime_security': 'security'},
    'vector_pressure': {'governance': 'governance', 'canal': 'economic', 'china': 'diplomatic', 'us': 'diplomatic',
                        'economy': 'economic', 'migration': 'humanitarian', 'security': 'kinetic'},
    'so_what_rules': SO_WHAT_RULES, 'vector_so_what': VECTOR_SO_WHAT, 'standing_so_what': STANDING_SO_WHAT,
    'quiet_so_what': ('Panama reads quiet this cycle. What would change that: the canal cutting transits, Chinese retaliation '
                      'over the ports, a US deployment beyond the 2025 MOU, a Cobre Panamá deal or protests, or the Darién '
                      'filling up again.'),
    'background': MEANINGS['politics']['plain'],
    'drift_profile': DRIFT_PROFILE, 'drift_meaning': 'china',
    'spokes': [
        ('us', 'us_panama', 'inbound_target',
         'Washington\'s canal campaign: Panama left the Belt and Road (Feb 2025), signed a security MOU letting US troops rotate '
         'through canal-area facilities (Apr 2025), and annulled the Hutchison port concessions (Jan 2026).'),
        ('china', 'china_panama', 'ruptured',
         'Panama left the Belt and Road (Feb 2025) and its Supreme Court annulled CK Hutchison\'s Balboa and Cristóbal '
         'concessions (Jan 2026). Beijing warned of a "heavy price"; Hutchison is in arbitration.'),
    ],
    'hub_names': {'us': 'US', 'china': 'China'},
    'fingerprints': {'panama_canal_restriction': ['canal_transit_cut', 'canal_closure', 'canal_draft_cut'],
                     'panama_china_retaliation': ['china_retaliation'],
                     'panama_street_crisis': ['state_of_emergency', 'deadly_protest']},
    'extra_reads': {'canal': _canal_read},
    'extra_signals': [_canal_signal],
}

tracker = CountryRhetoricTracker(CONFIG)


def scan_panama_rhetoric(force=False):
    return tracker.scan(force=force)


def register_panama_rhetoric_endpoints(app, force_gate=None, start_background=True):
    tracker.register(app, force_gate=force_gate, start_background=start_background, warmup_seconds=420)
