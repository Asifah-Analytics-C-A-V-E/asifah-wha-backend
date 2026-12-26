"""
rhetoric_tracker_colombia.py -- Colombia Rhetoric & Pressure Tracker v1.0.0
Asifah Analytics -- WHA backend -- built Dec 26 2026 (shared engine: wha_rhetoric_engine.py 1.4.0)

THE SO WHAT (why Colombia matters)
  Local:    About 29,000 armed-group members fight the army and each other. In 2026
            they used explosive drones hundreds of times. The government ended the
            peace talks in August and attacks the groups from the air.
  Regional: The ELN fights on both sides of the Venezuelan border. The same routes
            run through Ecuador, Panama and Brazil.
  Global:   Colombia grows more coca than any other country. It is also the test of
            how far the United States goes into a war against armed groups when the
            government is a friend.
  Unasked question: if the US helps to strike the ELN on both sides of the border,
            where do the fighters go next?

THE LEVEL
  Colombia rests at L3 (a proposal, Dec 26 2026). colombia_hold.py keeps it there and
  states what moves it to L4 or L2. Every trigger in this file is severity 3 or lower,
  so only colombia_hold.py can bring L4.

A US STRIKE (site owner, Dec 26 2026)
  With the approval of the legitimate government it is support: the US line shows
  support, and the violence still counts for Colombia. Without that approval it is an
  attack on Colombia.

LANGUAGES: Spanish and English. Articles stay in their original language.

Honesty rules
  * Many attacks have no confirmed author. The page says "not named" when the reports
    do not name a group.
  * Counts of drone attacks differ by source. The page gives the source and the date.
  * An armed group's claim is a claim. It never sets a level by itself.
  * Asifah does not make its own predictions. This tracker reads what open sources
    report, to help inform geopolitical analysts.

Facts as of Dec 26 2026 (re-verify ~Feb 9 2027). Sources: Infobae and El Tiempo on the
army's count (Nov 11 2026); OCHA (Dec 23 2026); Defensoria del Pueblo (Dec 21 2026);
FIP via Infobae (Dec 21 2026); La FM (Nov 30 2026); Latin Times (Dec 10 2026); Infobae
on the New York Times report (Nov 10 2026); InSight Crime; USTR fact sheet (Dec 2026);
ColombiaOne (Dec 17 and 23 2026); IntelliNews (Nov 24 2026); UNODC via Colombiacheck.

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

import re

import armed_groups as G
import colombia_hold as H
from wha_rhetoric_engine import CountryRhetoricTracker
from wha_ripples import RIPPLES, UNASKED

VERSION = '1.0.0'


def _p(*patterns):
    """Patterns for folded text: lower case, no accents."""
    return [re.compile(p) for p in patterns]


_NAMED = (r"(?:\beln\b|\bnational liberation army\b|\bejercito de liberacion nacional\b|\bdissidents?\b|\bdisiden\w+\b|\bfarc\b|\bclan del golfo\b|\bgulf clan\b|\bguerr?ill\w+\b|"
          r"\brebels?\b|\barmed groups?\b|\bgrupos? armados?\b|\bnarcoterroristas?\b)")
_US = r"(?:\bus\b|\bu\.s\.|\bunited states\b|\bwashington\b|\btrump\b|\brubio\b|\bhegseth\b|\bee\.? ?uu\b|\beeuu\b|\bestados unidos\b|\bestadounidenses?\b|\bsouthcom\b|\bcomando sur\b)"

ACTORS = {
    'attacks': {
        'name': 'Attacks & Drones (all groups)', 'flag': '⚫', 'icon': '💥', 'vector': 'armed_groups',
        'role': 'Every attack in the news, also those that no group is named for. Explosive drones caused more than half of the injuries among soldiers in 2026, to November 30.',
        'baseline': 14,
        'keywords': ['ataque', 'ataques', 'atentado', 'atentados', 'drones', 'dron', 'drone', 'explosivos', 'explosivo', 'explosion', 'bomba', 'carro bomba', 'car bomb',
                     'attack', 'attacks', 'bomb', 'ambush', 'emboscada', 'masacre', 'massacre', 'hostigamiento', 'francotirador', 'sniper', 'grenade', 'granada'],
        'tripwires': [
            ('mass_casualty', 3, [G.Any(H.mass)]),
            ('leader_attack', 3, [G.Any(H.leader)]),
            ('attack_wave', 3, _p(
                r"\b(?:wave|surge|spate|string|series) of (?:\w+ )?(?:attacks?|bombings?|violence|drone attacks?)\b", r"\b(?:ola|oleada|escalada|racha) (?:de |terrorista|violenta)(?:ataques|atentados|violencia|terror)?\b",
                r"\bplan pistola\b")),
            ('city_seized', 3, [G.Any(H.city)]),
            ('forces_killed', 2, _p(
                r"\b(?:soldiers?|police(?: officers?)?|marines?)\b[^.]{0,30}\b(?:killed|dead|die[sd]?)\b", r"\bkill(?:s|ed)?\b[^.]{0,25}\b(?:soldiers?|police officers?|police|marines?)\b",
                r"\b(?:soldados?|militares|policias?|patrulleros?|uniformados?|infantes de marina)\b[^.]{0,30}\b(?:muert\w+|asesinad\w+|fallecid\w+|murio|murieron|mueren)\b",
                r"\b(?:asesina\w*|matan|mato|mueren|murieron|murio)\b[^.]{0,25}\b(?:soldados?|militares|policias?|patrulleros?|uniformados?)\b")),
            ('drone_attack', 2, _p(
                r"\bdrone (?:attacks?|strikes?|bombs?)\b", r"\bexplosive[- ](?:laden )?drones?\b", r"\b(?:ataques?|atentados?|atac\w+|explosivos?|granadas?|bombas?)\b[^.]{0,25}\bdron(?:es)?\b", r"\bdron(?:es)?(?: \w+){0,2} (?:bomba|explosivos?|atac\w+)\b")),
        ],
    },
    'eln': {
        'name': 'The ELN', 'flag': '⚫', 'icon': '🎯', 'vector': 'armed_groups',
        'role': 'The National Liberation Army: about 7,200 members on the army\'s July 2026 count, on both sides of the Venezuelan border',
        'baseline': 8,
        'keywords': ['eln', 'ejercito de liberacion nacional', 'national liberation army', 'pablo beltran', 'antonio garcia', 'gabino', 'pablito', 'silvana guerrero', 'frente de guerra nororiental'],
        'requires_any': ['eln', 'ejercito de liberacion nacional', 'national liberation army'],
        'tripwires': [
            ('fighters_move', 2, _p(
                r"\b(?:eln|guerr?ill\w+)\b[^.]{0,60}\b(?:flee|flees|fled|relocat\w+|moves? (?:to|into|its|their)|mov(?:ed|ing) (?:to|into)|cross(?:es|ed|ing)? (?:into|the border)|shelter|safe haven|hu(?:yen|yeron|ye)|trasladan?|trasladaron|cruza\w*|repliega\w*|refugia\w*)\b[^.]{0,50}\b(?:nicaragua|venezuela|ecuador|brazil|brasil|panama|peru|colombia|border|frontera|cuba)\b")),
            ('armed_strike', 2, _p(r"\bparo armado\b", r"\barmed strike\b(?! group)")),
            ('eln_threat', 2, _p(
                r"\beln\b[^.]{0,40}\b(?:threat\w*|warn\w*|vows?|declares?|amenaz\w*|advier\w*|advirtio|declara\w*)\b[^.]{0,60}\b(?:attacks?|target\w*|military objective|war|us|troops|ataques?|objetivo militar|tropas|celebraciones|guerra|estadounidense\w*)\b")),
            ('eln_talks', 1, _p(
                r"\beln\b[^.]{0,50}\b(?:propos\w+|offers?|calls? for|seeks?|propon\w*|propuso|plantea|ofrece)\b[^.]{0,40}\b(?:talks?|dialogue|dialogo|truce|tregua|ceasefire|cese|negotiat\w*|negociaci\w*)\b")),
        ],
    },
    'farc_dissidents': {
        'name': 'The FARC Dissidents', 'flag': '⚫', 'icon': '🔥', 'vector': 'armed_groups',
        'role': 'Fighters who refused or left the 2016 peace deal. Iván Mordisco and Calarcá lead the two largest factions, with about 7,500 members together.',
        'baseline': 8,
        'keywords': ['disidencias', 'disidencia', 'disidentes', 'dissidents', 'dissident', 'mordisco', 'calarca', 'estado mayor central', 'emc', 'segunda marquetalia', 'frente 33', '33rd front',
                     'franco benavides', 'dagoberto ramos', 'jaime martinez', 'carlos patino', 'comandos de la frontera', 'ivan marquez'],
        'requires_any': ['disidencias', 'disidencia', 'disidentes', 'dissidents', 'dissident', 'mordisco', 'calarca', 'estado mayor central', 'segunda marquetalia', 'frente 33', '33rd front',
                         'franco benavides', 'dagoberto ramos', 'jaime martinez', 'comandos de la frontera', 'farc'],
        'tripwires': [
            ('groups_clash', 2, _p(
                r"\b(?:eln|disiden\w+|dissidents?|farc|frente 33|33rd front|clan del golfo)\b[^.]{0,60}\b(?:clash\w*|fight\w*|war|turf|enfrentamientos?|combates?|disputa\w*|guerra)\b[^.]{0,60}\b(?:eln|disiden\w+|dissidents?|farc|frente 33|33rd front|clan del golfo)\b")),
            ('commander_killed', 2, _p(
                r"\b(?:commander|leader|cabecilla|jefe|alias)\b[^.]{0,50}\b(?:killed|dead|abatid\w+|muert\w+|dado de baja|neutraliza\w*)\b", r"\b(?:kill(?:s|ed)|abate\w*|abatio|muere|murio)\b[^.]{0,40}\b(?:commander|cabecilla|alias)\b")),
        ],
    },
    'clan_del_golfo': {
        'name': 'The Clan del Golfo & Gangs', 'flag': '⚫', 'icon': '💰', 'vector': 'armed_groups',
        'role': 'The largest armed group, with about 10,300 members on the army\'s count. It earns from cocaine, gold and migrants on the Caribbean and Pacific coasts.',
        'baseline': 6,
        'keywords': ['clan del golfo', 'gulf clan', 'egc', 'gaitanistas', 'agc', 'chiquito malo', 'tren de aragua', 'pachenca', 'autodefensas conquistadoras', 'narcotraficantes', 'bandas criminales'],
        'tripwires': [
            ('clan_offensive', 2, _p(r"\b(?:clan del golfo|gulf clan|egc|gaitanistas)\b[^.]{0,60}\b(?:attack\w*|kill\w*|seiz\w*|threat\w*|ataca\w*|ataque\w*|asesina\w*|amenaza\w*|toma\w*|enfrenta\w*)\b")),
        ],
    },
    'colombia_state': {
        'name': 'The Government & the Army', 'flag': '🇨🇴', 'icon': '🎖️', 'vector': 'state',
        'role': 'President Abelardo de la Espriella, in office since August 7, 2026. He ended the peace talks and ordered strikes on the armed groups.',
        'baseline': 10,
        'keywords': ['de la espriella', 'jorge mora', 'ministro de defensa', 'defence minister', 'defense minister', 'ejercito', 'fuerzas militares', 'fuerza aeroespacial', 'colombian army',
                     'bombardeo', 'bombardeos', 'airstrike', 'offensive', 'ofensiva', 'operacion', 'casa de narino', 'consejo de seguridad', 'conmocion interior'],
        'tripwires': [
            ('us_strike_ok', 3, [G.Any(lambda t: H.us_strike(t) == 'approved')]),
            ('us_strike_unclear', 3, [G.Any(lambda t: H.us_strike(t) == 'unclear')]),
            ('army_strike', 2, _p(
                r"\bbombarde(?:o|os|a|an|aron)\b[^.]{0,80}\b(?:campamento|disiden\w+|eln|guerrill\w+|clan del golfo|segunda marquetalia|muert\w+|abatid\w+)\b",
                r"\b(?:army|military|air force|colombia(?:n)?)\b[^.]{0,40}\b(?:airstrikes?|air strikes?|strikes?|bombs|bombed|raid)\b[^.]{0,60}\b(?:rebels?|dissidents?|eln|farc|camp|guerr?ill\w+|clan)\b",
                r"\b\d{1,3}\b(?: \w+){0,3} (?:rebels?|dissidents?|guerrill\w+|disidentes)\b[^.]{0,20}\b(?:killed|dead|muert\w+|abatid\w+|mueren)\b")),
            ('emergency_powers', 2, _p(r"\bconmocion interior\b", r"\bestado de excepcion\b", r"\bstate of (?:emergency|internal commotion|exception)\b")),
            ('ceasefire', 1, [G.Any(H.truce)]),
        ],
    },
    'us_colombia': {
        'name': 'The United States', 'flag': '🇺🇸', 'icon': '🦅', 'vector': 'us',
        'role': 'Training, intelligence, drones and aid for Colombia\'s army, a trade deal that is not signed yet, and pressure over coca',
        'baseline': 7,
        'keywords': ['united states', 'estados unidos', 'eeuu', 'ee.uu.', 'ee. uu.', 'washington', 'trump', 'rubio', 'hegseth', 'southcom', 'comando sur', 'state department', 'fbi', 'dea', 'green berets',
                     'estadounidense', 'estadounidenses', 'arancel', 'aranceles', 'tariff', 'tariffs', 'embajada de estados unidos'],
        'requires_home': True,
        'requires_any': ['united states', 'estados unidos', 'eeuu', 'ee.uu.', 'ee. uu.', 'ee uu', 'u.s.', 'us', 'washington', 'trump', 'rubio', 'hegseth', 'southcom', 'comando sur', 'fbi', 'dea',
                         'estadounidense', 'estadounidenses', 'american'],
        'tripwires': [
            ('us_strike_against', 3, [G.Any(lambda t: H.us_strike(t) == 'against')]),
            ('us_forces_vote', 2, _p(
                r"\b(?:senate|senado|congress|congreso)\b[^.]{0,70}\b(?:us|u\.s\.|american|foreign|estadounidense\w*|extranjer\w+|estados unidos|ee\.? ?uu)\b[^.]{0,30}\b(?:troops?|forces|operations?|tropas|militares|operaciones)\b",
                r"\b(?:tropas|militares|operaciones|troops|forces)\b[^.]{0,30}\b(?:estadounidenses?|extranjer\w+|estados unidos|ee\.? ?uu|us|american)\b[^.]{0,60}\b(?:senado|congreso|senate|congress)\b")),
            ('us_forces_arrive', 2, _p(
                r"\b(?:us|u\.s\.|american) (?:troops|soldiers|forces|special forces|marines|drones)\b[^.]{0,30}\b(?:arrive|arrived|land|landed|deploy|deployed|sent)\b[^.]{0,40}\bcolombia\b",
                r"\b(?:soldados|militares|tropas)\b(?: \w+){0,2} (?:estadounidenses|de (?:estados unidos|ee\.? ?uu\.?|eeuu))\b[^.]{0,30}\b(?:llega\w*|desplieg\w*|despleg\w*|arriba\w*)\b")),
            ('us_pressure', 2, _p(
                _US + r"[^.]{0,40}\b(?:sanctions?|sanction(?:s|ed)|decertif\w+|visas? revok\w+|cuts? aid|sancion\w*|descertific\w*|retira visas?|recorta (?:la )?ayuda)\b",
                r"\b(?:descertific\w*|decertif\w+)\b[^.]{0,40}\bcolombia\b")),
            ('us_trade_signed', 1, _p(
                r"\b(?:sign(?:s|ed)?|firma\w*)\b[^.]{0,50}\b(?:trade (?:deal|agreement|pact)|acuerdo comercial|acuerdo de comercio)\b", r"\b(?:trade (?:deal|agreement)|acuerdo comercial)\b[^.]{0,30}\b(?:signed|enters into force|firmado|entra en vigor)\b")),
        ],
    },
    'venezuela_border': {
        'name': 'Venezuela & the Border', 'flag': '🇻🇪', 'icon': '🚧', 'vector': 'border',
        'role': 'A border of about 2,200 km that the ELN uses as its rear base. Venezuela bombed an ELN camp in Apure on October 30, 2026, with US help on press reports.',
        'baseline': 7,
        'keywords': ['venezuela', 'venezolano', 'venezolanos', 'venezolana', 'venezuelan', 'caracas', 'delcy rodriguez', 'apure', 'zulia', 'tachira', 'cucuta', 'frontera', 'border', 'guajira', 'maicao'],
        'requires_home': True,
        'requires_any': ['venezuela', 'venezolano', 'venezolanos', 'venezolana', 'venezolanas', 'venezuelan', 'venezuelans', 'caracas', 'delcy rodriguez', 'apure', 'zulia', 'tachira'],
        'tripwires': [
            ('border_clash', 3, [G.Any(H.border)]),
            ('eln_hit_in_venezuela', 2, _p(
                r"\bvenezuela\w*\b[^.]{0,60}\b(?:bomb\w*|strikes?|airstrikes?|struck|bombarde\w*|ataca\w*)\b[^.]{0,60}\b(?:eln|guerr?ill\w+|camp|campamento)\b", r"\b(?:strikes?|bombardeo|bomb\w*|drones?)\b[^.]{0,50}\b(?:eln|guerr?ill\w+)\b[^.]{0,50}\b(?:venezuela|apure|zulia)\b")),
            ('border_closed', 2, _p(r"\b(?:closes?|closed|shuts?|cierra|cerrada|cierre)\b[^.]{0,30}\b(?:border|frontera)\b", r"\b(?:border|frontera)\b[^.]{0,25}\b(?:closed|shut|cerrada)\b")),
            ('border_cooperation', 1, _p(
                r"\bcolombia\b[^.]{0,20}\bvenezuela\b[^.]{0,60}\b(?:agree\w*|cooperat\w*|joint|coordinat\w*|reopen\w*|acuerd\w*|cooperaci\w*|conjunt\w*|coordina\w*|reabr\w*)\b")),
        ],
    },
    'china_colombia': {
        'name': 'China', 'flag': '🇨🇳', 'icon': '🏗️', 'vector': 'powers',
        'role': 'Colombia\'s largest supplier, with 28.8% of its imports in January to September 2026, and the lead builder of the Bogotá metro',
        'baseline': 4,
        'keywords': ['china', 'chino', 'chinos', 'chinese', 'beijing', 'pekin', 'belt and road', 'franja y la ruta', 'ruta de la seda', 'metro de bogota', 'huawei', 'taiwan'],
        'requires_home': True,
        'requires_any': ['china', 'chino', 'chinos', 'chinese', 'beijing', 'pekin', 'franja y la ruta', 'belt and road', 'ruta de la seda'],
        'tripwires': [
            ('china_break', 2, _p(
                r"\b(?:leaves?|quits?|withdraws?|exits?|abandona|se retira|sale)\b[^.]{0,30}\b(?:belt and road|franja y la ruta|ruta de la seda)\b", r"\bchina\b[^.]{0,40}\b(?:warns?|red line|retaliat\w*|advierte|linea roja|represalia\w*)\b[^.]{0,60}\bcolombia\b")),
        ],
    },
    'israel_colombia': {
        'name': 'Israel', 'flag': '🇮🇱', 'icon': '🤝', 'vector': 'powers',
        'role': 'Ties are back since August 2026. Colombia opened an embassy in Jerusalem in October, and the two defence ministries talk about drone defence.',
        'baseline': 3,
        'keywords': ['israel', 'israeli', 'israelies', 'israelis', 'jerusalen', 'jerusalem', 'herzog', 'eisenkot', 'netanyahu', 'pegasus'],
        'requires_home': True,
        'requires_any': ['israel', 'israeli', 'israelies', 'israelis', 'jerusalen', 'jerusalem'],
        'tripwires': [
            ('israel_defence', 2, _p(
                r"\bisrael\w*\b[^.]{0,60}\b(?:arms|weapons|defen[cs]e (?:deal|agreement|pact)|anti-?drone|missiles?|armas|acuerdo de defensa|antidron\w*|misiles)\b[^.]{0,50}\b(?:colombia|deal|agreement|acuerdo|firma\w*|sign\w*|compra\w*|buys?)\b")),
        ],
    },
    'coca_trade': {
        'name': 'Coca, Oil & Trade', 'flag': '🌿', 'icon': '🛢️', 'vector': 'economy',
        'role': 'About 261,000 hectares of coca at the end of 2024 on the UN count, plus the oil, coal, gold and coffee that pay for the state',
        'baseline': 6,
        'requires_home': True,   # A Colombian paper's story about inflation in Iran is not about Colombia.
        'keywords': ['coca', 'cocaina', 'cocaine', 'narcotrafico', 'glifosato', 'glyphosate', 'fumigacion', 'erradicacion', 'eradication', 'oleoducto', 'pipeline', 'ecopetrol', 'cafe', 'coffee',
                     'exportaciones', 'exports', 'banco de la republica', 'inflacion', 'deficit fiscal', 'illegal mining', 'mineria ilegal'],
        'tripwires': [
            ('coca_spraying', 2, _p(r"\b(?:aerial (?:spraying|fumigation)|glyphosate|glifosato|fumigacion(?:es)? aereas?|aspersion aerea)\b[^.]{0,50}\b(?:resum\w*|return\w*|starts?|begins?|approv\w*|reanuda\w*|regres\w*|vuelve\w*|autoriza\w*|inicia\w*)\b",
                                    r"\b(?:resum\w*|reanuda\w*|autoriza\w*|approv\w*)\b[^.]{0,40}\b(?:aerial spraying|glyphosate|glifosato|fumigacion(?:es)?|aspersion)\b")),
            ('pipeline_attack', 2, _p(r"\b(?:attack\w*|bomb\w*|blast|ataque\w*|atentado\w*|dinamita\w*|vola\w*|explosion)\b[^.]{0,40}\b(?:pipeline|oleoducto|cano limon|bicentenario|transandino)\b", r"\b(?:pipeline|oleoducto)\b[^.]{0,30}\b(?:attacked|bombed|blown up|atacado|dinamitado)\b")),
        ],
    },
    'civilians': {
        'name': 'Civilians: Displaced & Confined', 'flag': '🏥', 'icon': '🏚️', 'vector': 'humanitarian',
        'role': 'The UN counted 2.6 million people affected by the war from January to November 2026, up 62.5% on 2025',
        'baseline': 6,
        'keywords': ['desplazados', 'desplazamiento', 'desplazadas', 'displaced', 'displacement', 'confinados', 'confinamiento', 'confinamientos', 'confined', 'defensoria', 'defensoria del pueblo',
                     'ombudsman', 'ocha', 'acnur', 'unhcr', 'cicr', 'reclutamiento', 'recruitment', 'minas antipersonal', 'landmines', 'kidnapped', 'secuestro', 'secuestrados', 'secuestrado', 'humanitaria', 'humanitarian'],
        'tripwires': [
            ('mass_displacement', 2, _p(
                r"\b\d{1,3}(?:[.,]\d{3})?\b[^.]{0,30}\b(?:families|people|familias|personas)\b[^.]{0,30}\b(?:displaced|flee|fled|desplazad\w+|huyen|huyeron)\b", r"\b(?:desplazamiento (?:masivo|forzado)|mass displacement)\b")),
            ('confinement', 2, _p(r"\b(?:confinad\w+|confinamientos?|confined)\b[^.]{0,50}\b(?:comunidad\w*|personas|familias|indigenas?|people|communit\w+|families)\b", r"\b(?:comunidad\w*|personas|familias|people|families)\b[^.]{0,30}\b(?:confinad\w+|confined)\b")),
            ('school_hit', 2, _p(r"\b(?:attack\w*|bomb\w*|explosi\w+|drones?|ataque\w*|destru\w+|destroy\w*)\b[^.]{0,50}\b(?:school|hospital|clinic|ambulance|escuela|colegio|hospital|ambulancia|puesto de salud)\b")),
            ('kidnapping', 2, _p(r"\b(?:kidnap\w*|abduct\w*|secuestr\w+|retenid\w+)\b[^.]{0,60}\b(?:soldiers?|police|officers?|children|leader|soldados?|policias?|militares|subteniente|ninos?|menores|lider\w*|civiles)\b")),
        ],
    },
}

VECTORS = {
    'armed_groups': {'name': 'Armed Groups & Drones', 'plain': 'attacks by armed groups', 'actors': ['attacks', 'eln', 'farc_dissidents', 'clan_del_golfo']},
    'state': {'name': 'The Government\'s Offensive', 'plain': 'the government\'s offensive', 'actors': ['colombia_state']},
    'us': {'name': 'The US Role', 'plain': 'the US role in Colombia', 'actors': ['us_colombia']},
    'border': {'name': 'The Venezuela Border', 'plain': 'the Venezuela border', 'actors': ['venezuela_border']},
    'powers': {'name': 'China & Israel', 'plain': 'ties with China and Israel', 'actors': ['china_colombia', 'israel_colombia']},
    'economy': {'name': 'Coca, Oil & Trade', 'plain': 'coca, oil and trade', 'actors': ['coca_trade']},
    'humanitarian': {'name': 'Civilians', 'plain': 'displaced and confined civilians', 'actors': ['civilians']},
}

RED_LINES = [
    {'id': 'city', 'label': 'An armed group takes a city', 'tripwires': ['city_seized'],
     'why': 'The groups are strong in rural areas and on some roads. No report shows a group in control of a city today. This moves Colombia to L4.'},
    {'id': 'border', 'label': 'Colombian and Venezuelan forces fight each other', 'tripwires': ['border_clash'],
     'why': 'Both armies now move troops against the ELN on the same border. This moves Colombia to L4.'},
    {'id': 'us_against', 'label': 'The US strikes in Colombia without Bogotá\'s approval', 'tripwires': ['us_strike_against'],
     'why': 'With approval, a US strike is support. Without approval, it is an attack on Colombia, and it moves the country to L4.'},
    {'id': 'leader', 'label': 'An attack on a national leader', 'tripwires': ['leader_attack'],
     'why': 'On December 9, 2026, an armed drone flew toward the president\'s helicopter in Pasto. It missed him and killed two people in their home.'},
    {'id': 'mass', 'label': 'One attack kills five or more people', 'tripwires': ['mass_casualty'],
     'why': 'On December 13, 2026, gunmen killed 13 or 14 people in Padilla, Cauca, and a drone attack killed six soldiers in Ábrego.'},
]
GREEN_LINES = [
    {'id': 'ceasefire', 'label': 'A ceasefire or a peace deal', 'tripwires': ['ceasefire', 'eln_talks'],
     'why': 'The president refuses talks. A signed ceasefire, then 30 days with no mass-casualty attack, would bring Colombia down to L2.'},
    {'id': 'border_cooperation', 'label': 'Colombia and Venezuela work together at the border', 'tripwires': ['border_cooperation'],
     'why': 'Shared plans lower the risk that the two armies shoot at each other by mistake.'},
    {'id': 'us_trade', 'label': 'The US trade deal is signed', 'tripwires': ['us_trade_signed'],
     'why': 'The deal of December 16, 2026 is a framework. It cuts US tariffs only after both sides sign and approve it.'},
]

MEANINGS = {
    'attacks': {
        'plain': ('Armed groups in Colombia use small drones to drop explosives. The FIP research group counted 439 drone attacks from January 1 to December 14, 2026. '
                  'The army counted 282 and the UN aid office counted 287, because each source counts in its own way.'),
        'global': 'The conflict monitor ACLED counted 19 armed groups in Latin America that used drones in 2026, up from 5 in 2024.',
        'not_implied': 'One attack does not show that a group controls the area. Many attacks have no confirmed author.',
    },
    'groups': {
        'plain': ('About 29,000 people belong to armed groups, on the army\'s count of July 2026. The Clan del Golfo has about 10,300, the ELN about 7,200, '
                  'and the two largest FARC dissident factions about 7,500 together. The groups also fight each other for land and routes.'),
        'global': 'They tax or run the trade in cocaine and illegal gold that reaches the United States and Europe.',
        'not_implied': 'Attacks in the same week do not prove a joint plan. Military intelligence found no sign of an alliance between the ELN and the dissidents.',
    },
    'state': {
        'plain': ('President De la Espriella took office on August 7, 2026 and ended the peace talks. He bombs camps, offers rewards and sends more troops. '
                  'An air strike on a camp in Antioquia on December 10 killed 20 people whom the government calls fighters.'),
        'global': 'Other governments in the region watch whether force works where talks did not.',
        'not_implied': 'A strike on a camp is part of the war. It is not a sign that the war is ending.',
    },
    'us': {
        'plain': ('Washington trains, arms and informs Colombia\'s army. More than 300 US soldiers came for an exercise that ended on November 11, 2026. The defence minister '
                  'says that a US combat role needs a vote in the Senate, and no request was sent by December 10. No report shows a US strike in Colombia.'),
        'global': 'It shows how far the United States goes when the government asks for help. A strike that Bogotá approves is support. A strike that it does not approve is an attack.',
        'not_implied': 'Training and intelligence are not a combat role. A plan in the press is not a decision.',
    },
    'border': {
        'plain': ('The ELN uses both sides of the 2,200 km border. On October 30, 2026 drones hit an ELN camp in Apure, Venezuela. InSight Crime reported at least 19 dead. '
                  'Press reports say that the United States helped Venezuela, and one account says that US drones fired.'),
        'regional': 'Pressure on both sides leaves the fighters fewer places to stay. That can push them deeper into Colombia, or to Ecuador, Brazil or Nicaragua.',
        'not_implied': 'More troops at the border are not a clash between the two armies. Shots between them are.',
    },
    'china': {
        'plain': ('China sold Colombia 28.8% of its imports in January to September 2026, more than the United States with 22.6%. A Chinese group leads the US$5.75 billion Bogotá metro. '
                  'In November, China\'s embassy called Taiwan a "red line" after lawmakers went to Taipei.'),
        'global': 'Colombia joined China\'s Belt and Road plan in May 2025. The new government leans toward Washington, but it has not left the plan.',
        'not_implied': 'A visit to Taipei by lawmakers is not a change in Colombia\'s policy. A formal exit from the Belt and Road is.',
    },
    'israel': {
        'plain': ('Colombia and Israel restored ties in August 2026, two years after the last government cut them. Colombia opened an embassy in Jerusalem in October. '
                  'The defence ministries met in November and spoke about defence against drones.'),
        'global': 'The last government cut ties over the war in Gaza. This government recognized Israel\'s claim to the Golan Heights and opened an embassy in Jerusalem.',
        'not_implied': 'A meeting between ministries is not an arms deal. A signed contract is.',
    },
    'economy': {
        'plain': ('Colombia grew about 261,000 hectares of coca at the end of 2024, the highest UN count so far. Fuel and mining products brought in 43 cents of every export dollar in October 2026. '
                  'The United States bought about a third of all exports that month.'),
        'global': 'Colombia is the world\'s largest grower of coca, the plant behind cocaine. Its coffee, coal and oil also go to world markets.',
        'not_implied': 'A large drug seizure does not show that less coca grows. The yearly UN survey does.',
    },
    'civilians': {
        'plain': ('The UN aid office counted 36,200 people driven from home in mass events and 94,100 confined to their villages from January to November 2026. '
                  'The state ombudsman counted 31,208 and 95,497 for the same months.'),
        'regional': 'People who flee go first to nearby towns such as Ocaña and Cúcuta. Some cross into Venezuela or Ecuador.',
        'not_implied': 'These counts cover large events only. Families who leave alone are not in them.',
    },
}

TRIPWIRE_PLAIN = {
    'mass_casualty': ('an attack with many victims', 'kinetic'),
    'leader_attack': ('an attack on a national leader', 'kinetic'),
    'attack_wave': ('a wave of attacks', 'kinetic'),
    'city_seized': ('an armed group taking a city', 'kinetic'),
    'forces_killed': ('soldiers or police killed', 'kinetic'),
    'drone_attack': ('attacks with explosive drones', 'kinetic'),
    'fighters_move': ('ELN fighters or leaders on the move across a border', 'kinetic'),
    'armed_strike': ('an armed strike, when a group orders people to stay home', 'kinetic'),
    'eln_threat': ('a new threat from the ELN', 'kinetic'),
    'eln_talks': ('an offer of talks from the ELN', 'diplomatic'),
    'groups_clash': ('armed groups fighting each other', 'kinetic'),
    'commander_killed': ('a commander of an armed group killed', 'kinetic'),
    'clan_offensive': ('attacks or threats by the Clan del Golfo', 'kinetic'),
    'us_strike_ok': ('a US strike in Colombia that Bogotá approved', 'kinetic'),
    'us_strike_unclear': ('a US strike in Colombia, with no word yet on whether Bogotá approved it', 'kinetic'),
    'us_strike_against': ('a US strike in Colombia without Bogotá\'s approval', 'kinetic'),
    'army_strike': ('an army strike on an armed group', 'kinetic'),
    'emergency_powers': ('emergency powers for the government', 'governance'),
    'ceasefire': ('a ceasefire or a peace deal', 'diplomatic'),
    'us_forces_vote': ('a debate or a vote in Congress on US forces', 'governance'),
    'us_forces_arrive': ('US forces arriving in Colombia', 'kinetic'),
    'us_pressure': ('US pressure over drugs or sanctions', 'diplomatic'),
    'us_trade_signed': ('a signed trade deal with the United States', 'economic'),
    'border_clash': ('shots between Colombian and Venezuelan forces', 'kinetic'),
    'eln_hit_in_venezuela': ('a strike on the ELN inside Venezuela', 'kinetic'),
    'border_closed': ('a closed border with Venezuela', 'diplomatic'),
    'border_cooperation': ('Colombia and Venezuela working together', 'diplomatic'),
    'china_break': ('a break or a warning between China and Colombia', 'diplomatic'),
    'israel_defence': ('a defence deal with Israel', 'diplomatic'),
    'coca_spraying': ('aerial spraying of coca', 'governance'),
    'pipeline_attack': ('an attack on an oil pipeline', 'economic'),
    'mass_displacement': ('many people forced from home', 'humanitarian'),
    'confinement': ('communities confined by armed groups', 'humanitarian'),
    'school_hit': ('a school or a clinic hit', 'humanitarian'),
    'kidnapping': ('soldiers, leaders or civilians kidnapped', 'kinetic'),
}

TRIPWIRE_MEANING = {
    'mass_casualty': 'attacks', 'leader_attack': 'attacks', 'attack_wave': 'attacks', 'city_seized': 'groups', 'forces_killed': 'attacks', 'drone_attack': 'attacks',
    'fighters_move': 'border', 'armed_strike': 'groups', 'eln_threat': 'groups', 'eln_talks': 'groups', 'groups_clash': 'groups', 'commander_killed': 'state', 'clan_offensive': 'groups',
    'us_strike_ok': 'us', 'us_strike_unclear': 'us', 'us_strike_against': 'us', 'army_strike': 'state', 'emergency_powers': 'state', 'ceasefire': 'groups',
    'us_forces_vote': 'us', 'us_forces_arrive': 'us', 'us_pressure': 'us', 'us_trade_signed': 'us',
    'border_clash': 'border', 'eln_hit_in_venezuela': 'border', 'border_closed': 'border', 'border_cooperation': 'border',
    'china_break': 'china', 'israel_defence': 'israel', 'coca_spraying': 'economy', 'pipeline_attack': 'economy',
    'mass_displacement': 'civilians', 'confinement': 'civilians', 'school_hit': 'civilians', 'kidnapping': 'civilians',
}

SO_WHAT_RULES = [
    {'tripwires': ['us_strike_against'], 'weight': 8.0,
     'confirmed': 'The United States struck in Colombia without the approval of its government. Watch three things: an answer from Bogotá, the future of US training, and what the neighbors say.',
     'single': 'One outlet reports a US strike without Bogotá\'s approval. No second outlet confirms it yet.'},
    {'tripwires': ['border_clash'], 'weight': 7.8,
     'confirmed': 'Colombian and Venezuelan forces fought each other. Both armies hunt the ELN on this border, so a mistake can grow fast. Watch for a call between the two capitals.',
     'single': 'One outlet reports shots between Colombian and Venezuelan forces. No second outlet confirms it yet.'},
    {'tripwires': ['city_seized'], 'weight': 7.6,
     'confirmed': 'An armed group took a city. Until now the groups were strong in rural areas and on roads. Watch how fast the army takes it back.',
     'single': 'One outlet reports that an armed group took a city. No second outlet confirms it yet.'},
    {'tripwires': ['us_strike_ok'], 'weight': 7.2,
     'confirmed': 'The United States struck in Colombia with Bogotá\'s approval. Asifah reads that as support, not pressure. The violence still counts for Colombia. Watch where the surviving fighters go.'},
    {'tripwires': ['us_strike_unclear'], 'weight': 7.0,
     'confirmed': 'Two or more outlets report a US strike in Colombia. They do not say yet whether Bogotá approved it, and that is the fact that decides what it means.'},
    {'tripwires': ['leader_attack'], 'weight': 6.8,
     'confirmed': 'An attack was aimed at a national leader. Watch for more air strikes, and for more pressure to let foreign forces in.'},
    {'tripwires': ['mass_casualty'], 'weight': 6.6,
     'confirmed': 'One attack hurt or killed many people. In the days that follow, families leave the area and the army sends more troops.'},
    {'tripwires': ['fighters_move'], 'weight': 6.4,
     'confirmed': 'ELN fighters or leaders are on the move across a border. That is the question behind this war: a strike moves a group before it ends it.'},
    {'tripwires': ['us_forces_vote', 'us_forces_arrive'], 'weight': 6.0,
     'confirmed': 'The US role in Colombia is changing or in debate. The constitution gives the Senate a say on foreign troops, so watch for a formal request.'},
    {'tripwires': ['eln_hit_in_venezuela'], 'weight': 5.8,
     'confirmed': 'The ELN was hit inside Venezuela. Watch the Colombian side of the border next: Catatumbo, Arauca and Vichada.'},
    {'tripwires': ['army_strike', 'commander_killed'], 'weight': 5.4,
     'confirmed': 'The army hit an armed group. Watch for attacks on police posts and roads in answer. A Defence Ministry source told El Colombiano that many attacks answer army operations.'},
    {'tripwires': ['groups_clash', 'mass_displacement', 'confinement'], 'weight': 5.2,
     'confirmed': 'Civilians are caught between groups. In Catatumbo, the ELN and a FARC dissident front have fought since January 2025.'},
    {'tripwires': ['pipeline_attack'], 'weight': 4.8,
     'confirmed': 'An oil pipeline was attacked. Oil and coal pay for much of the state, and spills reach rivers that people drink from.'},
    {'tripwires': ['china_break'], 'weight': 4.6,
     'confirmed': 'China and Colombia are at odds. China is the largest supplier of Colombia\'s imports, so a real break would raise prices at home.'},
]
VECTOR_SO_WHAT = {
    'armed_groups': (3.8, 'There is more news than usual about armed groups. ' + MEANINGS['attacks']['not_implied']),
    'state': (3.6, 'There is more news than usual about the government\'s offensive. ' + MEANINGS['state']['not_implied']),
    'us': (3.5, 'There is more news than usual about the US role. ' + MEANINGS['us']['not_implied']),
    'border': (3.4, 'There is more news than usual about the Venezuela border. ' + MEANINGS['border']['not_implied']),
    'humanitarian': (3.0, 'There is more news than usual about civilians in the war. ' + MEANINGS['civilians']['not_implied']),
    'powers': (2.6, 'There is more news than usual about China or Israel. ' + MEANINGS['china']['not_implied']),
    'economy': (2.4, 'There is more news than usual about coca, oil or trade. ' + MEANINGS['economy']['not_implied']),
}
STANDING_SO_WHAT = [
    ('The question that few people ask: if the United States helps to strike the ELN on both sides of the border, where do the fighters go next? '
     'Commanders moved from Venezuela toward Catatumbo in January 2026. In December, Colombian media said that ELN leaders in Cuba may go to Nicaragua. Nobody has confirmed that.'),
    'Asifah does not make its own predictions. This tracker reads what open sources report about Colombia, to help inform geopolitical analysts.',
]


def _us_options(articles):
    """How the US line must read a strike (site owner, Dec 26 2026). A strike at sea or in
    Venezuela is taken out of this line, because it is not a strike in Colombia."""
    view = H.us_view(articles)
    fold = H.fold
    away = lambda a: bool(H._ELSEWHERE.search(fold(a.get('title') or '')) and any(rx.search(fold(a.get('title') or '')) for rx in H._US_HIT))
    out = {'articles': [a for a in articles if not away(a)], 'lines': {
        'support': 'US help for Colombia is in the news: training, intelligence, equipment or trade.',
        'pressure': 'The United States and Colombia are at odds this week.',
        'mixed': 'The United States helps Colombia\'s army, and it also presses Bogotá on drugs or trade.',
        'talks': 'Washington and Bogotá are talking.'}}
    if view == 'approved':
        out['alongside'] = True
        out['lines']['strikes'] = 'US strikes in Colombia are in the news, and the government in Bogotá approved them. That is support.'
    elif view == 'unclear':
        out['alongside'], out['lean'] = True, 'mixed'
        out['lines']['strikes'] = 'A US strike in Colombia is in the news. The reports do not say yet whether Bogotá approved it.'
    return out


CONFIG = {
    'unasked_question': UNASKED['colombia'], 'ripples': RIPPLES['colombia'], 'ripples_as_of': '2026-12-26',
    'slug': 'colombia', 'name': 'Colombia', 'flag': '🇨🇴', 'version': VERSION, 'facts_as_of': '2026-12-26',
    'source_class': 'absorber',
    'hold': H.state,
    'actors': ACTORS, 'vectors': VECTORS,
    'rss_feeds': {},
    'google_queries': [
        ('Colombia ELN', 'en-US', 'US'), ('Colombia drone attack', 'en-US', 'US'), ('Colombia De la Espriella', 'en-US', 'US'), ('Colombia US troops strikes', 'en-US', 'US'),
        ('Colombia Venezuela border', 'en-US', 'US'),
        ('ELN ataque', 'es-419', 'CO'), ('disidencias FARC ataque', 'es-419', 'CO'), ('ataque drones Ejército Colombia', 'es-419', 'CO'), ('Clan del Golfo', 'es-419', 'CO'),
        ('De la Espriella Estados Unidos tropas', 'es-419', 'CO'), ('Colombia Venezuela frontera ELN', 'es-419', 'CO'), ('Catatumbo desplazamiento', 'es-419', 'CO'),
        ('Colombia China', 'es-419', 'CO'), ('Colombia Israel', 'es-419', 'CO'), ('Colombia coca glifosato', 'es-419', 'CO'),
        ('site:reliefweb.int Colombia', 'en-US', 'US'),
    ],
    'gdelt_en': ['Colombia ELN', 'Colombia drone attack'],
    'gdelt_es': ['ELN Catatumbo', 'disidencias Cauca ataque'],
    'newsapi_queries': ['Colombia ELN', 'Colombia drone attack', 'Colombia De la Espriella United States'],
    'brave_queries': ['Colombia ELN news', 'Colombia drone attack soldiers', 'Colombia US military'],
    'scrub': ['british colombia', 'district of colombia'],
    'context_terms': ('colombia', 'colombian', 'colombians', 'colombiano', 'colombiana', 'colombianos', 'colombianas', 'bogota', 'medellin', 'catatumbo', 'cucuta', 'norte de santander',
                      'arauca', 'narino', 'cauca', 'tibu', 'el tarra', 'abrego', 'ocana', 'choco', 'putumayo', 'caqueta', 'buenaventura', 'tumaco', 'clan del golfo', 'de la espriella', 'mordisco',
                      'guainia', 'vichada', 'guaviare', 'segunda marquetalia', 'disidencias de las farc', 'saravena', 'jamundi', 'popayan', 'eln', 'defensoria del pueblo',
                      'antioquia', 'uraba', 'barranquilla', 'buenaventura', 'ecopetrol', 'cano limon', 'cafeteros'),
    'own_outlets': ('eltiempo.com', 'el tiempo', 'elespectador', 'el espectador', 'semana.com', 'elcolombiano', 'el colombiano', 'caracol', 'blu radio', 'bluradio', 'la fm', 'lafm.com', 'rcn',
                    'elheraldo.co', 'laopinion.co', 'cambiocolombia', 'lasillavacia', 'la silla vacia', 'colombiaone', 'colombia reports'),
    'foreign_markers': ('mexico', 'sheinbaum', 'argentina', 'milei', 'peru', 'chile', 'kast', 'brasil', 'lula', 'haiti', 'bukele', 'gaza', 'ucrania', 'champions', 'la liga', 'world cup', 'mundial'),
    'exclusions': {
        'eln_talks': _p(r"\breject\w*|\brechaza\w*|\bno (?:habra|hay)\b"),
        'emergency_powers': _p(r"\bel salvador\b|\becuador\b|\bhonduras\b|\bperu\b|\bterremoto\b|\bearthquake\b|\bsismo\b"),
        'us_pressure': _p(r"\blifts?\b|\blevanta\b|\bcuba\b|\biran\b|\bnicaragua\b"),
        'us_trade_signed': _p(r"\bwill\b|\bto be signed\b|\bnot (?:yet )?signed\b|\bsin firmar\b|\bfirmara\b|\bmexico\b|\becuador\b|\bargentina\b|\bframework\b"),
        'border_closed': _p(r"\becuador\b|\bpanama\b"),
        'forces_killed': _p(r"\bvenezuelan (?:soldiers?|troops|marines?|police)\b", r"\b(?:soldados?|militares|policias?) venezolanos?\b", r"\b20(?:0\d|1\d|2[0-5])\b|\bso far this year\b|\ben lo (?:que va|corrido)\b"),
    },
    'hold_l5_note': 'No rule here takes Colombia to L5. This tracker stops at L4, and the card above says what moves the level.',
    'red_lines': RED_LINES, 'green_lines': GREEN_LINES,
    'meanings': MEANINGS, 'tripwire_plain': TRIPWIRE_PLAIN, 'tripwire_meaning': TRIPWIRE_MEANING,
    'actor_meaning': {'attacks': 'attacks', 'eln': 'groups', 'farc_dissidents': 'groups', 'clan_del_golfo': 'groups', 'colombia_state': 'state', 'us_colombia': 'us',
                      'venezuela_border': 'border', 'china_colombia': 'china', 'israel_colombia': 'israel', 'coca_trade': 'economy', 'civilians': 'civilians'},
    'vector_pressure': {'armed_groups': 'kinetic', 'state': 'kinetic', 'us': 'diplomatic', 'border': 'kinetic', 'powers': 'diplomatic', 'economy': 'economic', 'humanitarian': 'humanitarian'},
    'so_what_rules': SO_WHAT_RULES, 'vector_so_what': VECTOR_SO_WHAT, 'standing_so_what': STANDING_SO_WHAT,
    'quiet_so_what': ('The news on Colombia is quiet in this scan. That does not mean that Colombia is calm: the army still fights armed groups with about 29,000 members, '
                      'and reporters cannot reach many of the areas.'),
    'background': MEANINGS['state']['plain'],
    'spokes': [
        ('us', 'us_colombia', 'hemispheric_partner',
         'Washington trains and informs Colombia\'s army. A US combat role needs the Senate. A strike that Bogotá approves is support. A strike that it does not approve is an attack.'),
        ('colombia_groups', 'attacks', 'home_base',
         'Colombia is the home of the ELN, the FARC dissidents and the Clan del Golfo, with about 29,000 members together. Pressure here moves fighters into the countries next door.'),
        ('china', 'china_colombia', 'bri_corridor',
         'China is Colombia\'s largest supplier and leads the Bogotá metro project. Bogotá leans toward Washington, but it has not left the Belt and Road.'),
        ('israel', 'israel_colombia', 'aligned_partner',
         'Colombia restored ties in August 2026 and opened an embassy in Jerusalem in October. Drone defence is the shared interest.'),
    ],
    'spoke_options': {
        'us': _us_options,
        'colombia_groups': {'hostile': True, 'lines': {
            'pressure': 'Attacks by armed groups, or strikes on them, are in the news in Colombia.',
            'mixed': 'Attacks are in the news in Colombia, and so is talk of a truce or a deal.',
            'support': 'News about Colombia\'s armed groups names money or weapons this week.',
            'talks': 'Talk of a truce with Colombia\'s armed groups is in the news.',
            'pullback': 'Reports say that armed groups gave up ground in Colombia.'}},
    },
    'neighbor_spokes': [
        ('colombia_groups', 'venezuela', 'sanctuary',
         'The ELN uses Venezuela as a rear base. On October 30, 2026, drones hit an ELN camp in Apure. If the fighters lose that base, Colombia and its other neighbors feel it.',
         {'hostile': True, 'lines': {
             'pressure': 'Strikes on Colombian armed groups, or attacks by them, are in the news in Venezuela.',
             'mixed': 'Colombian armed groups in Venezuela are in the news, with both fighting and talks.',
             'talks': 'Venezuela and Colombia are talking about the armed groups on their border.',
             'support': 'News about Colombian armed groups in Venezuela names money or weapons.',
             'pullback': 'Reports say that Colombian armed groups are leaving Venezuela.'}}),
    ],
    'hub_names': {'us': 'US', 'china': 'China', 'israel': 'Israel', 'colombia_groups': "Colombia's armed groups"},
}

tracker = CountryRhetoricTracker(CONFIG)


def scan_colombia_rhetoric(force=False):
    return tracker.scan(force=force)


def register_colombia_rhetoric_endpoints(app, force_gate=None, start_background=True):
    tracker.register(app, force_gate=force_gate, start_background=start_background, warmup_seconds=720)
