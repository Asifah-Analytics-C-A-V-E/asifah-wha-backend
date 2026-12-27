"""
rhetoric_tracker_haiti.py -- Haiti Rhetoric & Pressure Tracker v1.0.0
Asifah Analytics -- WHA backend -- built Dec 26 2026 (shared engine: wha_rhetoric_engine.py 1.3.0)

THE SO WHAT (why Haiti matters)
  Local:    Gangs hold about half of the capital. A prime minister governs with no
            elected parliament and no president. Five separate forces fight the gangs.
  Regional: The Dominican Republic shares the island. Its agency counts about
            380,000 deportations a year, and it keeps soldiers on the border. El Salvador fights here with its
            own army, far from home and outside UN command.
  Global:   Haiti tests whether a small state can break armed gangs abroad with the
            methods it used at home, and whether a UN-backed force can hold what it takes.
  Unasked question: if Bukele pulls his troops out after his February vote, who holds
            the ground before Haiti votes on July 18, 2027?

THE LEVEL
  Haiti rests at L4 (Rachel, Dec 26 2026). haiti_hold.py keeps it there and states
  what moves it to L5 or L3. The rest of this file reads the week's news.

LANGUAGES: French, English and Spanish. Articles stay in their original language.

Honesty rules
  * No report says that El Salvador plans to leave after February. The page asks the
    question; it does not claim a plan.
  * Counts of the dead come from the UN and are dated. The UN says that the true
    number is likely higher.
  * A gang's claim is a claim. It never sets a level by itself.
  * Asifah does not make its own predictions. This tracker reads what open sources
    report, to help inform geopolitical analysts.

Facts as of Dec 26 2026 (re-verify ~Feb 9 2027). Sources: OHCHR / BINUH (4,595 killed
Jan 1 to Oct 31 2026; 297 killed in Carrefour Dec 2 to 10); UN Security Council
Resolution 2829 (force mandate to Mar 31 2027); IOM (1.5 million displaced, Dec 1 2026);
IPC (5.9 million in acute hunger); OCHA (Dec 23 2026); Le Nouvelliste (force strength,
Dec 21 2026); Rio Times and EFE (Salvadoran deployment and rotation, Dec 2026); AP
(Dominican support, Nov 10 2026); Diario Libre (deportations and operations, Dec 2026);
the electoral council's calendar (vote Jul 18 2027, second round Oct 4 2027).

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

import re

import haiti_hold
from wha_rhetoric_engine import CountryRhetoricTracker
from wha_ripples import RIPPLES, UNASKED, RIPPLES_AS_OF

VERSION = '1.1.0'


def _p(*patterns):
    """Patterns for folded text: lower case, no accents."""
    return [re.compile(p) for p in patterns]


_NUM10 = r"(?:[1-9]\d{1,3}|dozens|scores|hundreds|decenas|cientos|des dizaines|des centaines)"
_GANGW = r"(?:gangs?|gang members|viv ansanm|bandits?|groupes armes|bandas|pandill\w+|400 mawozo|5 segond|gran grif)"

ACTORS = {
    'gangs': {
        'name': 'The Gangs (Viv Ansanm)', 'flag': '⚫', 'icon': '🔥', 'vector': 'gangs',
        'role': 'Viv Ansanm, the gang alliance led by Jimmy "Barbecue" Chérizier, with Gran Grif, 400 Mawozo and 5 Segond',
        'baseline': 10,
        'keywords': ['gang', 'gangs', 'viv ansanm', 'gran grif', '400 mawozo', '5 segond', 'cherizier', 'barbecue', 'izo',
                     'bandits', 'groupes armes', 'bandas', 'pandillas', 'kidnapping', 'kidnapped', 'enlevement', 'secuestro',
                     'massacre', 'masacre'],
        'tripwires': [
            ('mass_killing', 4, ['massacre in haiti', 'massacre en haiti', 'masacre en haiti'] + _p(
                _GANGW + r"[^.]{0,80}\b(?:kill\w*|tue\w*|mata\w*|massacr\w*)\b[^.]{0,30}\b" + _NUM10 + r"\b(?! years)",
                r"\b" + _NUM10 + r"\b[^.]{0,25}\b(?:killed|dead|morts|tues|muertos)\b[^.]{0,60}" + _GANGW)),
            ('infrastructure_seized', 4, _p(
                _GANGW + r"[^.]{0,30}\b(?:seiz\w+|took|take|capture\w*|overr\w+|s'empar\w+|toman|tomaron|occup\w+)\b[^.]{0,30}\b(?:airport|varreux|fuel terminal|power plant|aeroport|aeropuerto|terminal|port of port-au-prince)")),
            ('gang_infra_threat', 2, _p(
                _GANGW + r"[^.]{0,60}\b(?:threat\w*|menac\w*|amenaz\w*)\b[^.]{0,60}\b(?:airport|varreux|fuel|depots?|terminal|aeroport|carburant|combustible|port)\b",
                r"\b(?:threat\w*|menac\w*|amenaz\w*)\b[^.]{0,40}\bvarreux\b")),
            ('gang_threat', 2, _p(
                r"\b(?:barbecue|cherizier|izo|lanmo ?san ?jou|viv ansanm|gang leaders?|chef de gang)\b[^.]{0,50}\b(?:threat\w*|warns?|vows?|menac\w*|amenaz\w*|promet|declares? war)\b")),
            ('hostages', 3, _p(
                r"\b(?:kidnap\w*|abduct\w*|enlev\w+|secuestr\w+)\b[^.]{0,60}\b(?:foreign\w*|american|missionar\w*|salvadoran\w*|salvadoren\w*|priests?|nuns?|technicians|aid workers?|etrangers?|extranjer\w*)\b")),
        ],
    },
    'el_salvador_force': {
        'name': "El Salvador's Troops (Bukele)", 'flag': '🇸🇻', 'icon': '🪖', 'vector': 'foreign_forces',
        'role': 'About 2,000 to 2,500 Salvadoran soldiers, sent by President Nayib Bukele after gangs ambushed Salvadoran technicians on Oct 18, 2026',
        'baseline': 8,
        'keywords': ['el salvador', 'salvadoran', 'salvadorans', 'salvadoreno', 'salvadorenos', 'salvadorena', 'salvadorenas',
                     'salvadorien', 'salvadoriens', 'bukele', 'merino monroy'],
        'requires_any': ['el salvador', 'salvadoran', 'salvadorans', 'salvadoreno', 'salvadorenos', 'salvadorena', 'salvadorenas',
                         'salvadorien', 'salvadoriens', 'bukele', 'merino monroy'],
        'tripwires': [
            ('salvadoran_pullout', 4, _p(
                r"\b(?:el salvador|bukele)\b[^.]{0,40}\b(?:withdraws|withdrew|pulls out|pulled out|retira|retiro)\b[^.]{0,40}\bhaiti\b",
                r"\b(?:last|all) (?:of the )?salvadoran (?:troops|soldiers|forces)\b[^.]{0,30}\b(?:leave|left|gone|withdraw\w*)\b") + haiti_hold.SV_EXIT),
            ('salvadoran_casualties', 3, _p(
                r"\bsalvadoran (?:soldiers?|troops?)\b[^.]{0,25}\b(?:killed|dead|die|dies|died)\b", r"\b(?:kill\w*|death of)\b[^.]{0,25}\bsalvadoran (?:soldiers?|troops?)\b",
                r"\b(?:soldados?|militares) salvadoren\w+\b[^.]{0,25}\b(?:muert\w+|muere\w*|murier\w+|fallec\w+|caid\w+)\b", r"\b(?:mueren?|murieron|fallece\w*)\b[^.]{0,25}\b(?:soldados?|militares) salvadoren\w+",
                r"\bsoldats? salvadoriens?\b[^.]{0,25}\b(?:tues?|morts?)\b")),
            ('salvadoran_offensive', 3, _p(
                r"\b(?:salvadoran|salvadoren\w+|salvadorien\w*|el salvador|bukele)\b[^.]{0,70}\b(?:offensive|ofensiva|assault|raids?|storm\w*|captur\w+|seiz\w+|retak\w+|retoma\w*|abat\w+|operation launched|lance une operation)\b")),
            ('technicians_freed', 2, _p(
                r"\b(?:technicians|tecnicos|techniciens)\b[^.]{0,40}\b(?:freed|rescued|released|found alive|liberad\w+|rescatad\w+|liberes?)\b", r"\b(?:freed|rescued|released|liberan?|rescatan?)\b[^.]{0,30}\b(?:technicians|tecnicos)\b")),
        ],
    },
    'un_force': {
        'name': 'The UN-backed Force (GSF)', 'flag': '🇺🇳', 'icon': '🛡️', 'vector': 'foreign_forces',
        'role': 'The Gang Suppression Force: 5,500 people authorized, a little over half in place, mandate to Mar 31, 2027',
        'baseline': 4,
        'keywords': ['gang suppression force', 'gsf', 'force de repression des gangs', 'frg', 'fuerza de represion', 'fuerza de supresion', 'security council',
                     'conseil de securite', 'consejo de seguridad', 'un-backed force', 'binuh', 'bangladesh', 'batsuuri', 'multinational'],
        'requires_any': ['gang suppression', 'gsf', 'force de repression', 'frg', 'fuerza de represion', 'fuerza de supresion', 'security council',
                         'conseil de securite', 'consejo de seguridad', 'un-backed', 'binuh', 'bangladesh', 'bangladeshi', 'batsuuri', 'multinational', 'multinationale', 'multinacional'],
        'tripwires': [
            ('force_attacked', 3, _p(
                r"\b(?:gang suppression force|gsf|frg|bangladeshi|chadian|un-backed force)\b[^.]{0,50}\b(?:killed|attacked|ambushed|wounded|tues?|attaquee?s?)\b")),
            ('mandate_ends', 4, _p(
                r"\b(?:mandate|mandat|mandato)\b[^.]{0,30}\b(?:expired|lapsed|not renewed|vetoed|a expire|no renovado)\b[^.]{0,60}\bhaiti\b", r"\bhaiti\b[^.]{0,80}\b(?:mandate|mandat|mandato)\b[^.]{0,20}\b(?:expired|lapsed|not renewed|vetoed|a expire)\b")),
            ('force_grows', 1, _p(
                r"\b(?:troops|soldiers|contingent|police)\b[^.]{0,40}\b(?:arrive|arrived|land|deploy|deployed|arrivent|llegan)\b[^.]{0,60}\b(?:gang suppression|gsf|port-au-prince|haiti)\b", r"\b(?:bangladeshi|chadian|kenyan|guatemalan)\b[^.]{0,30}\b(?:arrive|arrived|deploy\w*|land\w*)\b")),
            ('mandate_extended', 1, _p(r"\b(?:extends?|renews?|prolonge|renueva|prorroga)\b[^.]{0,40}\b(?:mandate|mandat|mandato)\b[^.]{0,60}\b(?:haiti|gang suppression)\b")),
        ],
    },
    'haiti_state': {
        'name': 'The Government & the Vote', 'flag': '🇭🇹', 'icon': '🗳️', 'vector': 'politics',
        'role': 'Prime Minister Alix Didier Fils-Aimé, the national police, the electoral council, and the July 18, 2027 vote',
        'baseline': 7,
        'keywords': ['fils-aime', 'prime minister', 'premier ministre', 'primer ministro', 'election', 'elections', 'elecciones', 'cep',
                     'electoral council', 'conseil electoral', 'candidat', 'candidats', 'pnh', 'police nationale', 'haitian police',
                     'parliament', 'constitution', 'referendum'],
        'tripwires': [
            ('government_falls', 4, _p(
                r"\b(?:prime minister|premier ministre|primer ministro|fils-aime)\b[^.]{0,30}\b(?:resigns|resigned|steps down|stepped down|ousted|toppled|flees|fled|assassinated|demissionne|renuncia|derrocado)\b",
                r"\b(?:government|gouvernement|gobierno)\b[^.]{0,20}\b(?:collapses|collapsed|toppled|overthrown|s'effondre|colapsa)\b")),
            ('vote_postponed', 3, _p(
                r"\b(?:elections?|vote|scrutin|elecciones)\b[^.]{0,40}\b(?:postponed|delayed|cancell?ed|reporte\w*|aplaza\w*|pospuest\w*|suspendid\w*)\b", r"\b(?:postpones?|delays?|cancels?|reporte|aplaza|pospone)\b[^.]{0,30}\b(?:elections?|vote|scrutin|elecciones)\b")),
            ('vote_step', 1, _p(
                r"\b(?:electoral (?:council|calendar)|conseil electoral|calendrier electoral|cep)\b[^.]{0,60}\b(?:publish\w*|final list|liste (?:finale|definitive)|opens?|ouvre|publie|registration|inscription)\b")),
            ('political_killing', 3, _p(r"\b(?:candidate|candidat|judge|juge|minister|ministre|police chief)\b[^.]{0,25}\b(?:killed|assassinated|shot dead|assassine|abattu|asesinado)\b")),
        ],
    },
    'us_haiti': {
        'name': 'The United States', 'flag': '🇺🇸', 'icon': '🦅', 'vector': 'us',
        'role': 'Supply flights, sanctions on gang backers, the flight ban to the capital, deportations, and the end of protected status',
        'baseline': 5,
        'keywords': ['united states', 'etats-unis', 'estados unidos', 'eeuu', 'washington', 'trump', 'rubio', 'landau', 'state department', 'embassy',
                     'faa', 'tps', 'temporary protected status', 'deportation', 'deported', 'c-130', 'coast guard', 'southcom', 'marines'],
        'requires_home': True,
        'requires_any': ['united states', 'etats-unis', 'estados unidos', 'eeuu', 'ee.uu.', 'u.s.', 'us', 'american', 'americain', 'americaine', 'americans',
                         'washington', 'trump', 'rubio', 'landau', 'faa', 'tps', 'southcom'],
        'tripwires': [
            ('us_force', 4, _p(r"\b(?:us|u\.s\.|american) (?:troops|marines|forces|airstrikes?|strikes?|drones? strikes?)\b[^.]{0,30}\b(?:land|landed|arrive|arrived|hit|deploy|deployed|kill\w*)\b[^.]{0,40}\bhaiti\b")),
            ('us_sanctions', 2, _p(r"\b(?:us|u\.s\.|united states|washington|treasury|etats-unis|estados unidos)\b[^.]{0,40}\bsan(?:ctions?|ctioned|ciona\w*|ctionne\w*)\b[^.]{0,60}\bhaiti\w*\b")),
            ('flight_ban', 2, _p(r"\bfaa\b[^.]{0,60}\b(?:extends?|ban|bans|prohibit\w*|lifts?)\b", r"\bflights?\b[^.]{0,30}\b(?:suspended|halted|banned)\b[^.]{0,40}\bport-au-prince\b")),
            ('us_deportations', 2, _p(r"\b(?:us|u\.s\.|united states|trump|ice)\b[^.]{0,40}\bdeport\w*\b[^.]{0,40}\bhaiti\w*\b")),
        ],
    },
    'dominican_republic': {
        'name': 'The Dominican Republic', 'flag': '🇩🇴', 'icon': '🚧', 'vector': 'dominican',
        'role': 'The other half of the island: a closed and guarded border, about 380,000 deportations a year, and logistics for El Salvador',
        'baseline': 6,
        'keywords': ['dominican republic', 'republica dominicana', 'republique dominicaine', 'dominican', 'dominicano', 'dominicana', 'dominicain',
                     'santo domingo', 'abinader', 'dajabon', 'ouanaminthe', 'malpasse', 'jimani', 'elias pina', 'repatriados', 'rapatries'],
        'requires_any': ['dominican', 'dominicana', 'dominicano', 'dominicanas', 'dominicanos', 'dominicain', 'dominicaine', 'santo domingo', 'abinader', 'dajabon',
                         'ouanaminthe', 'malpasse', 'jimani', 'elias pina'],
        'tripwires': [
            ('border_clash', 3, _p(r"\b(?:dominican|dominican[oa]s?|dominicains?)\b[^.]{0,40}\b(?:soldiers?|troops?|army|militares|soldados|soldats)\b[^.]{0,40}\b(?:killed|clash\w*|fire on|open fire|shot|muert\w+|enfrenta\w+|tues?|tirent)\b")),
            ('border_closed', 2, _p(r"\b(?:closes?|closed|shuts?|cierra|cerrada|ferme|fermee)\b[^.]{0,30}\b(?:border|frontera|frontiere)\b", r"\b(?:border|frontera|frontiere)\b[^.]{0,30}\b(?:closed|shut|cerrada|fermee)\b")),
            ('mass_expulsions', 2, _p(r"\b(?:dominican|dominican[oa]|dominicaine?|abinader)\b[^.]{0,60}\b(?:deport\w*|expuls\w*|repatri\w*|rapatri\w*|expel\w*)\b[^.]{0,40}\b\d{1,3}[.,]?\d{3}\b")),
        ],
    },
    'humanitarian': {
        'name': 'Hunger & Displacement', 'flag': '🏥', 'icon': '🍚', 'vector': 'humanitarian',
        'role': '1.5 million people driven from home and 5.9 million in acute hunger, about half of the country',
        'baseline': 6,
        'keywords': ['displaced', 'deplaces', 'desplazados', 'famine', 'hunger', 'faim', 'hambre', 'food insecurity', 'cholera', 'hospital',
                     'ocha', 'iom', 'oim', 'unicef', 'wfp', 'pam', 'humanitarian', 'humanitaire', 'humanitaria', 'msf'],
        'tripwires': [
            ('famine', 4, _p(r"\bfamine\b[^.]{0,30}\b(?:declared|confirmed|declaree|confirmee)\b", r"\b(?:declares?|confirms?) famine\b")),
            ('mass_displacement', 2, _p(r"\b\d{1,3}[.,]?\d{3}\b[^.]{0,40}\b(?:displaced|flee|fled|deplaces|desplazad\w+|fuient|huyen)\b", r"\b(?:displaces?|displaced|uproot\w*)\b[^.]{0,20}\b\d{1,3}[.,]?\d{3}\b")),
            ('aid_stops', 3, _p(r"\b(?:msf|doctors without borders|medecins sans frontieres|wfp|unicef|hospital|un)\b[^.]{0,40}\b(?:suspends?|suspended|closes?|closed|halts?|evacuat\w+|suspend|ferme)\b[^.]{0,50}\b(?:haiti|port-au-prince|operations|activit\w+)\b")),
            ('cholera', 2, ['cholera outbreak', 'epidemie de cholera', 'brote de colera', 'cholera cases']),
        ],
    },
}

VECTORS = {
    'gangs': {'name': 'Gang Violence', 'plain': 'gang violence', 'actors': ['gangs']},
    'foreign_forces': {'name': 'Foreign Forces', 'plain': 'the foreign forces that fight the gangs', 'actors': ['el_salvador_force', 'un_force']},
    'politics': {'name': 'Government & the Vote', 'plain': 'the government and the vote', 'actors': ['haiti_state']},
    'us': {'name': 'The United States', 'plain': 'US policy on Haiti', 'actors': ['us_haiti']},
    'dominican': {'name': 'The Dominican Republic', 'plain': 'the Dominican border and expulsions', 'actors': ['dominican_republic']},
    'humanitarian': {'name': 'Hunger & Displacement', 'plain': 'hunger and displacement', 'actors': ['humanitarian']},
}

RED_LINES = [
    {'id': 'government', 'label': 'The government falls', 'tripwires': ['government_falls'],
     'why': 'No parliament and no president can fill the gap. This moves Haiti to L5 until someone takes over.'},
    {'id': 'ports', 'label': 'Gangs take the airport or the fuel port', 'tripwires': ['infrastructure_seized'],
     'why': 'Most fuel for the capital comes in at Varreux, and supply flights land at the airport. This moves Haiti to L5.'},
    {'id': 'vacuum', 'label': 'A foreign force leaves, and gangs take back the ground', 'tripwires': ['salvadoran_pullout', 'mandate_ends'], 'hold': 'vacuum',
     'why': 'When a force leaves, the level does not change. If gangs take back ground in the next 30 days, Haiti goes to L5.'},
    {'id': 'massacre', 'label': 'A mass killing', 'tripwires': ['mass_killing'],
     'why': 'Mass killings drive people from whole districts in a few days. In Carrefour, the UN counted 297 dead from December 2 to 10, 2026.'},
    {'id': 'vote', 'label': 'The vote is postponed', 'tripwires': ['vote_postponed'],
     'why': 'Haiti has not held a national vote since 2016. A new delay leaves the country without an elected government.'},
]
GREEN_LINES = [
    {'id': 'vote_step', 'label': 'The vote stays on its calendar', 'tripwires': ['vote_step'],
     'why': 'Each step that happens on time makes the July 18 vote more real: the candidate list, then registration, then the campaign.'},
    {'id': 'force_grows', 'label': 'The UN-backed force grows or keeps its mandate', 'tripwires': ['force_grows', 'mandate_extended'],
     'why': 'A larger UN-backed force is the only named answer if El Salvador goes home.'},
    {'id': 'technicians', 'label': 'The four Salvadoran technicians come home', 'tripwires': ['technicians_freed'],
     'why': 'Bukele says that his troops leave Haiti that same day. It is good news for four families, and it opens the question of who holds the ground.'},
]

MEANINGS = {
    'gangs': {
        'plain': ('Viv Ansanm is the alliance of the main gangs in Port-au-Prince. The US Secretary of State said on December 9, 2026 '
                  'that gangs hold about half of the capital. The UN counted 4,595 people killed from January to October 2026.'),
        'global': 'The guns come mostly from the United States, and cocaine for the United States and Europe passes through Haiti.',
        'not_implied': 'A gang video or a threat is not an attack. An attack that two outlets report is.',
    },
    'el_salvador': {
        'plain': ('El Salvador sent about 2,000 to 2,500 soldiers after gangs ambushed Salvadoran technicians on October 18, 2026. '
                  'Four technicians are still missing and six Salvadoran soldiers have died. A law lets the troops stay to October 2027, and '
                  'Bukele says that they leave the day the four come home alive.'),
        'global': 'It tests whether the methods that broke the gangs in El Salvador work in another country, against gangs with war weapons.',
        'not_implied': 'Soldiers who go home on a normal rotation are not a pull-out. No report says that El Salvador plans to leave after February.',
    },
    'un_force': {
        'plain': ('The Gang Suppression Force has UN approval for 5,500 people. A little over half were in place by December 21, 2026, '
                  'from seven countries. Its mandate ends on March 31, 2027 unless the Security Council extends it.'),
        'global': 'It took over from the Kenya-led police mission. The countries that pay for it watch whether it can hold the ground that others take.',
        'not_implied': 'A pledge of troops is not a deployment. A plane that lands with soldiers is.',
    },
    'politics': {
        'plain': ('Prime Minister Alix Didier Fils-Aimé governs alone. The presidency is empty and there is no parliament. '
                  'The first round of the vote is set for July 18, 2027, with a second round on October 4.'),
        'global': 'It would be the first national vote since 2016. Foreign forces plan their stay around it.',
        'not_implied': 'A step in the calendar is not a vote. A vote needs open roads, voters and polling places.',
    },
    'us': {
        'plain': ('Washington flies supplies in and backs the foreign forces, but says that it does not take an active part in the fight. '
                  'It bars US airlines from Port-au-Prince to March 2, 2027. Protected status for Haitians in the United States ended on July 27, 2026.'),
        'global': 'The United States pays for much of the effort and also sends people back to Haiti at the same time.',
        'not_implied': 'A statement of support is not a new step. Troops, sanctions or a change to the flight ban are.',
    },
    'dominican': {
        'plain': ('The Dominican migration agency counted about 380,000 deportations of foreigners from January to November 2026. The country sent 10,000 soldiers '
                  'to the border in October. It also gives El Salvador logistics and intelligence.'),
        'regional': 'Every person who is sent back arrives in a country where 1.5 million have already lost their homes.',
        'not_implied': 'Daily deportations are the normal state of this border. A closed crossing or shots across it is a change.',
    },
    'humanitarian': {
        'plain': ('About 1.5 million people have fled their homes and 5.9 million do not have enough to eat. More than 39,000 fled in the '
                  'four weeks after November 30, 2026, when the fight moved to Carrefour.'),
        'regional': 'People who cannot stay go north to Cap-Haïtien, across the border, or to sea.',
        'not_implied': 'A new appeal for money is not a new crisis. Famine, a closed hospital or a mass flight is.',
    },
}

TRIPWIRE_PLAIN = {
    'mass_killing': ('a mass killing', 'kinetic'),
    'infrastructure_seized': ('gangs taking a key site such as the airport, the fuel port or a power plant', 'kinetic'),
    'gang_infra_threat': ('a gang threat to the airport or the fuel depots', 'kinetic'),
    'gang_threat': ('a new threat from a gang leader', 'kinetic'),
    'hostages': ('foreigners or aid workers kidnapped', 'kinetic'),
    'salvadoran_pullout': ('El Salvador pulling its troops out', 'kinetic'),
    'salvadoran_casualties': ('Salvadoran soldiers killed', 'kinetic'),
    'salvadoran_offensive': ('an offensive by Salvadoran troops', 'kinetic'),
    'technicians_freed': ('the missing Salvadoran technicians freed', 'diplomatic'),
    'force_attacked': ('an attack on the UN-backed force', 'kinetic'),
    'mandate_ends': ('the end of the UN-backed force\'s mandate', 'diplomatic'),
    'force_grows': ('more troops for the UN-backed force', 'kinetic'),
    'mandate_extended': ('a longer mandate for the UN-backed force', 'diplomatic'),
    'government_falls': ('the fall of the government', 'governance'),
    'vote_postponed': ('a delay of the vote', 'governance'),
    'vote_step': ('a step toward the July 18 vote', 'governance'),
    'political_killing': ('the killing of a candidate or an official', 'kinetic'),
    'us_force': ('US forces acting in Haiti', 'kinetic'),
    'us_sanctions': ('US sanctions tied to Haiti', 'diplomatic'),
    'flight_ban': ('a change to flights into Port-au-Prince', 'economic'),
    'us_deportations': ('US deportations to Haiti', 'humanitarian'),
    'border_clash': ('shots or a clash at the Dominican border', 'kinetic'),
    'border_closed': ('a closed Dominican border', 'diplomatic'),
    'mass_expulsions': ('mass expulsions from the Dominican Republic', 'humanitarian'),
    'famine': ('famine', 'humanitarian'),
    'mass_displacement': ('thousands of people forced from home', 'humanitarian'),
    'aid_stops': ('an aid group or a hospital stopping work', 'humanitarian'),
    'cholera': ('a cholera outbreak', 'humanitarian'),
}

TRIPWIRE_MEANING = {
    'mass_killing': 'gangs', 'infrastructure_seized': 'gangs', 'gang_infra_threat': 'gangs', 'gang_threat': 'gangs', 'hostages': 'gangs',
    'salvadoran_pullout': 'el_salvador', 'salvadoran_casualties': 'el_salvador', 'salvadoran_offensive': 'el_salvador', 'technicians_freed': 'el_salvador',
    'force_attacked': 'un_force', 'mandate_ends': 'un_force', 'force_grows': 'un_force', 'mandate_extended': 'un_force',
    'government_falls': 'politics', 'vote_postponed': 'politics', 'vote_step': 'politics', 'political_killing': 'politics',
    'us_force': 'us', 'us_sanctions': 'us', 'flight_ban': 'us', 'us_deportations': 'us',
    'border_clash': 'dominican', 'border_closed': 'dominican', 'mass_expulsions': 'dominican',
    'famine': 'humanitarian', 'mass_displacement': 'humanitarian', 'aid_stops': 'humanitarian', 'cholera': 'humanitarian',
}

SO_WHAT_RULES = [
    {'tripwires': ['government_falls'], 'weight': 8.0,
     'confirmed': 'The government fell. No parliament and no president can replace it, so the question is who takes over. If someone does, the level goes back to L4.',
     'single': 'One outlet reports that the government fell. No second outlet confirms it yet.'},
    {'tripwires': ['salvadoran_pullout', 'mandate_ends'], 'weight': 7.6,
     'confirmed': ('A foreign force is leaving. The question is what it leaves behind. If gangs take back streets, it left a gap. '
                   'If the streets stay quiet, the ground was ready.'),
     'single': 'One outlet reports that a foreign force is leaving. No second outlet confirms it yet.'},
    {'tripwires': ['infrastructure_seized'], 'weight': 7.4,
     'confirmed': 'Gangs took a key site. If it is the airport or the fuel port, the capital can run out of fuel and medicine in days.'},
    {'tripwires': ['mass_killing'], 'weight': 6.8,
     'confirmed': 'Two or more outlets report a mass killing. Whole districts empty in the days that follow, and the camps and the border feel it first.'},
    {'tripwires': ['vote_postponed'], 'weight': 6.4,
     'confirmed': 'The vote is delayed. Every foreign force has planned its stay around July 18, so a delay reopens the question of who stays.'},
    {'tripwires': ['salvadoran_casualties', 'salvadoran_offensive'], 'weight': 6.0,
     'confirmed': 'El Salvador\'s troops are in the fight this week. Losses matter in San Salvador too: Bukele asks for a new term on February 28.'},
    {'tripwires': ['technicians_freed'], 'weight': 5.8,
     'confirmed': 'The missing technicians are free. Bukele said that his troops leave that same day, so watch for a date.'},
    {'tripwires': ['border_clash', 'border_closed'], 'weight': 5.2,
     'confirmed': 'The Dominican border changed. A closed crossing cuts food and fuel for the Haitian side within days.'},
    {'tripwires': ['famine', 'aid_stops'], 'weight': 5.0,
     'confirmed': 'Aid is failing somewhere in Haiti. With 5.9 million people short of food, a closed hospital or a stopped convoy costs lives fast.'},
]
VECTOR_SO_WHAT = {
    'gangs': (3.8, 'There is more news than usual about gang violence. ' + MEANINGS['gangs']['not_implied']),
    'foreign_forces': (3.6, 'There is more news than usual about the foreign forces. ' + MEANINGS['el_salvador']['not_implied']),
    'politics': (3.4, 'There is more news than usual about the government and the vote. ' + MEANINGS['politics']['not_implied']),
    'dominican': (3.0, 'There is more news than usual about the Dominican border. ' + MEANINGS['dominican']['not_implied']),
    'humanitarian': (2.8, 'There is more news than usual about hunger and displacement. ' + MEANINGS['humanitarian']['not_implied']),
    'us': (2.6, 'There is more news than usual about US policy on Haiti. ' + MEANINGS['us']['not_implied']),
}
STANDING_SO_WHAT = [
    ('The question that few people ask: if Bukele pulls his troops out after his vote on February 28, who holds the ground before Haiti votes '
     'on July 18? No report says that he plans to. But the UN-backed force is a little over half full, and its mandate ends on March 31.'),
    'Asifah does not make its own predictions. This tracker reads what open sources report about Haiti, to help inform geopolitical analysts.',
]

CONFIG = {
    'unasked_question': UNASKED['haiti'], 'ripples': RIPPLES['haiti'], 'ripples_as_of': '2026-12-26',
    'slug': 'haiti', 'name': 'Haiti', 'flag': '🇭🇹', 'version': VERSION, 'facts_as_of': '2026-12-26',
    'source_class': 'absorber',
    'hold': haiti_hold.state,
    'actors': ACTORS, 'vectors': VECTORS,
    'rss_feeds': {},
    'google_queries': [
        ('Haiti gangs', 'en-US', 'US'), ('Haiti Salvadoran troops', 'en-US', 'US'), ('Haiti prime minister election', 'en-US', 'US'),
        ('Haiti "Gang Suppression Force"', 'en-US', 'US'), ('Haiti United States', 'en-US', 'US'), ('Haiti displaced hunger', 'en-US', 'US'),
        ('Haïti gangs', 'fr', 'FR'), ('Haïti Fils-Aimé élections', 'fr', 'FR'), ('Haïti Salvador soldats', 'fr', 'FR'),
        ('Haití tropas salvadoreñas', 'es-419', 'US'), ('Haití República Dominicana frontera', 'es-419', 'DO'),
        ('haitianos deportados República Dominicana', 'es-419', 'DO'),
        ('site:haitilibre.com', 'en-US', 'US'), ('site:lenouvelliste.com', 'fr', 'FR'), ('site:haitiantimes.com', 'en-US', 'US'),
        ('site:reliefweb.int Haiti', 'en-US', 'US'),
    ],
    'gdelt_en': ['Haiti gangs', 'Haiti Salvadoran troops'],
    'gdelt_fr': ['Haïti gangs'],
    'gdelt_es': ['Haití salvadoreños'],
    'newsapi_queries': ['Haiti gangs', 'Haiti El Salvador troops', 'Haiti election'],
    'brave_queries': ['Haiti gangs news', 'Haiti Salvadoran troops', 'Haiti Gang Suppression Force'],
    'scrub': ['little haiti', 'petite haiti'],
    'context_terms': ('haiti', 'haitian', 'haitians', 'haitien', 'haitienne', 'haitiens', 'haitiennes', 'haitiano', 'haitiana', 'haitianos', 'haitianas',
                      'port-au-prince', 'puerto principe', 'cap-haitien', 'viv ansanm', 'fils-aime', 'carrefour feuilles', 'martissant',
                      'village-de-dieu', 'cite soleil', 'croix-des-bouquets', 'artibonite', 'kenscoff', 'varreux', 'gonaives', 'petion-ville'),
    'own_outlets': ('haitilibre', 'haiti libre', 'le nouvelliste', 'lenouvelliste', 'haitian times', 'haitiantimes', 'alterpresse', 'gazette haiti',
                    'juno7', 'rezo nodwes', 'ayibopost', 'icihaiti'),
    'own_tld': '.ht/',
    'foreign_markers': ('world cup', 'coupe du monde', 'gold cup', 'miami heat', 'springfield', 'venezuela', 'cuba', 'colombia', 'ukraine', 'gaza'),
    'exclusions': {
        'mass_killing': _p(r"\banniversar\w*|\bearthquake|\bseisme|\bterremoto|\bsince january|\bthis year|\bin 20(?:1\d|2[0-5])\b|\bboat\b|\bshipwreck"),
        'infrastructure_seized': _p(r"\bretak\w*|\bretook|\brecaptur\w*|\breprend\w*|\brecuper\w*|\bfrom (?:the )?gangs?\b|\bthreat\w*|\bcould\b|\btried\b|\battempt\w*"),
        'salvadoran_pullout': _p(r"\bwill\b|\bwould\b|\bcould\b|\bif\b|\bwhen\b|\buntil\b|\breplac\w*|\breempla\w*|\brelev\w*|\brotat\w*|\bvolunt\w*|\bchose\b|\boptar\w*|\bcuando\b|\bhasta\b") + [haiti_hold._NOT_PULLOUT],
        'government_falls': _p(r"\bcalls? (?:for|on)\b|\bdemand\w*|\burge\w*|\bformer\b|\bhenry\b|\bmoise\b|\bif\b|\bcould\b|\bmay\b|\bdenies\b|\brefus\w*"),
        'salvadoran_offensive': _p(r"\bcharm offensive\b"),
        # Salvadorans who go home or rotate are not a bigger UN-backed force.
        'force_grows': _p(r"\bsalvador\w*|\bbukele\b|\breturn\w*|\bgo(?:es|ing)? home\b|\bregres\w*|\brentr\w*|\bwill\b|\bpledg\w*|\bplan\w*|\bto deploy\b|\bpromis\w*"),
        'technicians_freed': _p(r"\buntil\b|\bwhen\b|\bunless\b|\bif\b|\bdemand\w*|\bstill missing\b|\bhasta\b|\bcuando\b"),
        'us_force': _p(r"\bno (?:us|u\.s\.|american)\b|\brule\w* out\b|\bwon't\b|\bnot\b|\bcould\b|\bwould\b|\b19(?:15|34|94)\b|\bin 2004\b"),
        'famine': _p(r"\brisk\b|\bbrink\b|\bcould\b|\bwarn\w*|\bsudan\b|\bgaza\b"),
        'vote_postponed': _p(r"\bnot\b|\bno\b|\bwill not\b|\bn'est pas\b|\bcould\b|\bmay\b|\bif\b"),
    },
    'standing_note': 'That does not mean calm: gangs still hold about half of the capital, and foreign soldiers fight there.',
    'hold_l5_note': ('L5 needs one of three events, reported by two or more outlets: the government falls and nobody takes over, gangs take the airport or '
                     'the fuel port, or gangs take back ground in the 30 days after a foreign force leaves. This scan found none.'),
    'red_lines': RED_LINES, 'green_lines': GREEN_LINES,
    'meanings': MEANINGS, 'tripwire_plain': TRIPWIRE_PLAIN, 'tripwire_meaning': TRIPWIRE_MEANING,
    'actor_meaning': {'gangs': 'gangs', 'el_salvador_force': 'el_salvador', 'un_force': 'un_force', 'haiti_state': 'politics',
                      'us_haiti': 'us', 'dominican_republic': 'dominican', 'humanitarian': 'humanitarian'},
    'vector_pressure': {'gangs': 'kinetic', 'foreign_forces': 'kinetic', 'politics': 'governance', 'us': 'diplomatic',
                        'dominican': 'diplomatic', 'humanitarian': 'humanitarian'},
    'so_what_rules': SO_WHAT_RULES, 'vector_so_what': VECTOR_SO_WHAT, 'standing_so_what': STANDING_SO_WHAT,
    'quiet_so_what': ('The news on Haiti is quiet in this scan. That does not mean that Haiti is calm: gangs still hold about half of the capital, '
                      'and bad roads and threats keep reporters away.'),
    'background': MEANINGS['politics']['plain'],
    'spokes': [
        ('el_salvador', 'el_salvador_force', 'combat_partner',
         'El Salvador\'s soldiers lead the offensives against the gangs in Port-au-Prince. If they leave before July 18, 2027, someone else must hold those streets for the vote.'),
        ('haiti_gangs', 'gangs', 'home_base',
         'Haiti is the home base of Viv Ansanm. Its gangs hold about half of the capital, and the July 18, 2027 vote needs those streets.'),
        ('us', 'us_haiti', 'fragile_state',
         'Washington flies in supplies and backs the foreign forces, but does not take an active part in the fight. It also deports people to Haiti.'),
        ('dominican_republic', 'dominican_republic', 'border_pressure',
         'The Dominican Republic counts about 380,000 deportations a year and guards the border with soldiers. It also helps El Salvador\'s troops.'),
    ],
    'spoke_options': {
        'el_salvador': {'lines': {
            'support': 'El Salvador\'s troops in Haiti are in the news.',
            'pullback': 'Reports say that El Salvador is moving troops out of Haiti.',
            'pressure': 'El Salvador and Haiti disagree in public this week.',
            'mixed': 'El Salvador\'s troops fight in Haiti, and the two governments also have a dispute in the news.',
            'talks': 'El Salvador and Haiti are talking about the troops.'}},
        'haiti_gangs': {'hostile': True, 'lines': {
            'pressure': 'Attacks by gangs, or fights against them, are in the news in Haiti.',
            'mixed': 'Gang attacks are in the news in Haiti, and so is talk of a deal or a truce.',
            'support': 'News about Haiti\'s gangs names money or weapons this week.',
            'talks': 'Talks with Haiti\'s gangs are in the news.',
            'pullback': 'Reports say that gangs gave up ground in Haiti.'}},
        'dominican_republic': {'lines': {
            'migration': 'The Dominican Republic\'s deportations to Haiti are in the news.',
            'pressure': 'The Dominican Republic and Haiti are at odds over the border.',
            'support': 'Dominican soldiers or aid at the border are in the news.',
            'mixed': 'The Dominican Republic helps the fight against the gangs, and also presses Haiti at the border.',
            'talks': 'The two governments on the island are talking.'}},
    },
    'hub_names': {'us': 'US', 'el_salvador': 'El Salvador', 'dominican_republic': 'Dominican Republic', 'haiti_gangs': "Haiti's gangs"},
    'fingerprints': {'haiti_foreign_force_exit': ['salvadoran_pullout', 'mandate_ends'],
                     'haiti_mass_violence': ['mass_killing', 'infrastructure_seized'],
                     'haiti_vote_delay': ['vote_postponed']},
}

tracker = CountryRhetoricTracker(CONFIG)


def scan_haiti_rhetoric(force=False):
    return tracker.scan(force=force)


def register_haiti_rhetoric_endpoints(app, force_gate=None, start_background=True):
    tracker.register(app, force_gate=force_gate, start_background=start_background, warmup_seconds=600)
