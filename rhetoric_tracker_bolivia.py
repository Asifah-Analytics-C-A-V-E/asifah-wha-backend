"""
rhetoric_tracker_bolivia.py -- Bolivia Rhetoric & Pressure Tracker v1.0.0
Asifah Analytics -- WHA backend -- built Dec 21 2026 (shared engine: wha_rhetoric_engine.py 1.1.1)

THE SO WHAT (why Bolivia matters)
  Local:    President Rodrigo Paz (since Nov 8 2025) inherited a fuel and
            dollar crisis, cut fuel subsidies (Dec 2025), floated the
            boliviano (Jun 2026) and took an IMF programme (Oct 2026). The
            street answered: 53 days of blockades in May-June 2026, at least
            24 dead, a 90-day state of emergency. Evo Morales, under an
            arrest warrant since Jul 2026, still commands the Chapare.
  Regional: the Lithium Triangle's third corner (with Chile and Argentina),
            gas to Brazil and Argentina, cocaine routes south and east, and
            the hemisphere's sharpest turn away from the old left bloc.
  Global:   the largest identified lithium resource on Earth, contracted in
            2024 to a CATL-linked Chinese consortium (CBC) and to Russia's
            Uranium One (Rosatom) -- contracts that only take effect if the
            legislature approves them, and that Paz is reviewing while he
            restores ties with Washington (ambassadors back, the DEA back,
            a critical-minerals MOU in Apr 2026).
  Unasked question: does Bolivia's lithium end up feeding Chinese batteries,
            Russian state industry or a US-aligned supply chain -- and can a
            government at 21% approval decide that without the street
            deciding for it?

LANGUAGES (Rachel, Dec 6 2026 rule, applied here): scan in every language of
those who engage in Bolivia. English and Spanish everywhere; Chinese on Google
News for the CBC / CATL side of the lithium contracts; Russian on Google News
for Uranium One, Rosatom and the El Alto nuclear centre. Articles stay in
their original language on the page. Aymara and Quechua outlets publish
mostly on radio and social media, not RSS; none are read yet.

Honesty rules
  * A blockade is normal Bolivian politics. Deaths, a state of emergency, an
    army deployment or a coup move are not.
  * The lithium contracts are signed but NOT in force: they need legislative
    approval. A cancellation, an approval or a new lithium law moves the
    read; a minister's comment does not.
  * Russian and Chinese state media are listed in the voice-of lane (never
    scored, never an outlet) by wha_discipline.
  * Asifah does not make its own predictions. This tracker reads what open
    sources report, to help inform geopolitical analysts.

Dated facts (re-verify ~Feb 4 2027): Paz inaugurated Nov 8 2025; US and
Bolivia announced the return of ambassadors Nov 2025; fuel subsidies cut by
decree Dec 2025 (gasoline +86%, diesel +160%+); DEA coordination resumed Feb
2026; critical-minerals MOU with the US Apr 2026; blockades May 1-Jun 23 2026,
at least 24 dead; 90-day state of emergency from Jun 20 2026; boliviano peg
ended Jun 29 2026 (about Bs 12 per dollar by Nov 2026); arrest warrant for
Morales Jul 29 2026 (Santa Cruz prosecutor); IMF Extended Fund Facility about
US$1.9bn approved Oct 2 2026; Paz approval 21% (Ipsos, Sep 2026); El Niño
national emergency Oct 2026; gasoline price controls due to change Jan 2027.
Lithium: Uranium One association contract Sep 11 2024 (YLB 51% / U1 49%);
CBC service contract Nov 26 2024; neither approved by the legislature as of
the latest reporting found; Paz said a lithium law was being drafted (Jan 26
2026). China holds about US$1.0bn of Bolivia's external debt (Sep 2026) and
took about 19% of its exports in 2025. Rosatom built a nuclear research
centre in El Alto (construction from 2021; reactor start-up status to
re-verify).

Sources for the dated facts: AS/COA (Nov 13 2026), The Rio Times (Oct 26
2026), Al Jazeera (Feb 25 2026), Reporte Minero / Rumbo Minero (Nov 2025),
Wikipedia "2026 Bolivian protests" (read Dec 21 2026).

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

from wha_rhetoric_engine import CountryRhetoricTracker
from wha_ripples import RIPPLES, UNASKED, RIPPLES_AS_OF

VERSION = '1.0.0'

ACTORS = {
    'paz_government': {
        'name': 'The Presidency (Paz)', 'flag': '🇧🇴', 'icon': '🏛️', 'vector': 'governance',
        'role': 'President Rodrigo Paz (since Nov 2025), the cabinet, the Legislative Assembly, the vice-president, the state of emergency',
        'baseline': 6,
        'keywords': ['rodrigo paz', 'presidente paz', 'gobierno de paz', 'presidente de bolivia', 'bolivian president',
                     'asamblea legislativa', 'legislative assembly', 'vicepresidente lara', 'edmand lara', 'gabinete',
                     'estado de excepcion', 'estado de excepción', 'state of emergency', 'decreto supremo',
                     'casa grande del pueblo', 'palacio quemado'],
        'tripwires': [
            ('state_of_emergency', 3, ['declara estado de excepcion', 'declara estado de excepción', 'declares state of emergency',
                                       'decreta estado de excepcion', 'amplia el estado de excepcion', 'extends state of emergency']),
            ('deadly_protest', 3, ['muerto en bloqueo', 'muertos en bloqueos', 'muertos en protestas', 'killed in protest',
                                   'protester killed', 'muere manifestante', 'killed at a blockade', 'deaths during protests']),
            ('general_strike', 2, ['huelga general', 'general strike', 'paro nacional', 'paro indefinido', 'huelga indefinida',
                                   'cob convoca', 'national strike']),
            ('cabinet_crisis', 2, ['renuncia el ministro', 'renuncia la ministra', 'minister resigns', 'crisis de gabinete',
                                   'cambio de gabinete', 'cabinet reshuffle']),
            # Dec 27 2026, the ripple sets the level (leader_exit.py):
            # a call to resign is a demand and not a fall. The resignation itself is L2.
            ('resignation_demand', 1, ['renuncia de paz', 'que renuncie paz', 'demand paz resign', 'calls for paz to resign',
                                       'adelanto de elecciones', 'early elections bolivia', 'revocatorio']),
        ],
    },
    'fuel_dollars': {
        'name': 'Fuel, Dollars & the IMF', 'flag': '⛽', 'icon': '💵', 'vector': 'economy',
        'role': 'Fuel queues and subsidy cuts, YPFB imports, the floating boliviano, the IMF programme, debt payments',
        'baseline': 6,
        'keywords': ['combustible', 'gasolina', 'diesel', 'diésel', 'filas de combustible', 'fuel shortage', 'fuel queues',
                     'subsidio', 'subsidy', 'ypfb', 'tipo de cambio', 'exchange rate', 'boliviano', 'dolares', 'dólares',
                     'dollar shortage', 'escasez de dolares', 'fmi', 'imf', 'inflacion', 'inflación', 'inflation',
                     'bonos soberanos', 'sovereign bond', 'reservas internacionales', 'banco central de bolivia', 'bcb'],
        'requires_any': ['combustible', 'gasolina', 'diesel', 'diésel', 'fuel', 'ypfb', 'cambio', 'boliviano', 'dolar',
                         'dólar', 'dollar', 'fmi', 'imf', 'inflaci', 'bono', 'bond', 'reservas', 'bcb', 'subsidi'],
        'tripwires': [
            ('fuel_shortage', 2, ['escasez de combustible', 'escasez de diesel', 'escasez de diésel', 'fuel shortage',
                                  'filas por combustible', 'largas filas', 'desabastecimiento de combustible']),
            ('fuel_price_hike', 2, ['sube el precio de la gasolina', 'nuevo precio de la gasolina', 'aumento del precio del diesel',
                                    'gasoline price rise', 'fuel price hike', 'nivelacion de precios']),
            ('currency_slide', 3, ['el boliviano se desploma', 'record del dolar', 'récord del dólar', 'boliviano plunges',
                                   'boliviano hits record low', 'dolar supera los']),
            ('debt_stress', 3, ['impago', 'default', 'reestructuracion de deuda', 'debt restructuring', 'missed payment',
                                'no pago de bonos']),
            ('imf_step', 2, ['desembolso del fmi', 'imf disbursement', 'revision del fmi', 'imf review', 'imf approves']),
        ],
    },
    'lithium': {
        'name': 'Lithium: the Contracts & the Law', 'flag': '🔋', 'icon': '⚪', 'vector': 'lithium',
        'role': 'YLB, the Uyuni / Coipasa / Pastos Grandes salt flats, the unapproved CBC (CATL-linked) and Uranium One contracts, the lithium law',
        'baseline': 5,
        'keywords': ['litio', 'lithium', 'ylb', 'yacimientos de litio bolivianos', 'salar de uyuni', 'uyuni', 'coipasa',
                     'pastos grandes', 'cbc', 'catl', 'uranium one', 'ley del litio', 'lithium law', 'extraccion directa',
                     'direct lithium extraction', 'dle', 'carbonato de litio', 'lithium carbonate', '锂', '玻利维亚锂',
                     'литий', 'боливия литий'],
        'requires_any': ['litio', 'lithium', 'ylb', 'uyuni', 'coipasa', 'pastos grandes', 'catl', 'uranium one', '锂', 'литий'],
        'tripwires': [
            ('lithium_contract_cancelled', 3, ['anula el contrato de litio', 'rescinde el contrato', 'cancels lithium contract',
                                               'cancela el contrato con cbc', 'cancela el contrato con uranium one',
                                               'scraps lithium deal', 'lithium contract annulled', 'anula contrato de litio',
                                               'anula los contratos de litio', 'rescinde contrato de litio']),
            ('lithium_contract_approved', 3, ['aprueba el contrato de litio', 'aprueba los contratos de litio',
                                              'approves lithium contract', 'legislature approves lithium',
                                              'asamblea aprueba contrato', 'aprueba contrato de litio',
                                              'aprueba contratos de litio']),
            ('lithium_law_step', 2, ['proyecto de ley del litio', 'ley de litio', 'lithium law', 'nueva ley minera',
                                     'mining bill', 'certificacion de reservas de litio', 'lithium reserves certified']),
            ('new_lithium_partner', 2, ['nuevo socio para el litio', 'new lithium partner', 'licitacion de litio',
                                        'lithium tender', 'memorando de litio', 'lithium mou', 'minerales criticos']),
        ],
    },
    'morales_chapare': {
        'name': 'Morales & the Chapare', 'flag': '🌿', 'icon': '✊', 'vector': 'governance',
        'role': 'Evo Morales (arrest warrant since Jul 2026), his base in the Chapare (Lauca Ñ), coca growers, MAS factions, the COB and the peasant unions',
        'baseline': 5,
        'keywords': ['evo morales', 'morales', 'chapare', 'lauca ñ', 'lauca n', 'cocaleros', 'coca growers', 'evista', 'evistas',
                     'mas-ipsp', 'movimiento al socialismo', 'cob', 'central obrera boliviana', 'csutcb', 'tupac katari',
                     'túpac katari', 'fejuve', 'el alto'],
        'requires_any': ['morales', 'chapare', 'cocalero', 'evista', 'mas', 'cob', 'csutcb', 'katari', 'fejuve', 'el alto'],
        'tripwires': [
            ('morales_arrest', 3, ['captura de evo morales', 'aprehension de evo morales', 'aprehensión de evo morales',
                                   'morales arrested', 'arrest of evo morales', 'detienen a evo morales']),
            ('chapare_clashes', 3, ['enfrentamientos en el chapare', 'clashes in chapare', 'operativo en el chapare',
                                    'police enter chapare', 'policia ingresa al chapare', 'lauca ñ operativo']),
            ('morales_mobilization', 2, ['marcha de evo', 'morales marcha', 'evistas bloquean', 'morales calls blockades',
                                         'convoca a bloqueos', 'cerco a la paz']),
        ],
    },
    'armed_forces': {
        'name': 'The Armed Forces', 'flag': '🎖️', 'icon': '🪖', 'vector': 'security',
        'role': 'The army after the June 2024 failed coup (Gen. Zúñiga), deployments under the 2026 emergency law, defence ties with Iran and Russia',
        'baseline': 4,
        'keywords': ['fuerzas armadas', 'armed forces', 'ejercito', 'ejército', 'army', 'militares', 'military', 'zuniga',
                     'zúñiga', 'golpe de estado', 'coup', 'despliegue militar', 'military deployment', 'drones iranies',
                     'iranian drones', 'ministro de defensa', 'defence minister', 'defense minister'],
        'requires_any': ['fuerzas armadas', 'ejercito', 'ejército', 'army', 'militar', 'military', 'golpe', 'coup', 'drone',
                         'defensa', 'defense', 'defence'],
        'tripwires': [
            ('coup_move', 3, ['intento de golpe', 'coup attempt', 'tanques en plaza murillo', 'tanks in plaza murillo',
                              'military uprising', 'levantamiento militar', 'insubordinacion militar']),
            ('military_deployment', 2, ['despliegue de las fuerzas armadas', 'militares a las carreteras', 'army deployed',
                                        'troops deployed to clear blockades', 'militares desbloquean']),
            ('iran_defence', 2, ['bolivia iran drones', 'drones de iran', 'acuerdo de defensa con iran', 'iran defence deal bolivia']),
        ],
    },
    'us_bolivia': {
        'name': 'US-Bolivia: the Reset', 'flag': '🇺🇸', 'icon': '🦅', 'vector': 'us',
        'role': 'Ambassadors restored (Nov 2025), the DEA back (Feb 2026), the critical-minerals MOU (Apr 2026), counter-narcotics units, US visa restrictions',
        'baseline': 4,
        'keywords': ['estados unidos', 'eeuu', 'ee.uu.', 'united states', 'washington', 'embajador', 'ambassador', 'dea',
                     'rubio', 'departamento de estado', 'state department', 'minerales criticos', 'critical minerals',
                     'restricciones de visa', 'visa restrictions', 'southcom', 'comando sur', 'escudo de las americas',
                     'shield of the americas'],
        'requires_any': ['estados unidos', 'eeuu', 'ee.uu.', 'united states', 'u.s.', 'washington', 'dea', 'rubio',
                         'state department', 'departamento de estado', 'southcom', 'comando sur', 'trump'],
        'tripwires': [
            ('us_security_step', 2, ['unidades antinarcoterroristas', 'anti-narco units', 'cooperacion antidroga',
                                     'anti-drug cooperation', 'dea returns', 'retorno de la dea', 'acuerdo de seguridad']),
            ('us_minerals_deal', 2, ['acuerdo de minerales criticos', 'critical minerals agreement', 'critical minerals mou',
                                     'memorando de minerales']),
            ('us_visa_sanctions', 2, ['restricciones de visa', 'visa restrictions', 'sanciones de estados unidos',
                                      'us sanctions bolivia', 'ofac bolivia']),
        ],
    },
    'china_bolivia': {
        'name': 'China-Bolivia: Loans, Trade & Lithium', 'flag': '🇨🇳', 'icon': '🐉', 'vector': 'china',
        'role': 'The CBC (CATL-linked) lithium contract, Chinese loans and projects (Mutún steel, roads), trade (about 19% of exports), the embassy',
        'baseline': 4,
        'keywords': ['china', 'chino', 'china bolivia', 'beijing', 'pekin', 'pekín', 'embajada china', 'chinese embassy',
                     'catl', 'cbc', 'mutun', 'mutún', 'credito chino', 'chinese loan', 'ruta de la seda', 'belt and road',
                     'franja y la ruta', '玻利维亚', '中玻'],
        'requires_any': ['china', 'chino', 'chinese', 'beijing', 'pekin', 'pekín', 'catl', 'cbc', '中国', '玻利维亚'],
        'tripwires': [
            ('china_retaliation', 3, ['china suspende', 'china retaliates against bolivia', 'represalia china',
                                      'china restricts imports from bolivia']),
            ('china_new_deal', 2, ['nuevo credito chino', 'new chinese loan', 'acuerdo con china', 'deal with china',
                                   'firma con china', 'inversion china']),
            ('china_project_halt', 2, ['paraliza proyecto chino', 'chinese project halted', 'rescinde contrato con empresa china']),
        ],
    },
    'russia_bolivia': {
        'name': 'Russia-Bolivia: Uranium One & Rosatom', 'flag': '🇷🇺', 'icon': '⚛️', 'vector': 'russia',
        'role': 'Uranium One\'s unapproved lithium association contract (49%), Rosatom\'s nuclear research centre in El Alto, the Russian embassy',
        'baseline': 3,
        'keywords': ['rusia', 'russia', 'ruso', 'russian', 'rosatom', 'uranium one', 'centro nuclear', 'nuclear research centre',
                     'nuclear research center', 'reactor nuclear', 'el alto nuclear', 'embajada rusa', 'russian embassy',
                     'росатом', 'боливия'],
        'requires_any': ['rusia', 'russia', 'ruso', 'russian', 'rosatom', 'uranium one', 'росатом', 'боливи'],
        'tripwires': [
            ('russia_contract_cancelled', 2, ['cancela el contrato con uranium one', 'uranium one contract cancelled',
                                              'rescinde contrato con rosatom', 'rosatom contract cancelled']),
            ('nuclear_centre_step', 2, ['inaugura el centro nuclear', 'reactor de investigacion arranca', 'reactor starts',
                                        'reactor de investigación', 'combustible nuclear llega', 'nuclear fuel delivered']),
            ('russia_high_visit', 2, ['visita de lavrov', 'lavrov visits', 'ministro ruso visita bolivia', 'russian minister visits']),
        ],
    },
    'crime_coca': {
        'name': 'Coca, Cocaine & Crime', 'flag': '💀', 'icon': '🔫', 'vector': 'security',
        'role': 'Cocaine production and transit, narco planes, Brazilian gangs (PCC), the FELCN, money laundering, illegal gold',
        'baseline': 4,
        'keywords': ['narcotrafico', 'narcotráfico', 'cocaina', 'cocaína', 'cocaine', 'felcn', 'narcoavioneta', 'narco plane',
                     'pcc', 'primeiro comando', 'marset', 'incautacion', 'incautación', 'seizure', 'laboratorio de cocaina',
                     'lavado de dinero', 'money laundering', 'oro ilegal', 'illegal gold', 'mineria ilegal'],
        'tripwires': [
            ('major_seizure', 2, ['toneladas de cocaina', 'tons of cocaine', 'tonnes of cocaine', 'record seizure',
                                  'incautacion record', 'incautación récord']),
            ('narco_violence', 3, ['ajuste de cuentas', 'masacre', 'massacre', 'narco ataque', 'policias asesinados',
                                   'police officers killed']),
        ],
    },
}

VECTORS = {
    'governance': {'name': 'Governance & the Street', 'plain': 'politics, protest and Morales',
                   'actors': ['paz_government', 'morales_chapare']},
    'economy': {'name': 'Fuel, Dollars & Debt', 'plain': 'fuel, the boliviano and the IMF', 'actors': ['fuel_dollars']},
    'lithium': {'name': 'Lithium', 'plain': 'the lithium contracts and law', 'actors': ['lithium']},
    'us': {'name': 'US Alignment', 'plain': 'US-Bolivia relations', 'actors': ['us_bolivia']},
    'china': {'name': 'China', 'plain': 'China in Bolivia', 'actors': ['china_bolivia']},
    'russia': {'name': 'Russia', 'plain': 'Russia in Bolivia', 'actors': ['russia_bolivia']},
    'security': {'name': 'Army, Coca & Crime', 'plain': 'the army, coca and crime', 'actors': ['armed_forces', 'crime_coca']},
}

RED_LINES = [
    {'id': 'street', 'label': 'A state of emergency or deaths at blockades', 'tripwires': ['state_of_emergency', 'deadly_protest'],
     'why': 'In May-June 2026 blockades shut the country for 53 days and at least 24 people died. The street has removed Bolivian presidents before.'},
    {'id': 'coup', 'label': 'A coup move or the army in the streets', 'tripwires': ['coup_move'],
     'why': 'The June 2024 coup attempt (Gen. Zúñiga) failed within hours. A second one, or soldiers turning on the government, ends the read of a stable transition.'},
    {'id': 'morales', 'label': 'Morales arrested or the Chapare raided', 'tripwires': ['morales_arrest', 'chapare_clashes'],
     'why': 'Morales has lived under guard in the Chapare since 2024. Arresting him is the step most likely to bring his base onto the roads.'},
    {'id': 'debt', 'label': 'A missed debt payment or a currency collapse', 'tripwires': ['debt_stress', 'currency_slide'],
     'why': 'The IMF programme is the bridge. A missed payment or a run on the boliviano would mean the bridge is not holding.'},
    {'id': 'lithium', 'label': 'The Chinese or Russian lithium contracts cancelled or approved',
     'tripwires': ['lithium_contract_cancelled', 'lithium_contract_approved'],
     'why': 'Whichever way it goes, the decision sets who develops the largest lithium resource on Earth.'},
]
GREEN_LINES = [
    {'id': 'imf_on_track', 'label': 'IMF disbursement or review passed', 'tripwires': ['imf_step'],
     'why': 'Money arriving on schedule means the fuel and dollar crisis is being financed, not just endured.'},
]

MEANINGS = {
    'politics': {
        'plain': ('Rodrigo Paz has been president since November 2025, ending almost 20 years of MAS government. He cut fuel '
                  'subsidies, floated the boliviano and took an IMF programme. The cost was 53 days of blockades in May and June '
                  '2026 and approval near 21% (Ipsos, September 2026). Evo Morales, under an arrest warrant since July 2026, '
                  'still leads a mobilised base in the Chapare.'),
        'regional': 'Bolivia is the clearest case of the hemisphere\'s turn from the old left bloc toward Washington.',
        'not_implied': 'Blockades and marches are normal Bolivian politics; deaths, emergency decrees and coup moves are not.',
    },
    'economy': {
        'plain': ('Bolivia ran out of dollars as its gas exports fell. Fuel subsidies cost over 6% of GDP in 2025. Since December '
                  '2025 fuel prices have risen sharply, the boliviano has floated (about 12 per dollar by November 2026, from '
                  '6.96) and the IMF approved about US$1.9 billion in October 2026. Gasoline price controls are due to change in '
                  'January 2027.'),
        'not_implied': 'A long fuel queue is not a crisis by itself. A missed payment, a currency run or deaths at blockades are.',
    },
    'lithium': {
        'plain': ('Bolivia holds the largest identified lithium resource on Earth but produces almost none. In 2024 the state '
                  'company YLB signed direct-extraction contracts with CBC, a consortium linked to China\'s CATL, and with Russia\'s '
                  'Uranium One (part of Rosatom). Neither takes effect until the legislature approves it, and it has not. Paz is '
                  'reviewing both and drafting a lithium law.'),
        'global': ('The decision sets whose battery supply chain the biggest untouched lithium resource joins: China\'s, Russia\'s '
                   'or a US-aligned one.'),
        'not_implied': 'Ministers talking about lithium is not a decision. A cancellation, an approval or a law is.',
    },
    'us': {
        'plain': ('Paz restored full relations with the United States: ambassadors returned after 17 years, the DEA resumed '
                  'coordination in February 2026 and the two signed a critical-minerals MOU in April 2026. In October 2026 '
                  'Washington also put visa restrictions on 40 people in Bolivia.'),
        'regional': 'The DEA was expelled in 2008. Its return is one of the hemisphere\'s biggest security realignments.',
        'not_implied': 'Warm words are not a deal. A signed agreement, a joint operation or sanctions are.',
    },
    'china': {
        'plain': ('China is Bolivia\'s largest import supplier and took about 19% of its exports in 2025. It holds about US$1.0 '
                  'billion of Bolivia\'s external debt (September 2026); no new Chinese loan was disbursed in the first nine '
                  'months of 2026. The CATL-linked lithium contract is the big open file.'),
        'global': 'Whether China keeps a foothold in the Lithium Triangle\'s richest corner.',
        'not_implied': 'Trade numbers move with prices. A cancelled contract, a new loan or a trade measure is the signal.',
    },
    'russia': {
        'plain': ('Russia\'s stakes are Uranium One\'s lithium contract and the nuclear research centre Rosatom built in El Alto. '
                  'Both date from the MAS years. Under Paz the lithium contract is under review.'),
        'global': 'One of Russia\'s few strategic footholds in South America, alongside Venezuela, Cuba and Nicaragua.',
        'not_implied': 'An embassy statement is not a move. A cancelled contract, a reactor start or a high-level visit is.',
    },
    'security': {
        'plain': ('Bolivia is the world\'s third coca and cocaine producer and a transit route for Peruvian cocaine to Brazil, '
                  'Paraguay and Argentina. Brazilian gangs operate in the east. The army tried a coup in June 2024 and was used '
                  'against blockades in 2026 under a new law.'),
        'not_implied': 'Big seizures are partly a sign of enforcement, not of collapse.',
    },
}

TRIPWIRE_PLAIN = {
    'state_of_emergency': ('a state of emergency', 'governance'),
    'deadly_protest': ('deaths at blockades or protests', 'kinetic'),
    'general_strike': ('a general strike', 'governance'),
    'cabinet_crisis': ('a cabinet crisis', 'governance'),
    'resignation_demand': ('calls for Paz to resign or early elections', 'governance'),
    'fuel_shortage': ('fuel shortages', 'economic'),
    'fuel_price_hike': ('a fuel price rise', 'economic'),
    'currency_slide': ('a slide in the boliviano', 'economic'),
    'debt_stress': ('debt stress or a missed payment', 'economic'),
    'imf_step': ('an IMF disbursement or review', 'economic'),
    'lithium_contract_cancelled': ('a lithium contract cancelled', 'economic'),
    'lithium_contract_approved': ('a lithium contract approved', 'economic'),
    'lithium_law_step': ('a step on the lithium or mining law', 'economic'),
    'new_lithium_partner': ('a new lithium partner or tender', 'economic'),
    'morales_arrest': ('the arrest of Evo Morales', 'governance'),
    'chapare_clashes': ('clashes in the Chapare', 'kinetic'),
    'morales_mobilization': ('Morales calling his base onto the roads', 'governance'),
    'coup_move': ('a coup move', 'kinetic'),
    'military_deployment': ('the army deployed at home', 'kinetic'),
    'iran_defence': ('defence ties with Iran', 'diplomatic'),
    'us_security_step': ('a US-Bolivia security step', 'diplomatic'),
    'us_minerals_deal': ('a US-Bolivia minerals deal', 'diplomatic'),
    'us_visa_sanctions': ('US visa restrictions or sanctions', 'diplomatic'),
    'china_retaliation': ('Chinese retaliation against Bolivia', 'diplomatic'),
    'china_new_deal': ('a new deal or loan with China', 'economic'),
    'china_project_halt': ('a Chinese project halted', 'economic'),
    'russia_contract_cancelled': ('a Russian contract cancelled', 'diplomatic'),
    'nuclear_centre_step': ('a step at the Rosatom nuclear centre', 'diplomatic'),
    'russia_high_visit': ('a high-level Russian visit', 'diplomatic'),
    'major_seizure': ('a major cocaine seizure', 'kinetic'),
    'narco_violence': ('narco violence', 'kinetic'),
}
TRIPWIRE_MEANING = {
    'state_of_emergency': 'politics', 'deadly_protest': 'politics', 'general_strike': 'politics',
    'cabinet_crisis': 'politics', 'resignation_demand': 'politics', 'morales_arrest': 'politics',
    'chapare_clashes': 'politics', 'morales_mobilization': 'politics',
    'fuel_shortage': 'economy', 'fuel_price_hike': 'economy', 'currency_slide': 'economy', 'debt_stress': 'economy',
    'imf_step': 'economy',
    'lithium_contract_cancelled': 'lithium', 'lithium_contract_approved': 'lithium', 'lithium_law_step': 'lithium',
    'new_lithium_partner': 'lithium',
    'us_security_step': 'us', 'us_minerals_deal': 'us', 'us_visa_sanctions': 'us',
    'china_retaliation': 'china', 'china_new_deal': 'china', 'china_project_halt': 'china',
    'russia_contract_cancelled': 'russia', 'nuclear_centre_step': 'russia', 'russia_high_visit': 'russia',
    'coup_move': 'security', 'military_deployment': 'security', 'iran_defence': 'security',
    'major_seizure': 'security', 'narco_violence': 'security',
}

SO_WHAT_RULES = [
    {'tripwires': ['coup_move'], 'weight': 7.0,
     'confirmed': ('A coup move is reported by 2+ outlets. Bolivia\'s 2024 attempt failed in hours; a second would end the '
                   'reading of a stable post-MAS transition and test every neighbour and Washington.'),
     'single': 'One outlet reports a coup move; not yet corroborated.'},
    {'tripwires': ['state_of_emergency', 'deadly_protest'], 'weight': 6.4,
     'confirmed': ('Street pressure is confirmed: an emergency decree or deaths. In 2026 the blockades cost 53 days, 24+ lives '
                   'and billions of bolivianos; they also pushed the government to the IMF.'),
     'single': 'One outlet reports emergency measures or deaths; not yet corroborated.'},
    {'tripwires': ['morales_arrest', 'chapare_clashes'], 'weight': 6.2,
     'confirmed': ('The Morales file moved, confirmed by 2+ outlets. His arrest, or police entering the Chapare, is the step '
                   'most likely to bring the roads out again.')},
    {'tripwires': ['lithium_contract_cancelled', 'lithium_contract_approved'], 'weight': 6.0,
     'confirmed': ('A lithium contract decision is confirmed. It sets whether China, Russia or a US-aligned partner develops '
                   'the largest identified lithium resource on Earth.')},
    {'tripwires': ['debt_stress', 'currency_slide'], 'weight': 5.8,
     'confirmed': ('Financial stress is confirmed: a currency slide or a debt problem. The IMF programme is the bridge; this '
                   'says the bridge is under strain.')},
    {'tripwires': ['russia_contract_cancelled', 'nuclear_centre_step'], 'weight': 4.6,
     'confirmed': 'Russia\'s footholds in Bolivia moved: the Uranium One contract or the El Alto nuclear centre.'},
    {'tripwires': ['us_security_step', 'us_minerals_deal'], 'weight': 4.4,
     'confirmed': 'The US-Bolivia reset took another concrete step -- security or minerals, not just words.'},
    {'tripwires': ['china_retaliation', 'china_new_deal', 'china_project_halt'], 'weight': 4.2,
     'confirmed': 'China\'s position in Bolivia moved: a new deal, a halted project or a trade measure.'},
]
VECTOR_SO_WHAT = {
    'lithium': (3.4, 'Lithium reporting is busier than usual. ' + MEANINGS['lithium']['not_implied']),
    'economy': (3.2, 'Fuel and dollar reporting is busier than usual -- watch the queues and the boliviano, not the speeches.'),
    'governance': (3.2, 'Protest and Morales reporting is up. ' + MEANINGS['politics']['not_implied']),
    'china': (2.8, 'China-Bolivia reporting is busier than usual. ' + MEANINGS['china']['not_implied']),
    'russia': (2.8, 'Russia-Bolivia reporting is busier than usual. ' + MEANINGS['russia']['not_implied']),
}
STANDING_SO_WHAT = [
    ('The unasked question: does Bolivia\'s lithium end up feeding Chinese batteries, Russian state industry or a '
     'US-aligned supply chain -- and can a government at 21% approval decide that without the street deciding for it?'),
    ('Asifah does not make its own predictions. This tracker reads what open sources report about Bolivia, to help inform '
     'geopolitical analysts.'),
]
DRIFT_PROFILE = {
    'inroad_actor': 'china_bolivia', 'counter_actor': 'us_bolivia',
    'inroad_tripwires': ('china_new_deal', 'lithium_contract_approved', 'china_retaliation'),
    'counter_tripwires': ('us_security_step', 'us_minerals_deal', 'lithium_contract_cancelled', 'new_lithium_partner'),
    'so_what': {
        'US-anchored': ('Bolivia reads US-anchored this cycle: the DEA back, a minerals MOU, the 2024 contracts under review. '
                        'China is the big trading partner, not the political pull.'),
        'Contested': ('China and the US are both active on Bolivia this cycle -- Beijing through trade and the lithium contract, '
                      'Washington through security and minerals.'),
        'Drifting': ('Chinese moves on Bolivia are outpacing Washington\'s this cycle -- watch the lithium contract.'),
        'Realigning': ('Sustained Chinese gains with little US response would test whether the post-MAS turn holds.'),
    },
    'leading_indicators': [
        'The legislature on the CBC (CATL) and Uranium One contracts',
        'The lithium law -- who gets access, on what terms',
        'IMF reviews and disbursements',
        'The January 2027 gasoline price change -- and the street\'s answer',
        'Morales: arrest, negotiation or mobilisation',
    ],
}


CONFIG = {
    'unasked_question': UNASKED['bolivia'], 'ripples': RIPPLES['bolivia'], 'ripples_as_of': RIPPLES_AS_OF,
    'slug': 'bolivia', 'name': 'Bolivia', 'flag': '🇧🇴', 'version': VERSION, 'facts_as_of': '2026-12-21',
    'actors': ACTORS, 'vectors': VECTORS,
    # No direct outlet RSS yet: the Bolivian outlets' own feeds could not be checked from the build machine
    # (Dec 21 2026). Their stories come in through the site: searches on Google News below. Add a direct feed
    # here once it has been opened in a browser and shows items.
    'rss_feeds': {},
    'google_queries': [
        ('Bolivia Rodrigo Paz', 'es-419', 'BO'), ('Bolivia bloqueos', 'es-419', 'BO'),
        ('Bolivia combustible dólares', 'es-419', 'BO'), ('Bolivia litio contratos', 'es-419', 'BO'),
        ('Evo Morales Chapare', 'es-419', 'BO'), ('Bolivia Estados Unidos', 'es-419', 'BO'),
        ('Bolivia China', 'es-419', 'BO'), ('Bolivia Rusia Rosatom', 'es-419', 'BO'),
        ('Bolivia narcotráfico', 'es-419', 'BO'),
        ('site:eldeber.com.bo', 'es-419', 'BO'), ('site:lostiempos.com', 'es-419', 'BO'),
        ('site:erbol.com.bo', 'es-419', 'BO'), ('site:opinion.com.bo', 'es-419', 'BO'),
        ('site:correodelsur.com', 'es-419', 'BO'), ('site:brujuladigital.net', 'es-419', 'BO'),
        ('Bolivia Paz', 'en-US', 'US'), ('Bolivia lithium', 'en-US', 'US'), ('Bolivia protests', 'en-US', 'US'),
        ('Bolivia IMF', 'en-US', 'US'), ('Evo Morales', 'en-US', 'US'),
        # Chinese and Russian sides of the lithium contracts; the 4th item is Google's edition code
        ('玻利维亚 锂', 'zh-CN', 'HK', 'HK:zh-Hant'), ('玻利维亚 宁德时代', 'zh-CN', 'HK', 'HK:zh-Hant'),
        ('Боливия литий', 'ru', 'RU', 'RU:ru'), ('Боливия Росатом', 'ru', 'RU', 'RU:ru'),
    ],
    'gdelt_en': ['Bolivia Paz', 'Bolivia lithium', 'Evo Morales', 'Bolivia protests'],
    'gdelt_es': ['Bolivia Paz', 'Bolivia litio', 'Evo Morales'],
    'newsapi_queries': ['Bolivia Paz', 'Bolivia lithium', 'Evo Morales'],
    'brave_queries': ['Bolivia news', 'Bolivia lithium contracts', 'Bolivia fuel protests'],
    # Look-alikes that are not Bolivia: places named La Paz elsewhere, people named Paz, a Paraguayan party.
    'scrub': ['la paz, baja california', 'la paz bcs', 'baja california sur', 'la paz, honduras', 'la paz county',
              'la paz, entre rios', 'octavio paz', 'paz vega'],
    'context_terms': ('bolivia', 'boliviano', 'boliviana', 'bolivianos', 'bolivian', 'bolivians', 'rodrigo paz', 'evo morales',
                      'el alto', 'santa cruz de la sierra', 'cochabamba', 'chapare', 'sucre', 'oruro', 'potosi', 'potosí',
                      'uyuni', 'ylb', 'ypfb', 'cob', 'felcn', '玻利维亚', 'боливи'),
    'own_outlets': ('el deber', 'eldeber.com.bo', 'los tiempos', 'lostiempos.com', 'erbol', 'erbol.com.bo', 'opinion.com.bo',
                    'opinión', 'pagina siete', 'página siete', 'correo del sur', 'unitel', 'red uno', 'la razon',
                    'la razón', 'la-razon.com', 'brujula digital', 'brújula digital'),
    'own_tld': '.com.bo/',
    'foreign_markers': ('mexico', 'venezuela', 'argentina elecciones', 'milei', 'chile elecciones', 'peru elecciones',
                        'colombia elecciones', 'honduras', 'paraguay elecciones'),
    'exclusions': {
        'coup_move': ('aniversario', 'anniversary', 'zuniga juicio', 'zúñiga juicio', 'trial'),
        'deadly_protest': ('aniversario', 'anniversary', '2019', 'sacaba', 'senkata', 'kenya', 'nepal'),
        'china_retaliation': ('australia', 'japon', 'japan', 'philippines', 'filipinas', 'lituania', 'lithuania', 'panama'),
        'debt_stress': ('argentina', 'venezuela', 'ecuador'),
        'morales_arrest': ('orden de aprehension vigente', 'warrant remains'),
        'state_of_emergency': ('el niño', 'el nino', 'sequia', 'sequía', 'drought', 'incendios', 'wildfires'),
    },
    'red_lines': RED_LINES, 'green_lines': GREEN_LINES,
    'meanings': MEANINGS, 'tripwire_plain': TRIPWIRE_PLAIN, 'tripwire_meaning': TRIPWIRE_MEANING,
    'actor_meaning': {'paz_government': 'politics', 'morales_chapare': 'politics', 'fuel_dollars': 'economy',
                      'lithium': 'lithium', 'us_bolivia': 'us', 'china_bolivia': 'china', 'russia_bolivia': 'russia',
                      'armed_forces': 'security', 'crime_coca': 'security'},
    'vector_pressure': {'governance': 'governance', 'economy': 'economic', 'lithium': 'economic', 'us': 'diplomatic',
                        'china': 'diplomatic', 'russia': 'diplomatic', 'security': 'kinetic'},
    'so_what_rules': SO_WHAT_RULES, 'vector_so_what': VECTOR_SO_WHAT, 'standing_so_what': STANDING_SO_WHAT,
    'quiet_so_what': ('Bolivia reads quiet this cycle. What would change that: deaths at blockades or an emergency decree, '
                      'Morales arrested, a lithium contract decided, a currency slide, or the January 2027 fuel price change.'),
    'background': MEANINGS['politics']['plain'],
    'drift_profile': DRIFT_PROFILE, 'drift_meaning': 'china',
    'spokes': [
        ('china', 'china_bolivia', 'resource_client',
         'China is Bolivia\'s largest import supplier and holds about US$1bn of its debt. A CATL-linked consortium (CBC) signed '
         'a lithium contract in Nov 2024 that the legislature has not approved; Paz is reviewing it.'),
        ('russia', 'russia_bolivia', 'resource_client',
         'Rosatom\'s Uranium One signed a 49% lithium association contract in Sep 2024 (not approved by the legislature), and '
         'Rosatom built a nuclear research centre in El Alto. Both date from the MAS years.'),
        ('us', 'us_bolivia', 'hemispheric_partner',
         'Full relations restored after 17 years: ambassadors back (announced Nov 2025), the DEA back (Feb 2026), a '
         'critical-minerals MOU (Apr 2026), and US visa restrictions on 40 people in Bolivia (Oct 2026).'),
    ],
    'hub_names': {'us': 'US', 'china': 'China', 'russia': 'Russia'},
    'fingerprints': {'bolivia_street_crisis': ['state_of_emergency', 'deadly_protest'],
                     'bolivia_lithium_decision': ['lithium_contract_cancelled', 'lithium_contract_approved'],
                     'bolivia_coup_move': ['coup_move']},
}

tracker = CountryRhetoricTracker(CONFIG)


def scan_bolivia_rhetoric(force=False):
    return tracker.scan(force=force)


def register_bolivia_rhetoric_endpoints(app, force_gate=None, start_background=True):
    tracker.register(app, force_gate=force_gate, start_background=start_background, warmup_seconds=480)
