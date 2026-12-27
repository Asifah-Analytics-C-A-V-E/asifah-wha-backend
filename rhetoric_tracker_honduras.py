"""
rhetoric_tracker_honduras.py -- Honduras Rhetoric & Pressure Tracker v1.0.0
Asifah Analytics -- WHA backend -- built Dec 21 2026 (shared engine: wha_rhetoric_engine.py 1.1.1)

THE SO WHAT (why Honduras matters)
  Local:    President Nasry Asfura (National Party, since Jan 27 2026) leads a
            country where remittances are worth about a quarter or more of the
            economy, gangs and cocaine shape daily life, and the 2023 switch of
            recognition from Taipei to Beijing is under review.
  Regional: Central America's hinge for migration and cocaine routes north;
            home of Soto Cano air base (Joint Task Force-Bravo), the main US
            military presence in Central America.
  Global:   one of the few governments that left Taiwan for Beijing and is now
            weighing the result. A switch back would be the first reversal in
            years and would be read in Taipei, Beijing and every capital that
            still recognises Taiwan.
  Unasked question: if Honduras goes back to Taiwan, does Beijing make it
            pay -- and if Washington keeps deporting Hondurans while
            remittances keep the economy afloat, how long does the alignment
            with Washington hold at home?

LANGUAGES: Spanish and English everywhere; Chinese on Google News for
Beijing's and Taipei's side of the recognition review. Articles stay in
their original language on the page.

Honesty rules
  * A review is not a decision. Only a formal announcement on relations with
    Beijing or Taipei moves the China read to a red line.
  * Gang violence is constant; a prison massacre, a mass killing or a new
    state-of-exception step is the signal, not one more homicide story.
  * Migration numbers come from wha_migration_watch.py (US border data) and
    are read as context; reporting volume never sets the border state.
  * No Chinese or Russian stake in a Honduran mine was found in open sources
    (Dec 21 2026). The mining actor watches for one; it does not assume one.
  * Asifah does not make its own predictions. This tracker reads what open
    sources report, to help inform geopolitical analysts.

Dated facts (re-verify ~Feb 4 2027): Honduras recognised Beijing on Mar 26
2023 and joined the Belt and Road in June 2023; Asfura sworn in Jan 27 2026,
met President Trump Feb 7 2026 and ordered a review of the China agreements;
the free-trade talks with China were shelved (confirmed Jul 2026); the foreign
minister said in Dec 2026 the review was complete and being evaluated, with no
switch announced. Patuca III dam built by Sinohydro on an ICBC loan. Russia
announced a diplomatic office in Tegucigalpa (Apr 2025). Gold exports US$246
million in 2025 (INE), mostly from Aura Minerals' San Andrés mine; Honduras
declared itself free of open-pit mining in Mar 2022 but let existing permits
run (Oct 2024) after the killing of environmental defender Juan López (Sep 14
2024). Remittances US$12.3 billion in 2025 (BCH); 43,519 returnees Jan-Oct
2026 (IOM); US TPS for Honduras ended Sep 8 2025 (appeal pending).

Sources: research notes of Dec 21 2026 (Taipei Times Dec 19 2026; AP Mar 4
2026; Bloomberg May 7 2026; La Prensa Oct 28 2026; AidData Jan 2025; INE Mar
2026; El Heraldo Apr 2025 and Sep 2026; EFE Nov 2026; Fragomen Feb 2026).

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

from wha_rhetoric_engine import CountryRhetoricTracker
from wha_ripples import RIPPLES, UNASKED, RIPPLES_AS_OF
from wha_migration_watch import (migration_actor, migration_read, migration_signal,
                                 MIGRATION_TRIPWIRE_PLAIN)

VERSION = '1.0.2'   # Dec 27 2026: the US and Russia lines count only stories that name Honduras

ACTORS = {
    'asfura_government': {
        'name': 'The Presidency (Asfura)', 'flag': '🇭🇳', 'icon': '🏛️', 'vector': 'governance',
        'role': 'President Nasry Asfura (since Jan 2026), the cabinet, the National Congress, the courts and the street',
        'baseline': 5,
        'keywords': ['asfura', 'nasry asfura', 'tito asfura', 'presidente de honduras', 'honduran president',
                     'congreso nacional', 'national congress', 'gabinete', 'casa presidencial', 'partido nacional',
                     'libre', 'partido liberal', 'nasralla', 'huelga', 'strike', 'protesta', 'protest', 'paro'],
        'tripwires': [
            ('deadly_protest', 3, ['muerto en protesta', 'muertos en protestas', 'killed in protest', 'protester killed',
                                   'muere manifestante']),
            ('general_strike', 2, ['huelga general', 'general strike', 'paro nacional', 'national strike']),
            ('cabinet_crisis', 2, ['renuncia el ministro', 'renuncia la ministra', 'minister resigns', 'crisis de gabinete']),
            # Dec 27 2026, the ripple sets the level (leader_exit.py).
            # A coup is force, not a lawful exit, so it has its own line and stays at L3.
            ('political_crisis', 2, ['juicio politico', 'juicio político', 'impeachment', 'crisis institucional']),
            ('coup_move', 3, ['golpe de estado', 'coup']),
        ],
    },
    'china_honduras': {
        'name': 'China & Taiwan: the Recognition Review', 'flag': '🇨🇳', 'icon': '🐉', 'vector': 'china',
        'role': 'Beijing since Mar 2023, the Asfura review of the China agreements, Taiwan\'s return bid, Patuca III, trade and shrimp',
        'baseline': 5,
        'keywords': ['china', 'chino', 'beijing', 'pekin', 'pekín', 'taiwan', 'taiwán', 'taipei', 'taipéi',
                     'embajada china', 'chinese embassy', 'relaciones diplomaticas', 'diplomatic relations',
                     'reconocimiento', 'recognition', 'tratado de libre comercio con china', 'patuca', 'sinohydro',
                     'camaron', 'camarón', 'shrimp', 'ruta de la seda', 'belt and road', 'franja y la ruta',
                     '洪都拉斯', '宏都拉斯'],
        'requires_any': ['china', 'chino', 'chinese', 'beijing', 'pekin', 'pekín', 'taiwan', 'taiwán', 'taipei',
                         'taipéi', '中国', '中國', '台湾', '台灣', '洪都拉斯', '宏都拉斯'],
        'tripwires': [
            ('taiwan_switch', 3, ['restablece relaciones con taiwan', 'restablece relaciones con taiwán',
                                  'restores ties with taiwan', 'restores relations with taiwan', 'switches recognition to taiwan',
                                  'reanuda relaciones con taiwan', 'rompe relaciones con china', 'breaks ties with china',
                                  'breaks relations with beijing', '与洪都拉斯断交', '宏都拉斯 復交']),
            ('china_retaliation', 3, ['china suspende', 'china retaliates against honduras', 'represalia china',
                                      'china restricts imports from honduras', 'china advierte a honduras']),
            ('review_result', 2, ['resultado de la revision de los acuerdos con china', 'revision de acuerdos con china',
                                  'revisión de acuerdos con china', 'review of china agreements', 'review of ties with china']),
            ('china_deal', 2, ['nuevo acuerdo con china', 'new deal with china', 'firma con china', 'credito chino',
                               'chinese loan', 'inversion china en honduras']),
        ],
    },
    'us_honduras': {
        'name': 'US-Honduras: Soto Cano, Deportations & Trade', 'flag': '🇺🇸', 'icon': '🦅', 'vector': 'us',
        'role': 'Asfura\'s alignment with Washington, Soto Cano / JTF-Bravo, extraditions, deportation and trade deals, US aid',
        'baseline': 5,
        # A Honduran paper's story about snow in the US is not about Honduras. A US act aimed
        # at Honduras can name only the person, the city or the base, so those count too.
        'requires_home': ('hondureñas', 'juan orlando hernández', 'xiomara castro', 'manuel zelaya', 'mel zelaya',
                          'salvador nasralla', 'jtf-bravo', 'joint task force bravo', 'fuerza de tarea conjunta bravo',
                          'puerto cortés', 'islas del cisne', 'swan islands'),
        'keywords': ['estados unidos', 'eeuu', 'ee.uu.', 'united states', 'washington', 'trump', 'rubio', 'embajada de estados unidos',
                     'us embassy', 'soto cano', 'palmerola', 'jtf-bravo', 'fuerza de tarea conjunta bravo', 'joint task force bravo',
                     'southcom', 'comando sur', 'extradicion', 'extradición', 'extradition', 'aranceles', 'tariffs',
                     'tratado de extradicion'],
        'requires_any': ['estados unidos', 'eeuu', 'ee.uu.', 'united states', 'u.s.', 'washington', 'trump', 'rubio',
                         'soto cano', 'palmerola', 'jtf-bravo', 'southcom', 'comando sur', 'extradi'],
        'tripwires': [
            ('us_security_step', 2, ['acuerdo de seguridad con estados unidos', 'security agreement with the united states',
                                     'tropas estadounidenses', 'us troops honduras', 'despliegue en soto cano']),
            ('soto_cano_change', 3, ['cierre de soto cano', 'soto cano closure', 'expulsion de tropas estadounidenses',
                                     'retiro de tropas de soto cano', 'nueva base militar estadounidense']),
            ('extradition_step', 2, ['extraditado a estados unidos', 'extradited to the united states', 'tratado de extradicion',
                                     'extradition treaty']),
            ('us_aid_or_sanction', 2, ['sanciones de estados unidos', 'us sanctions honduras', 'ofac honduras',
                                       'recorte de ayuda', 'aid cut', 'visa restrictions honduras', 'restricciones de visa']),
        ],
    },
    'migration': migration_actor('honduras', 'Honduras', flag='🧳',
                                 demonyms=['hondureños', 'hondurenos', 'hondurans', 'catrachos'],
                                 extra_keywords=['conmigho', 'centro de atencion al migrante retornado', 'camr',
                                                 'inm honduras', 'oim honduras'],
                                 baseline=6),
    'gangs_security': {
        'name': 'Gangs, Prisons & the State of Exception', 'flag': '💀', 'icon': '🔫', 'vector': 'security',
        'role': 'MS-13 and Barrio 18, extortion, the state of exception (first declared Dec 2022), prisons, the military police',
        'baseline': 6,
        'keywords': ['mara salvatrucha', 'ms-13', 'ms13', 'barrio 18', 'pandilla', 'pandillas', 'maras', 'gang', 'gangs',
                     'extorsion', 'extorsión', 'extortion', 'estado de excepcion', 'estado de excepción', 'state of exception',
                     'carcel', 'cárcel', 'prison', 'centro penal', 'policia militar', 'pmop', 'homicidios', 'homicides',
                     'masacre', 'massacre'],
        'tripwires': [
            ('prison_massacre', 3, ['masacre en carcel', 'masacre en cárcel', 'prison massacre', 'motin en centro penal',
                                    'motín en centro penal', 'prison riot', 'reos muertos', 'inmates killed']),
            ('mass_killing', 3, ['masacre', 'massacre', 'multiple homicidio', 'múltiple homicidio']),
            ('exception_step', 2, ['amplian estado de excepcion', 'amplían estado de excepción', 'extends state of exception',
                                   'nuevo estado de excepcion', 'suspende garantias', 'suspende garantías']),
        ],
    },
    'narco': {
        'name': 'Cocaine & Narco-Politics', 'flag': '🛩️', 'icon': '❄️', 'vector': 'security',
        'role': 'Cocaine flights and boats through La Mosquitia and the Caribbean coast, coca plots, narco-politics, extraditions',
        'baseline': 5,
        'keywords': ['narcotrafico', 'narcotráfico', 'cocaina', 'cocaína', 'cocaine', 'narcoavioneta', 'narco plane',
                     'mosquitia', 'la mosquitia', 'plantacion de coca', 'coca plants', 'narcolaboratorio', 'cartel',
                     'juan orlando hernandez', 'juan orlando hernández', 'narcopolitica', 'narcopolítica'],
        'tripwires': [
            ('major_seizure', 2, ['toneladas de cocaina', 'tons of cocaine', 'tonnes of cocaine', 'record seizure',
                                  'incautacion record', 'incautación récord']),
            ('narco_politics', 3, ['diputado capturado por narcotrafico', 'politician charged with drug trafficking',
                                   'narcopolitica', 'narcopolítica', 'alcalde extraditado']),
        ],
    },
    'mining': {
        'name': 'Mining & Gold', 'flag': '⛏️', 'icon': '🪙', 'vector': 'mining',
        'role': 'Gold (Aura\'s San Andrés mine, small-scale and illegal gold), zinc and silver (El Mochito), the Tocoa iron mines and the Guapinol conflict, the mining law, any Chinese or Russian bid',
        'baseline': 3,
        'keywords': ['mineria', 'minería', 'mining', 'mina', 'mine', 'oro', 'gold', 'san andres', 'san andrés', 'aura minerals',
                     'el mochito', 'tocoa', 'guapinol', 'los pinares', 'inhgeomin', 'ley de mineria', 'ley de minería',
                     'mining law', 'mineria ilegal', 'minería ilegal', 'illegal mining', 'cielo abierto', 'open-pit',
                     'juan lopez', 'juan lópez'],
        'requires_any': ['miner', 'minería', 'mining', 'mina', 'mine', 'oro', 'gold', 'mochito', 'tocoa', 'guapinol',
                         'inhgeomin'],
        'tripwires': [
            ('defender_killed', 3, ['asesinan a ambientalista', 'asesinan a defensor ambiental', 'environmental defender killed',
                                    'environmentalist killed', 'activista ambiental asesinado']),
            ('mining_law_change', 2, ['reforma a la ley de mineria', 'reforma a la ley de minería', 'nueva ley de mineria',
                                      'mining law reform', 'deroga la declaratoria', 'concesiones mineras canceladas',
                                      'cancels mining concessions']),
            ('foreign_mining_bid', 2, ['empresa china mineria honduras', 'inversion minera china', 'inversión minera china',
                                       'chinese mining company honduras', 'rusia mineria honduras', 'russian mining honduras',
                                       'concesion minera a empresa china', 'concesión minera a empresa china']),
            ('illegal_mining_raid', 2, ['operativo contra mineria ilegal', 'operativo contra minería ilegal',
                                        'illegal gold mining raid', 'desmantelan mina ilegal']),
        ],
    },
    'russia_honduras': {
        'name': 'Russia-Honduras (small spoke)', 'flag': '🇷🇺', 'icon': '🪆', 'vector': 'russia',
        'role': 'A diplomatic office announced in Tegucigalpa (Apr 2025), cooperation agreements, election-observer requests; watching for any economic or security step',
        'baseline': 2,
        # A Honduran paper's story about Russian attacks on Ukraine is not about Honduras.
        'requires_home': True,
        'keywords': ['rusia', 'russia', 'ruso', 'russian', 'moscu', 'moscú', 'moscow', 'embajada rusa', 'russian embassy',
                     'oficina diplomatica rusa', 'lavrov'],
        'requires_any': ['rusia', 'russia', 'ruso', 'russian', 'moscu', 'moscú', 'moscow', 'lavrov'],
        'tripwires': [
            ('russia_step', 2, ['acuerdo con rusia', 'agreement with russia', 'cooperacion militar con rusia',
                                'military cooperation with russia', 'visita del canciller ruso', 'abre oficina diplomatica rusa',
                                'russian embassy opens in tegucigalpa']),
        ],
    },
}

VECTORS = {
    'governance': {'name': 'Governance & the Street', 'plain': 'politics and protest', 'actors': ['asfura_government']},
    'china': {'name': 'China & Taiwan', 'plain': 'the China-Taiwan recognition review', 'actors': ['china_honduras']},
    'us': {'name': 'US Alignment', 'plain': 'US-Honduras relations', 'actors': ['us_honduras']},
    'migration': {'name': 'Migration & Remittances', 'plain': 'migration, deportations and remittances', 'actors': ['migration']},
    'security': {'name': 'Gangs & Cocaine', 'plain': 'gangs, prisons and cocaine', 'actors': ['gangs_security', 'narco']},
    'mining': {'name': 'Mining & Gold', 'plain': 'mining and gold', 'actors': ['mining']},
    'russia': {'name': 'Russia', 'plain': 'Russia in Honduras', 'actors': ['russia_honduras']},
}

RED_LINES = [
    {'id': 'recognition', 'label': 'A switch of recognition back to Taiwan (or a break with Beijing)', 'tripwires': ['taiwan_switch'],
     'why': 'It would be the first government in years to go back to Taipei. Beijing\'s answer would be read by every capital weighing the same choice.'},
    {'id': 'china_price', 'label': 'China retaliates against Honduras', 'tripwires': ['china_retaliation'],
     'why': 'Shows what leaving Beijing costs a small state -- the same test Panama is running over its ports.'},
    {'id': 'soto_cano', 'label': 'A change at Soto Cano (closure, expulsion or a new US base)', 'tripwires': ['soto_cano_change'],
     'why': 'Soto Cano is the main US military presence in Central America. Any change to it is a hemispheric security event.'},
    {'id': 'violence', 'label': 'A prison massacre or mass killing', 'tripwires': ['prison_massacre', 'mass_killing'],
     'why': 'The 2023 Támara women\'s prison massacre (46 dead) led straight to new emergency powers. Mass violence drives policy here.'},
    {'id': 'remittances', 'label': 'A hit to remittances or a jump in deportations', 'tripwires': ['remittance_shock', 'mass_deportation_step'],
     'why': 'Remittances keep a quarter or more of the economy going; returns already rose by a third in 2026.'},
]
GREEN_LINES = [
    {'id': 'review_closed', 'label': 'The China review announced with relations unchanged', 'tripwires': ['review_result'],
     'why': 'A published result, whichever way it goes, ends the uncertainty for investors and for both Beijing and Taipei.'},
]

MEANINGS = {
    'politics': {
        'plain': ('Nasry Asfura of the National Party became president on January 27, 2026, after a close and disputed 2025 '
                  'election, ending Xiomara Castro\'s Libre government. He moved quickly toward Washington and ordered a '
                  'review of the agreements Castro signed with China.'),
        'not_implied': 'Protests and strikes are normal Honduran politics; deaths and institutional crises are not.',
    },
    'china': {
        'plain': ('Honduras dropped Taiwan for Beijing in March 2023 and joined the Belt and Road. The promised trade gains '
                  'did not come: free-trade talks were shelved in 2026, imports from China dwarf exports, and shrimp farmers '
                  'lost the Taiwanese market. Asfura\'s government says its review is complete and being evaluated; no switch '
                  'had been announced as of December 2026.'),
        'global': 'A return to Taiwan would be the first reversal of its kind in years, and a test of what Beijing does about it.',
        'not_implied': 'Talk about the review is not a decision. A formal announcement on relations is.',
    },
    'us': {
        'plain': ('Asfura met President Trump in February 2026 and has aligned closely with Washington. Soto Cano air base, '
                  'home of Joint Task Force-Bravo, hosts the main US military presence in Central America. Deportations and '
                  'extraditions are the daily substance of the relationship.'),
        'not_implied': 'Friendly statements are not a deal. An agreement, an extradition or a change at Soto Cano is.',
    },
    'migration': {
        'plain': ('Remittances were about US$12.3 billion in 2025, more than a quarter of the economy, almost all from the '
                  'United States. Returns of Hondurans rose by about a third in 2026, and US Temporary Protected Status '
                  'ended in September 2025 (appeal pending). US border encounters of Hondurans are a small fraction of their '
                  '2019 and 2021 peaks.'),
        'regional': 'What happens to Honduran migration is a preview for Guatemala and El Salvador, and is read in Washington first.',
        'not_implied': 'Migration stories are constant. A rise in the border data, a remittance shock or a deportation surge is the signal.',
    },
    'security': {
        'plain': ('MS-13 and Barrio 18 run extortion across the cities; a state of exception was first declared in December '
                  '2022. La Mosquitia and the Caribbean coast are landing zones for cocaine flights, and coca is now grown '
                  'inside Honduras.'),
        'not_implied': 'One more homicide story is not a change. A massacre, a prison riot or a new emergency step is.',
    },
    'mining': {
        'plain': ('Gold is a growing export (about US$246 million in 2025, up with the world price), mostly from Aura '
                  'Minerals\' San Andrés open-pit mine. Honduras declared itself free of open-pit mining in 2022 but let '
                  'existing permits run; the 2024 killing of environmental defender Juan López in Tocoa made mining a '
                  'political issue. No Chinese or Russian mining stake in Honduras was found in open sources.'),
        'not_implied': 'A mining story is not a foreign bid. A signed concession or investment with a named company is.',
    },
    'russia': {
        'plain': ('Russia\'s presence is diplomatic: a diplomatic office announced for Tegucigalpa in 2025, cooperation '
                  'agreements on paper, and requests to observe elections. This is a small spoke kept in case it grows.'),
        'not_implied': 'Social-media claims of Russian bases have been false (the Swan Islands claim, 2025). Only official steps count.',
    },
}

TRIPWIRE_PLAIN = {
    'deadly_protest': ('deaths at a protest', 'kinetic'),
    'general_strike': ('a general strike', 'governance'),
    'cabinet_crisis': ('a cabinet crisis', 'governance'),
    'political_crisis': ('an impeachment or a crisis between institutions', 'governance'),
    'coup_move': ('a coup or a coup attempt', 'kinetic'),
    'taiwan_switch': ('a switch of recognition to Taiwan', 'diplomatic'),
    'china_retaliation': ('Chinese retaliation against Honduras', 'diplomatic'),
    'review_result': ('a result of the China review', 'diplomatic'),
    'china_deal': ('a new deal or loan with China', 'economic'),
    'us_security_step': ('a US-Honduras security step', 'diplomatic'),
    'soto_cano_change': ('a change at Soto Cano', 'kinetic'),
    'extradition_step': ('an extradition to the US', 'governance'),
    'us_aid_or_sanction': ('US sanctions, visa limits or aid cuts', 'diplomatic'),
    'prison_massacre': ('a prison massacre or riot', 'kinetic'),
    'mass_killing': ('a mass killing', 'kinetic'),
    'exception_step': ('a new state-of-exception step', 'governance'),
    'major_seizure': ('a major cocaine seizure', 'kinetic'),
    'narco_politics': ('a politician charged in a drug case', 'governance'),
    'defender_killed': ('an environmental defender killed', 'kinetic'),
    'mining_law_change': ('a change to the mining rules', 'economic'),
    'foreign_mining_bid': ('a foreign (Chinese or Russian) mining bid', 'economic'),
    'illegal_mining_raid': ('a raid on illegal mining', 'governance'),
    'russia_step': ('an official Russia-Honduras step', 'diplomatic'),
}
TRIPWIRE_PLAIN.update(MIGRATION_TRIPWIRE_PLAIN)

TRIPWIRE_MEANING = {
    'deadly_protest': 'politics', 'general_strike': 'politics', 'cabinet_crisis': 'politics', 'political_crisis': 'politics', 'coup_move': 'politics',
    'taiwan_switch': 'china', 'china_retaliation': 'china', 'review_result': 'china', 'china_deal': 'china',
    'us_security_step': 'us', 'soto_cano_change': 'us', 'extradition_step': 'us', 'us_aid_or_sanction': 'us',
    'prison_massacre': 'security', 'mass_killing': 'security', 'exception_step': 'security', 'major_seizure': 'security',
    'narco_politics': 'security', 'defender_killed': 'mining', 'mining_law_change': 'mining',
    'foreign_mining_bid': 'mining', 'illegal_mining_raid': 'mining', 'russia_step': 'russia',
    'mass_deportation_step': 'migration', 'tps_decision': 'migration', 'remittance_shock': 'migration',
    'caravan_departs': 'migration', 'third_country_deal': 'migration',
}

SO_WHAT_RULES = [
    {'tripwires': ['taiwan_switch'], 'weight': 7.0,
     'confirmed': ('Honduras changing recognition is confirmed by 2+ outlets. It would be the first government in years to '
                   'go back to Taipei; watch Beijing\'s answer, and which other capitals take note.'),
     'single': 'One outlet reports a recognition switch; not yet corroborated.'},
    {'tripwires': ['soto_cano_change'], 'weight': 6.6,
     'confirmed': 'A change at Soto Cano is confirmed: the main US military presence in Central America is moving.'},
    {'tripwires': ['china_retaliation'], 'weight': 6.2,
     'confirmed': ('Beijing is making Honduras pay, confirmed by 2+ outlets -- the same test Panama faces over its ports.')},
    {'tripwires': ['prison_massacre', 'mass_killing'], 'weight': 5.8,
     'confirmed': 'Mass violence is confirmed. In Honduras that has led straight to new emergency powers before (2023).'},
    {'tripwires': ['remittance_shock', 'mass_deportation_step'], 'weight': 5.6,
     'confirmed': ('Migration pressure is confirmed: a hit to remittances or a jump in deportations. Remittances carry a '
                   'quarter or more of the economy; returnees land in a weak labour market.')},
    {'tripwires': ['foreign_mining_bid', 'defender_killed'], 'weight': 4.6,
     'confirmed': 'Mining moved: a foreign bid or a killing. Either reopens the fight over gold, water and land.'},
    {'tripwires': ['review_result', 'china_deal'], 'weight': 4.4,
     'confirmed': 'The China file moved -- a review result or a new deal.'},
    {'tripwires': ['russia_step'], 'weight': 3.6,
     'confirmed': 'An official Russia-Honduras step is confirmed. Small, but this spoke exists to catch exactly that.'},
]
VECTOR_SO_WHAT = {
    'china': (3.4, 'China-Taiwan reporting is busier than usual. ' + MEANINGS['china']['not_implied']),
    'migration': (3.2, 'Migration reporting is up. ' + MEANINGS['migration']['not_implied']),
    'security': (3.0, 'Gang and cocaine reporting is up. ' + MEANINGS['security']['not_implied']),
    'mining': (2.8, 'Mining reporting is busier than usual. ' + MEANINGS['mining']['not_implied']),
    'russia': (2.6, 'Russia-Honduras reporting is busier than usual. ' + MEANINGS['russia']['not_implied']),
}
STANDING_SO_WHAT = [
    ('The unasked question: if Honduras goes back to Taiwan, does Beijing make it pay -- and if Washington keeps deporting '
     'Hondurans while remittances keep the economy afloat, how long does the alignment with Washington hold at home?'),
    ('Asifah does not make its own predictions. This tracker reads what open sources report about Honduras, to help inform '
     'geopolitical analysts.'),
]
DRIFT_PROFILE = {
    'inroad_actor': 'china_honduras', 'counter_actor': 'us_honduras',
    'inroad_tripwires': ('china_deal', 'china_retaliation'),
    'counter_tripwires': ('taiwan_switch', 'us_security_step', 'extradition_step'),
    'so_what': {
        'US-anchored': ('Honduras reads US-anchored this cycle: Asfura aligned with Washington, the China review pending, '
                        'Soto Cano unchanged.'),
        'Contested': 'China and the US are both active on Honduras this cycle -- watch the recognition review.',
        'Drifting': 'Chinese moves on Honduras are outpacing Washington\'s this cycle.',
        'Realigning': 'Sustained Chinese gains with little US response would test Asfura\'s turn.',
    },
    'leading_indicators': [
        'The published result of the China review -- and any word from Taipei',
        'Beijing\'s answer to a switch, if one comes (trade, shrimp, Patuca)',
        'US border encounters of Hondurans and monthly returnee numbers',
        'Remittance figures and any US tax or rule on remittances',
        'A prison massacre or new emergency powers',
    ],
}


CONFIG = {
    'unasked_question': UNASKED['honduras'], 'ripples': RIPPLES['honduras'], 'ripples_as_of': RIPPLES_AS_OF,
    'slug': 'honduras', 'name': 'Honduras', 'flag': '🇭🇳', 'version': VERSION, 'facts_as_of': '2026-12-21',
    'actors': ACTORS, 'vectors': VECTORS,
    # No direct outlet RSS yet: the Honduran outlets' feeds could not be checked from the build machine (Dec 21
    # 2026). Their stories come in through the site: searches below. Add a feed once it opens in a browser with items.
    'rss_feeds': {},
    'google_queries': [
        ('Honduras Asfura', 'es-419', 'HN'), ('Honduras China Taiwán', 'es-419', 'HN'),
        ('Honduras Estados Unidos Soto Cano', 'es-419', 'HN'), ('hondureños deportados retornados', 'es-419', 'HN'),
        ('remesas Honduras', 'es-419', 'HN'), ('Honduras pandillas estado de excepción', 'es-419', 'HN'),
        ('Honduras narcotráfico', 'es-419', 'HN'), ('Honduras minería oro', 'es-419', 'HN'),
        ('Honduras Rusia', 'es-419', 'HN'),
        ('site:elheraldo.hn', 'es-419', 'HN'), ('site:laprensa.hn', 'es-419', 'HN'),
        ('site:proceso.hn', 'es-419', 'HN'), ('site:criterio.hn', 'es-419', 'HN'), ('site:tunota.com', 'es-419', 'HN'),
        ('Honduras Asfura', 'en-US', 'US'), ('Honduras Taiwan China', 'en-US', 'US'), ('Honduras deportations', 'en-US', 'US'),
        ('Honduras gangs', 'en-US', 'US'),
        # Beijing's and Taipei's side of the recognition review; the 4th item is Google's edition code
        ('洪都拉斯 台湾', 'zh-CN', 'HK', 'HK:zh-Hant'), ('宏都拉斯 復交', 'zh-TW', 'TW', 'TW:zh-Hant'),
    ],
    'gdelt_en': ['Honduras Asfura', 'Honduras Taiwan', 'Honduras deportations', 'Honduras gangs'],
    'gdelt_es': ['Honduras Asfura', 'Honduras China Taiwán'],
    'newsapi_queries': ['Honduras Asfura', 'Honduras Taiwan China', 'Honduras migrants'],
    'brave_queries': ['Honduras news', 'Honduras China Taiwan review', 'Honduras deportations remittances'],
    # Look-alikes that are not Honduras: British Honduras (Belize, historical), places named La Paz or Tegucigalpa streets.
    'scrub': ['british honduras', 'honduras británica', 'gracias a dios, argentina'],
    'context_terms': ('honduras', 'hondureño', 'hondureña', 'hondureños', 'hondurenos', 'honduran', 'hondurans', 'catracho',
                      'catrachos', 'tegucigalpa', 'san pedro sula', 'la ceiba', 'choloteca', 'choluteca', 'comayagua',
                      'olancho', 'mosquitia', 'soto cano', 'palmerola', 'asfura', 'roatan', 'roatán', '洪都拉斯', '宏都拉斯'),
    'own_outlets': ('el heraldo', 'elheraldo.hn', 'la prensa (honduras)', 'laprensa.hn', 'proceso digital', 'proceso.hn',
                    'criterio.hn', 'tunota', 'tunota.com', 'la tribuna', 'latribuna.hn', 'hondudiario', 'contracorriente',
                    'expediente publico', 'hch', 'hch.tv'),
    'own_tld': '.hn/',
    'foreign_markers': ('mexico elecciones', 'venezuela', 'argentina', 'milei', 'chile elecciones', 'peru elecciones',
                        'guatemala elecciones', 'el salvador bukele', 'nicaragua ortega'),
    'exclusions': {
        'taiwan_switch': ('paraguay', 'guatemala', 'belice', 'belize', 'haiti', 'haití', 'nicaragua', 'panama', 'panamá',
                          'el salvador', 'costa rica', 'republica dominicana', 'dominican republic'),
        'mass_killing': ('mexico', 'méxico', 'guatemala', 'el salvador', 'aniversario', 'anniversary'),
        'prison_massacre': ('aniversario', 'anniversary', 'ecuador', 'el salvador'),
        'china_retaliation': ('panama', 'panamá', 'philippines', 'filipinas', 'lituania', 'lithuania', 'japon', 'japan'),
        'defender_killed': ('aniversario', 'anniversary', 'juicio', 'trial', 'audiencia', 'hearing'),
    },
    'red_lines': RED_LINES, 'green_lines': GREEN_LINES,
    'meanings': MEANINGS, 'tripwire_plain': TRIPWIRE_PLAIN, 'tripwire_meaning': TRIPWIRE_MEANING,
    'actor_meaning': {'asfura_government': 'politics', 'china_honduras': 'china', 'us_honduras': 'us',
                      'migration': 'migration', 'gangs_security': 'security', 'narco': 'security', 'mining': 'mining',
                      'russia_honduras': 'russia'},
    'vector_pressure': {'governance': 'governance', 'china': 'diplomatic', 'us': 'diplomatic', 'migration': 'humanitarian',
                        'security': 'kinetic', 'mining': 'economic', 'russia': 'diplomatic'},
    'so_what_rules': SO_WHAT_RULES, 'vector_so_what': VECTOR_SO_WHAT, 'standing_so_what': STANDING_SO_WHAT,
    'quiet_so_what': ('Honduras reads quiet this cycle. What would change that: a decision on Taiwan, Chinese retaliation, '
                      'a change at Soto Cano, a prison massacre, a remittance shock, or a rise at the US border.'),
    'background': MEANINGS['politics']['plain'],
    'drift_profile': DRIFT_PROFILE, 'drift_meaning': 'china',
    'spokes': [
        ('china', 'china_honduras', 'recognition_watch',
         'Recognised Beijing in Mar 2023 and joined the Belt and Road; the Asfura government has reviewed the China agreements '
         '(complete, being evaluated, Dec 2026). A switch back to Taiwan would flip this spoke to ruptured, like Panama.'),
        ('us', 'us_honduras', 'hemispheric_partner',
         'Asfura aligned with Washington (Mar-a-Lago meeting, Feb 2026). Soto Cano hosts Joint Task Force-Bravo. Deportations, '
         'extraditions and remittances are the substance.'),
        ('russia', 'russia_honduras', 'reported_interest',
         'Small and diplomatic: a diplomatic office announced for Tegucigalpa (Apr 2025), agreements on paper, election-observer '
         'requests. No Russian mining or security stake found. Kept in case it grows.'),
    ],
    'hub_names': {'us': 'US', 'china': 'China', 'russia': 'Russia'},
    'fingerprints': {'honduras_recognition_switch': ['taiwan_switch'],
                     'honduras_mass_violence': ['prison_massacre', 'mass_killing'],
                     'honduras_migration_shock': ['remittance_shock', 'mass_deportation_step']},
    'extra_reads': {'migration': migration_read('honduras')},
    'extra_signals': [migration_signal('honduras', 'migration', actor='migration')],
}

tracker = CountryRhetoricTracker(CONFIG)


def scan_honduras_rhetoric(force=False):
    return tracker.scan(force=force)


def register_honduras_rhetoric_endpoints(app, force_gate=None, start_background=True):
    tracker.register(app, force_gate=force_gate, start_background=start_background, warmup_seconds=540)
