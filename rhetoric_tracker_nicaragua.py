"""
rhetoric_tracker_nicaragua.py -- Nicaragua Rhetoric & Pressure Tracker v1.0.0
Asifah Analytics -- WHA backend -- built January 1, 2027 (shared engine: wha_rhetoric_engine.py 1.6.0)

THE SO WHAT (why Nicaragua matters)
  Local:    Daniel Ortega, 81, was last seen in public on November 9, 2026. The law names
            Rosario Murillo, his wife and co-president. The army decides whether the law holds.
  Regional: Costa Rica and Honduras receive the people who flee. Exiles were attacked in Costa Rica.
  Global:   Washington struck Cuba on December 28, 2026, and took Venezuela's leader in January 2026.
            Nicaragua is the third government of that group. Russia and China both have a stake there.
  Unasked question: which comes first, a fight over who follows Ortega or pressure from
            Washington, and would one set off the other?

THE LEVEL: nicaragua_hold.py. It rests at L2.
THE SUCCESSION WATCH AND THE WORDS: nicaragua_watch.py. They set no level.

LINES
  Main:   the United States, Cuba, China, Costa Rica.
  Light:  Colombia, Russia, the OAS and the neighbors.
  Dark until an event: Honduras (crossings jump, the border closes, or the US uses its base
          there against Managua) and Venezuela (oil, money, troops or old allies move between
          Caracas and Managua again). Busy news alone never lights these two.
  Wheels: the United States, China and Russia. The others show on Nicaragua's own page.

STRIKE SIGNS run in test mode (live: False). The signs are read and shown. They set no level.

Honesty rules
  * Most news on the army and the family rests on unnamed sources in one or two outlets. Say so.
  * Most outlets are in exile. They are good, and they take a side.
  * The state's own outlets count as Managua's voice, never as an outlet that confirms.
  * Nicaragua's central bank stopped publishing the money sent home in April 2025. The numbers
    here are estimates.
  * Asifah does not make its own predictions. This tracker reads what open sources report, to
    help inform geopolitical analysts.

Facts as of January 1, 2027 (check again about February 14, 2027). The sources are named beside
each fact on the page.

COPYRIGHT (c) 2025-2027 Asifah Analytics. All rights reserved.
"""

import re

import hub_spokes
import nicaragua_hold as H
import nicaragua_watch as W
import strike_signs
import threat_pairs
import us_spokes
from wha_migration_watch import MIGRATION_TRIPWIRE_PLAIN, migration_actor, migration_read, migration_signal
from wha_rhetoric_engine import CountryRhetoricTracker
from wha_ripples import RIPPLES, UNASKED

VERSION = '1.0.0'
FACTS_AS_OF = '2027-01-01'

# ── Names for the shared readers ────────────────────────────────────────
# us_spokes.py, hub_spokes.py and threat_pairs.py are the same file on every server that has them.
# They have no row for Nicaragua yet, so this tracker adds its own when it loads. The shared files
# stay identical. When a row is added there, setdefault leaves that row in place.
_NAMES = r"\bnicaragu\w+|\bmanagua\b|\bdaniel ortega\b|\brosario murillo\b|\bortega[- ]murillo\b"


def _add_names():
    us_spokes.WORDS.setdefault('nicaragua', _NAMES)
    us_spokes._RX.setdefault('nicaragua', re.compile(us_spokes.WORDS['nicaragua'], re.I))
    hub_spokes._COUNTRY.setdefault('nicaragua', us_spokes._RX['nicaragua'])
    threat_pairs.TARGETS.setdefault('nicaragua', threat_pairs._t('nicaragua', 'Nicaragua', ['nicaragua', 'nicaraguan', 'managua', 'daniel ortega', 'rosario murillo']))
    threat_pairs.PAIRS.setdefault('nicaragua', [('united_states', None)])


_add_names()


def _p(*patterns):
    """Patterns for folded text: lower case, no accents."""
    return [re.compile(p) for p in patterns]


class _Rule:
    """A rule of nicaragua_hold.py as a trigger, read one sentence at a time. So a red line and the level
    never follow two different rules."""

    def __init__(self, *rules):
        self.rules = rules

    def search(self, text):
        for s in re.split(r"(?<=[a-z0-9\"')][.;!?])\s+", str(text or ''))[:4]:
            if any(rule(s[:400]) for rule in self.rules):
                return True
        return False


STRIKE_PROFILE = {
    'id': 'nicaragua', 'name': 'Nicaragua', 'actor': 'us', 'live': False,        # test mode: read and shown, no level
    'names': r"(?:\bnicaragu\w*|\bmanagua\b|никарагуа\w*|尼加拉瓜)",
    'people': "nicaraguan|nicaraguan's",
    'bases': r"(?:\bsoto cano\b|\bpalmerola\b|\bcomalapa\b|\bhoward field\b)",
    'ripple': {
        'local': 'In Nicaragua, the army must choose between its leaders and a deal.',
        'region': 'In the region, Honduras and Costa Rica would face US requests for bases and airspace.',
        'continent': 'In the Americas, Cuba would be alone, and Mexico, Brazil and Colombia would split.',
        'world': 'In the world, Russia and China would take a lesson for Ukraine and Taiwan.',
    },
    'searches': (),                                          # the tracker's own searches below cover it
}


def hold(articles, redis_get, redis_set, now=None):
    """The level, then the two reads that set no level. The engine hands these on as extras."""
    held = H.state(articles, redis_get, redis_set, now=now)
    for key, fn in (('succession', lambda: W.succession(articles, held['info'], redis_get, redis_set, now=now)),
                    ('words', lambda: W.words(articles, redis_get, redis_set, now=now)),
                    ('strike_signs', lambda: strike_signs.public(strike_signs.read(articles, STRIKE_PROFILE, now, skip=lambda a, o: H.is_state_media(a))))):
        try:
            redis_set('nicaragua:read:' + key, fn(), 13)
        except Exception as e:
            print('[Nicaragua Rhetoric] %s skipped: %s' % (key, str(e)[:100]))
    return held


def _stored(key):
    return lambda redis_get: redis_get('nicaragua:read:' + key) or {}


_YEARS = r"\banniversar\w*|\baniversario\b|\b(?:19\d\d|20[01]\d|202[0-5])\b"
_US_WORDS = ['estados unidos', 'eeuu', 'ee.uu.', 'ee. uu.', 'ee uu', 'united states', 'u.s.', 'us', 'washington', 'trump', 'rubio', 'pentagon', 'pentagono', 'casa blanca', 'white house', 'estadounidense', 'american',
             'southcom', 'comando sur', 'departamento de estado', 'state department']

_MOVING = ['migracion', 'migraciones', 'migratorio', 'migratoria', 'migratorios', 'migratorias', 'migrante', 'migrantes', 'emigrar', 'emigracion', 'emigrantes', 'inmigracion', 'inmigrante', 'inmigrantes',
           'migration', 'migrant', 'migrants', 'immigration', 'immigrant', 'immigrants', 'deportado', 'deportada', 'deportados', 'deportadas', 'deportacion', 'deportaciones', 'deportar', 'deporta', 'deportan',
           'deport', 'deports', 'deported', 'deporting', 'deportation', 'deportations', 'deportee', 'deportees', 'repatriados', 'repatriacion', 'repatriated', 'retornado', 'retornados', 'returnee', 'returnees',
           'remesa', 'remesas', 'remittance', 'remittances', 'tps', 'estatus de proteccion temporal', 'temporary protected status', 'parole', 'parole humanitario', 'humanitarian parole', 'asilo', 'asylum', 'solicitantes de asilo', 'refugio',
           'refugiado', 'refugiados', 'refugee', 'refugees', 'caravana', 'caravan', 'frontera', 'border']

ACTORS = {
    'rulers': {
        'name': 'Ortega, Murillo & the Government', 'flag': '🇳🇮', 'icon': '🏛️', 'vector': 'power',
        'role': 'Co-presidents Daniel Ortega and Rosario Murillo, their party, the assembly and the police',
        'baseline': 10,
        'keywords': ['daniel ortega', 'rosario murillo', 'ortega y murillo', 'ortega-murillo', 'ortega murillo', 'ortega and murillo', 'copresidenta', 'co-president', 'asamblea nacional', 'national assembly',
                     'frente sandinista', 'fsln', 'reforma constitucional', 'constitutional reform', 'dictadura'],
        'tripwires': [
            ('ortega_out', 2, [_Rule(lambda t: bool(H.handover(t)) and not H._RUMOR.search(H._clean(t)))]),
            ('government_falls', 4, [_Rule(H.fallen)]),
            ('crackdown_kills', 4, [_Rule(H.crackdown, H.dead)]),
            ('street_protests', 3, [_Rule(H.street)]),
            ('names_us', 2, [_Rule(lambda t: 'named' in W.kinds(t))]),
            ('second_vote', 2, _p(r"\b(?:asamblea|national assembly|diputados)\b[^.]{0,50}\b(?:aprueba\w*|aprobo|approves?|approved|ratifica\w*)\b[^.]{0,50}\bconstitu\w+\b",
                                  r"\b(?:aprueba\w*|aprobo|approves?|approved)\b[^.]{0,40}\b(?:segunda (?:legislatura|votacion)|second vote)\b")),
            ('seen_again', 1, [_Rule(W.seen)]),
        ],
    },
    'succession': {
        'name': 'Who Comes After Ortega: the Army & the Family', 'flag': '🎖️', 'icon': '🎖️', 'vector': 'power',
        'role': 'The army under General Julio César Avilés, former army chief Omar Halleslevens, and the couple\'s son Laureano Ortega',
        'baseline': 6,
        'keywords': ['ejercito de nicaragua', 'nicaraguan army', "nicaragua's army", 'ejercito', 'mandos militares', 'julio cesar aviles', 'general aviles', 'halleslevens', 'laureano', 'sucesion', 'succession', 'sucesor', 'sucesora',
                     'salud de ortega', "ortega's health", 'sin aparecer', 'ausencia de ortega'],
        'tripwires': [
            ('power_contested', 3, [_Rule(H.contested)]),
            ('commanders_arrested', 3, [_Rule(H.arrests)]),
            ('units_shoot', 4, [_Rule(H.shooting, H.civil)]),
            ('circle_moves', 2, [_Rule(W.moves)]),
        ],
    },
    'us_nicaragua': {
        'name': 'The United States', 'flag': '🇺🇸', 'icon': '🦅', 'vector': 'us',
        'role': 'The national emergency, tariffs, sanctions and visa bans, the trade agreement, and what US officials say about force',
        'baseline': 6, 'requires_home': True, 'requires_any': _US_WORDS,
        'keywords': ['estados unidos', 'eeuu', 'ee.uu.', 'ee. uu.', 'ee uu', 'united states', 'washington', 'trump', 'rubio', 'pentagon', 'pentagono', 'casa blanca', 'white house', 'southcom', 'comando sur', 'departamento de estado',
                     'state department', 'sanciones', 'sanctions', 'aranceles', 'tariffs', 'tariff', 'cafta', 'subsecretario'],
        'tripwires': [
            ('us_strike', 4, [_Rule(H.us_strike, H.ground)]),
            ('us_force_threat', 3, [_Rule(H.force)]),
            ('us_ends_trade', 3, [_Rule(H.trade)]),
            ('us_sanctions', 2, _p(r"\b(?:us|u\.s\.|united states|treasury|washington|trump|estados unidos|ee\.? ?uu\.?|eeuu|tesoro)\b[^.]{0,40}\b(?:sanctions|sanctioned|sanciona\w*|sanciono|impone\w* (?:nuevas )?sanciones|imposes (?:new )?sanctions|revokes? visas|revoca\w* (?:las )?visas)\b")),
            ('us_citizen_held', 2, _p(r"\b(?:us|american|u\.s\.|estadounidense)\b[^.]{0,25}\b(?:citizen|man|woman|tourist|pastor|ciudadan[oa]|turista)?\b[^.]{0,20}\b(?:detained|arrested|held|jailed|detenid[oa]|arrestad[oa]|encarcelad[oa])\b[^.]{0,25}\b(?:nicaragua|managua)\b")),
            ('us_lifts', 1, [_Rule(H.relief)]),
        ],
    },
    'cuba_nicaragua': {
        'name': 'Cuba', 'flag': '🇨🇺', 'icon': '🤝', 'vector': 'friends',
        'role': 'Managua\'s last close friend: shared advisers, the silence after the US strike of December 28, and the road that Cubans used to travel north',
        'baseline': 5, 'requires_home': True,
        'requires_any': ['cuba', 'cubano', 'cubana', 'cubanos', 'cuban', 'cubans', 'havana', 'la habana', 'diaz-canel'],
        'keywords': ['cuba', 'cubano', 'cubana', 'cubanos', 'cuban', 'cubans', 'havana', 'la habana', 'diaz-canel'],
        'tripwires': [
            ('cuba_shelter', 2, _p(r"\b(?:cuban (?:officials|generals|leaders|officers)|(?:funcionarios|generales|dirigentes|militares) cubanos|diaz-canel|raul castro|eln leaders|lideres del eln|jefes del eln)\b[^.]{0,40}\b(?:arrive|arrived|flee|fled|move|moved|land|landed|refuge|asylum|llega\w*|llegaron|huye\w*|huyeron|aterriza\w*|refugi\w*|asilo|se trasladan)\b[^.]{0,40}\b(?:nicaragua|managua)\b")),
            ('cubans_cross', 2, _p(r"\b(?:cubans|cubanos|cuban migrants|migrantes cubanos)\b[^.]{0,50}\b(?:arrive|arriving|flights?|pour|stream|llegan|vuelos?|cruzan|entran)\b[^.]{0,40}\b(?:nicaragua|managua)\b")),
        ],
    },
    'china_nicaragua': {
        'name': 'China', 'flag': '🇨🇳', 'icon': '🐉', 'vector': 'powers',
        'role': 'Mining concessions, loans, the Punta Huete airport works, and five years of ties since Managua left Taiwan in December 2021',
        'baseline': 4, 'requires_home': True,
        'requires_any': ['china', 'chino', 'china', 'chinos', 'chinas', 'chinese', 'beijing', 'pekin', 'xi jinping'],
        'keywords': ['china', 'chino', 'chinos', 'chinas', 'chinese', 'beijing', 'pekin', 'xi jinping', 'punta huete', 'huawei', 'taiwan'],
        'tripwires': [
            ('china_forces', 3, [_Rule(lambda t: H.bases(t) and bool(re.search(r"\bchin\w*|\bbeijing\b|\bpekin\b", H._clean(t))))]),
            ('china_deal', 2, _p(r"\b(?:china|chinese|chin[oa]s?|beijing|pekin)\b[^.]{0,50}\b(?:signs?|signed|loan|lends|financ\w+|firma\w*|prestamo|presta|(?:nueva|otra|new) concesion(?:es)?|otorga\w*)\b[^.]{0,50}\b(?:nicaragua|managua)\b", r"\bnicaragua\b[^.]{0,50}\b(?:signs?|signed|firma\w*|otorga\w*|entrega\w*|(?:nueva|otra|new) concesion(?:es)?|prestamo|loan)\b[^.]{0,50}\b(?:china|chinese|chin[oa]s?)\b")),
            ('canal_step', 2, _p(r"\b(?:canal interoceanico|interoceanic canal|nicaragua canal|canal de nicaragua)\b[^.]{0,50}\b(?:signs?|signed|contract|firma\w*|contrato|financ\w+|construction starts|inicia)\b")),
        ],
    },
    'costa_rica': {
        'name': 'Costa Rica: Exiles, Gold & the Border', 'flag': '🇨🇷', 'icon': '🛂', 'vector': 'neighbors',
        'role': 'Shelter for most exiles, attacks on them, the gold mine at Crucitas and the San Juan border',
        'baseline': 6, 'requires_home': True,
        'requires_any': ['costa rica', 'costarricense', 'costarricenses', 'costa rican', 'costa ricans', 'tico', 'ticos', 'san jose', 'crucitas'],
        'keywords': ['costa rica', 'costarricense', 'costarricenses', 'costa rican', 'costa ricans', 'crucitas', 'rio san juan', 'san juan river'],
        'tripwires': [
            ('exile_attack_tied', 3, [_Rule(H.exile)]),
            ('border_clash', 4, [_Rule(H.border)]),
            ('exile_attacked', 2, _p(r"\b(?:exile|exiliad[oa]|refugiad[oa]|opositor[a]?|opponent|critic|dissident)\b[^.]{0,50}\b(?:shot|killed|murdered|attacked|baleado|asesinado|asesinan|atacado|herido|atentado)\b[^.]{0,40}\bcosta rica\b",
                                     r"\b(?:shot|killed|murdered|attack|asesinan|balean|atentado|ataque)\b[^.]{0,50}\b(?:exile|exiliad[oa]|refugiad[oa]|opositor[a]?)\b[^.]{0,50}\bcosta rica\b")),
        ],
    },
    'colombia_nicaragua': {
        'name': 'Colombia & the Sea Border', 'flag': '🇨🇴', 'icon': '🌊', 'vector': 'neighbors',
        'role': 'Colombia broke relations on December 14, 2026. The two share a disputed sea border off San Andrés',
        'baseline': 3, 'requires_home': True,
        'requires_any': ['colombia', 'colombiano', 'colombiana', 'colombian', 'bogota', 'san andres', 'de la espriella'],
        'keywords': ['colombia', 'colombiano', 'colombiana', 'colombian', 'bogota', 'san andres', 'de la espriella'],
        'tripwires': [
            ('sea_incident', 2, _p(r"\b(?:boat|vessel|fishermen|patrol|lancha|barco|pescadores|patrulla|buque|fragata)\b[^.]{0,50}\b(?:seized|detained|intercept\w*|warning shots|retenid\w+|intercept\w+|captura\w*|expuls\w+)\b[^.]{0,60}\b(?:san andres|nicaragua\w*|colombia\w*)\b")),
            ('ties_back', 1, _p(r"\bcolombia\b[^.]{0,40}\b(?:restores?|resumes?|restablece\w*|reanuda\w*)\b[^.]{0,30}\b(?:ties|relations|relaciones)\b[^.]{0,30}\bnicaragua\b")),
        ],
    },
    'russia_nicaragua': {
        'name': 'Russia', 'flag': '🇷🇺', 'icon': '🐻', 'vector': 'powers',
        'role': 'Military advisers that Moscow admits, a police training center in Managua, and a troop permit that the assembly renews',
        'baseline': 3, 'requires_home': True,
        'requires_any': ['rusia', 'russia', 'ruso', 'rusa', 'rusos', 'rusas', 'russian', 'russians', 'moscu', 'moscow', 'kremlin', 'putin'],
        'keywords': ['rusia', 'russia', 'ruso', 'rusa', 'rusos', 'rusas', 'russian', 'russians', 'moscu', 'moscow', 'kremlin', 'putin'],
        'tripwires': [
            ('russia_forces', 3, [_Rule(lambda t: H.bases(t) and not re.search(r"\bchin\w*|\bbeijing\b|\bpekin\b", H._clean(t)))]),
            ('russia_deal', 2, _p(r"\b(?:russia|russian|rusia|rus[oa]s?|moscow|moscu)\b[^.]{0,50}\b(?:signs?|signed|firma\w*|acuerdo militar|military (?:agreement|pact|deal))\b[^.]{0,50}\b(?:nicaragua|managua)\b", r"\bnicaragua\b[^.]{0,50}\b(?:signs?|signed|firma\w*)\b[^.]{0,50}\b(?:russia|rusia|moscu|moscow)\b")),
        ],
    },
    'oas_neighbors': {
        'name': 'The OAS & the Neighbors', 'flag': '🌎', 'icon': '⚖️', 'vector': 'neighbors',
        'role': 'The OAS foreign ministers\' group that reports on January 15, 2027, and states that cut or lower their ties',
        'baseline': 3,
        'keywords': ['oea', 'oas', 'organization of american states', 'organizacion de estados americanos', 'sica', 'embajador', 'ambassador', 'embajada', 'embassy', 'relaciones diplomaticas', 'diplomatic relations', 'republica dominicana',
                     'dominican republic', 'panama', 'guatemala', 'corte internacional'],
        'tripwires': [
            ('oas_step', 2, _p(r"\b(?:oea|oas|organization of american states)\b[^.]{0,60}\b(?:approves?|approved|adopts?|adopted|votes?|voted|aprueba\w*|aprobo|adopta\w*|vota\w*|suspende\w*|invoca\w*)\b[^.]{0,60}\bnicaragua\b", r"\b(?:oea|oas)\b[^.]{0,40}\bnicaragua\b[^.]{0,60}\b(?:resolution|resolucion|sanctions|sanciones)\b[^.]{0,30}\b(?:approved|adopted|aprobada|aprueba)\b")),
            ('ties_cut', 2, _p(r"\b(?:cuts?|breaks?|severs?|broke|closes?|closed|recalls?|recalled|rompe\w*|rompio|cierra|cerro|retira)\b[^.]{0,30}\b(?:ties|relations|embassy|ambassador|relaciones|embajada|embajador\w*)\b[^.]{0,40}\bnicaragua\b")),
        ],
    },
    'honduras_nicaragua': {
        'name': 'Honduras', 'flag': '🇭🇳', 'icon': '🛤️', 'vector': 'neighbors', 'dark_until_event': True,
        'role': 'The road out to the north. This line lights when crossings jump, the border closes, or the US uses its base there against Managua',
        'quiet_line': 'Honduras: quiet. This line lights when crossings jump, the border closes, or the United States uses its base there against Managua.',
        'baseline': 3, 'requires_home': True,
        'requires_any': ['honduras', 'hondureno', 'hondurena', 'hondurenos', 'honduran', 'hondurans', 'tegucigalpa', 'soto cano', 'palmerola', 'choluteca', 'el paraiso'],
        'keywords': ['honduras', 'hondureno', 'hondurena', 'hondurenos', 'honduran', 'hondurans', 'tegucigalpa', 'soto cano', 'palmerola', 'choluteca'],
        'tripwires': [
            ('honduras_crossings', 2, _p(r"\b(?:surge|jump\w*|record|spike\w*|soar\w*|wave|doubles?|triples?|se disparan?|dispara\w*|aumento|repunte|oleada|ola|se duplica\w*|se triplica\w*|miles|thousands)\b[^.]{0,70}\b(?:migrants?|nicaraguans|refugees|crossings|migrantes|nicaraguenses|refugiados|cruces|ingresos)\b[^.]{0,60}\bhonduras\b",
                                         r"\bhonduras\b[^.]{0,60}\b(?:surge|jump\w*|record|spike\w*|wave|se dispara\w*|repunte|oleada|aumento)\b[^.]{0,60}\b(?:migrants?|nicaraguans|crossings|migrantes|nicaraguenses|cruces)\b[^.]{0,50}\b(?:from nicaragua|desde nicaragua|nicaragua\w*)\b") + [_Rule(lambda t: H.flight(t) and 'hondur' in H._clean(t))]),
            ('honduras_border', 2, _p(r"\b(?:honduras|nicaragua)\b[^.]{0,40}\b(?:closes?|closed|shuts?|seals?|reopens?|militariz\w+|cierra\w*|cerro|cerraron|sella\w*|reabre)\b[^.]{0,30}\b(?:border|crossings?|frontera|fronteriz\w+|pasos?)\b[^.]{0,40}\b(?:honduras|nicaragua)\b",
                                      r"\b(?:cierre|closure|closing) (?:de la |del |of (?:the )?)?(?:frontera|border|paso)\b[^.]{0,40}\b(?:honduras|nicaragua)\b[^.]{0,20}\b(?:honduras|nicaragua)\b")),
            ('honduras_base', 2, _p(r"\b(?:soto cano|palmerola|base in honduras|base en honduras)\b[^.]{0,70}\b(?:nicaragua|managua)\b", r"\b(?:nicaragua|managua)\b[^.]{0,70}\b(?:soto cano|palmerola)\b")),
        ],
    },
    'venezuela_nicaragua': {
        'name': 'Venezuela', 'flag': '🇻🇪', 'icon': '🛢️', 'vector': 'friends', 'dark_until_event': True,
        'role': 'The ally that Managua lost in January 2026. This line wakes when oil, money, troops or old allies move between Caracas and Managua again',
        'quiet_line': 'Venezuela: quiet. This line wakes when oil, money, troops or old allies move between Caracas and Managua again.',
        'baseline': 3, 'requires_home': True,
        'requires_any': ['venezuela', 'venezolano', 'venezolana', 'venezolanos', 'venezuelan', 'venezuelans', 'caracas', 'maduro', 'delcy rodriguez', 'pdvsa', 'chavista', 'chavistas', 'diosdado cabello'],
        'keywords': ['venezuela', 'venezolano', 'venezolana', 'venezuelan', 'caracas', 'maduro', 'delcy rodriguez', 'pdvsa', 'chavista', 'chavistas'],
        'tripwires': [
            ('venezuela_oil', 2, _p(r"\b(?:venezuela\w*|venezolan\w*|caracas|pdvsa)\b[^.]{0,50}\b(?:oil|fuel|crude|diesel|shipment|cargo|loan|credit|money|petroleo|combustible|crudo|cargamento|prestamo|credito|dinero|fondos)\b[^.]{0,40}\b(?:to|for|reaches|arrives? in|a|para|hacia|llega a)\b[^.]{0,15}\b(?:nicaragua|managua)\b",
                                    r"\b(?:nicaragua|managua)\b[^.]{0,30}\b(?:receives?|gets|recibe\w*|recibio)\b[^.]{0,40}\b(?:venezuelan?|venezolan\w*)\b[^.]{0,30}\b(?:oil|fuel|crude|petroleo|combustible|crudo|money|dinero)\b")),
            ('venezuela_people', 2, _p(r"\b(?:chavista|venezuelan|venezolan\w+|former maduro|exmilitares|ex-?ministr\w*)\b[^.]{0,40}\b(?:officials?|officers?|generals?|troops|ministers?|allies|leaders?|funcionarios?|militares|generales|tropas|ministr\w+|aliados|dirigentes|lideres)\b[^.]{0,50}\b(?:flee|fled|arrive|arrived|asylum|refuge|land|move|huye\w*|huyeron|llega\w*|llegaron|asilo|refugi\w*|se instala\w*)\b[^.]{0,40}\b(?:nicaragua|managua)\b",
                                       r"\bnicaragua\b[^.]{0,30}\b(?:grants?|gives|shelters?|otorga|concede|da|acoge)\b[^.]{0,20}\b(?:asylum|refuge|asilo|refugio)\b[^.]{0,40}\b(?:chavista\w*|maduro|venezuelan|venezolan\w+)\b")),
            ('venezuela_deal', 2, _p(r"\b(?:venezuela|caracas|delcy rodriguez)\b[^.]{0,40}\b(?:and|y|con|with)\b[^.]{0,10}\b(?:nicaragua|managua)\b[^.]{0,40}\b(?:sign|signed|revive\w*|resume\w*|firman|firmaron|reactivan|retoman|relanzan)\b")),
        ],
    },
    'prisoners_exiles': {
        'name': 'Prisoners, the Church & the Press', 'flag': '⛓️', 'icon': '🕊️', 'vector': 'rights',
        'role': 'Political prisoners, people stripped of citizenship, priests who were expelled, and outlets that work from exile',
        'baseline': 7,
        'keywords': ['preso politico', 'presos politicos', 'political prisoner', 'political prisoners', 'presa politica', 'exilio', 'exiliados', 'exile', 'exiles', 'opositor', 'opositores', 'opposition', 'iglesia', 'church', 'sacerdote',
                     'priest', 'obispo', 'bishop', 'periodista', 'periodistas', 'journalist', 'derechos humanos', 'human rights', 'nacionalidad', 'apatridas', 'stateless', 'tortura', 'torture', 'detencion arbitraria'],
        'tripwires': [
            ('prisoners_all_free', 1, [_Rule(H.freed)]),
            ('prisoners_freed', 1, _p(r"\b(?:free[sd]?|releas(?:es|ed)|libera\w*|libero|excarcela\w*|excarcelo)\b[^.]{0,40}\b(?:political prisoners|presos? politic[oa]s?|prisoners)\b")),
            ('death_in_custody', 2, _p(r"\b(?:political prisoner|preso politico|opositor[a]?|opponent|indigenous leader|lider indigena|reo politico)\b[^.]{0,40}\b(?:dies|died|death|muere|murio|fallece|fallecio)\b[^.]{0,40}\b(?:custody|prison|jail|prision|carcel|custodia|bajo custodia)\b")),
            ('new_arrests', 2, _p(r"\b(?:wave of arrests|mass arrests|ola de (?:arrestos|detenciones)|detenciones masivas|redadas? contra opositores|dozens arrested|decenas de detenidos)\b")),
        ],
    },
    'caribbean_coast': {
        'name': 'The Caribbean Coast & Indigenous Land', 'flag': '🌴', 'icon': '🛶', 'vector': 'rights',
        'role': 'Miskito and Mayangna communities, armed settlers, gold mines, and missing people close to Brooklyn Rivera, who died in custody on May 30, 2026',
        'baseline': 3,
        'keywords': ['miskito', 'miskitu', 'mayangna', 'indigenas', 'indigenous', 'comunidades indigenas', 'caribe norte', 'costa caribe', 'caribbean coast', 'brooklyn rivera', 'yatama', 'colonos', 'settlers', 'bosawas', 'bilwi',
                     'puerto cabezas', 'bluefields'],
        'requires_any': ['miskito', 'miskitu', 'mayangna', 'indigena', 'indigenas', 'indigenous', 'caribe norte', 'costa caribe', 'caribbean coast', 'brooklyn rivera', 'yatama', 'bosawas', 'bilwi', 'puerto cabezas', 'bluefields'],
        'tripwires': [
            ('coast_killings', 2, _p(r"\b(?:indigenous|miskitos?|mayangnas?|indigenas?|comunitarios)\b[^.]{0,50}\b(?:killed|murdered|massacre|asesinad\w+|muert\w+|masacre)\b", r"\b(?:kill\w*|massacre|asesinan|masacre|matan)\b[^.]{0,50}\b(?:indigenous|miskitos?|mayangnas?|indigenas?|comunitarios)\b")),
        ],
    },
    'migration': dict(migration_actor('nicaragua', 'Nicaragua', flag='🧳', demonyms=['nicaraguenses', 'nicaraguans'],
                                 extra_keywords=['refugiados', 'refugees', 'visa', 'visas', 'parole', 'vuelos charter', 'charter flights', 'diaspora'], baseline=6),
                      role='People who leave, people who are sent back, people who pass through Managua, and the money that families send home',
                      # Jan 1 2027: the shared gate lists word stems ('migra', 'deport'), but the engine matches whole words,
                      # so stories on deportations and remittances never counted. This list spells the words out.
                      requires_any=_MOVING),
    'economy': {
        'name': 'Gold, Trade & Money', 'flag': '🪙', 'icon': '🏦', 'vector': 'economy',
        'role': 'Gold, coffee, beef and clothing exports, most of them to the United States, and Chinese mining concessions',
        'baseline': 4,
        'keywords': ['oro', 'gold', 'mineria', 'mining', 'mina', 'mine', 'cafe', 'coffee', 'carne', 'beef', 'exportaciones', 'exports', 'zona franca', 'free zone', 'banco central', 'central bank', 'inversion', 'investment', 'aranceles',
                     'tariffs', 'combustible', 'economia', 'economy'],
        'tripwires': [
            ('gold_sanctions', 2, _p(r"\b(?:sanction\w*|sanciona\w*|sanciones|bans?|prohibe\w*|arancel\w*|tariffs?)\b[^.]{0,40}\b(?:nicaraguan gold|gold (?:from|sector|exports|mining)|oro (?:de nicaragua|nicaraguense)|sector (?:del oro|aurifero|minero))\b")),
        ],
    },
}

VECTORS = {
    'power': {'name': 'Power at Home', 'plain': 'who rules Nicaragua', 'actors': ['rulers', 'succession']},
    'us': {'name': 'The United States', 'plain': 'pressure from the United States', 'actors': ['us_nicaragua']},
    'friends': {'name': 'Old Friends: Cuba & Venezuela', 'plain': 'Cuba and the old alliance', 'actors': ['cuba_nicaragua', 'venezuela_nicaragua']},
    'powers': {'name': 'China & Russia', 'plain': 'China and Russia', 'actors': ['china_nicaragua', 'russia_nicaragua']},
    'neighbors': {'name': 'The Neighbors', 'plain': 'the neighbors and the borders', 'actors': ['costa_rica', 'colombia_nicaragua', 'oas_neighbors', 'honduras_nicaragua']},
    'rights': {'name': 'Prisoners, Church & the Coast', 'plain': 'prisoners, the church and the Caribbean coast', 'actors': ['prisoners_exiles', 'caribbean_coast']},
    'migration': {'name': 'Migration & Money from Abroad', 'plain': 'migration and money from abroad', 'actors': ['migration']},
    'economy': {'name': 'Gold & Trade', 'plain': 'gold and trade', 'actors': ['economy']},
}

RED_LINES = [
    {'id': 'us_strike', 'label': 'A US strike, raid or seizure on Nicaraguan soil', 'tripwires': ['us_strike'], 'hold': ('strike', 'ground'),
     'why': 'It would be the third US attack on a government in the Americas in about a year, after Venezuela and Cuba.'},
    {'id': 'us_force', 'label': 'A US official threatens force there by name', 'tripwires': ['us_force_threat'], 'hold': ('force',),
     'why': 'On October 2, 2026 a US official said "all options" are on the table. No such threat that names Nicaragua was found in December.'},
    {'id': 'contested', 'label': 'It is contested who rules after Ortega', 'tripwires': ['power_contested', 'commanders_arrested'], 'hold': ('contested', 'arrests'),
     'why': 'The law names Murillo. She controls the police, and the army is the one force that can refuse.'},
    {'id': 'shooting', 'label': 'Armed units shoot at each other, or a coup', 'tripwires': ['units_shoot', 'government_falls'], 'hold': ('shooting', 'civil', 'fallen'),
     'why': 'A split between the army and the police would send people to Costa Rica and Honduras, and stop exports.'},
    {'id': 'crackdown', 'label': 'A crackdown that kills 10 or more people', 'tripwires': ['crackdown_kills'], 'hold': ('crackdown', 'dead'),
     'why': 'In 2018 a crackdown killed more than 300 people. That year drove out the largest group of exiles.'},
    {'id': 'street', 'label': 'Protests in several towns', 'tripwires': ['street_protests'], 'hold': ('street',),
     'why': 'Open protest almost ended after 2018, because the police arrest people at the first sign. Several towns at once would be new.'},
    {'id': 'neighbors', 'label': 'A deadly clash with a neighbor, or 10,000 people flee in a week', 'tripwires': ['border_clash'], 'hold': ('border', 'flight'),
     'why': 'Costa Rica has no army. Armed miners and patrols already meet near Crucitas.'},
    {'id': 'foreign_forces', 'label': 'Russian or Chinese combat forces arrive to stay', 'tripwires': ['russia_forces', 'china_forces'], 'hold': ('bases',),
     'why': 'It would give Washington its main argument for force.'},
    {'id': 'exile', 'label': 'A court or a police force ties an attack on exiles to Managua', 'tripwires': ['exile_attack_tied'], 'hold': ('exile',),
     'why': 'Human Rights Watch counts at least six armed attacks on exiles in Costa Rica since 2021. Nobody is charged with ordering them.'},
    {'id': 'trade', 'label': 'The US ends the trade agreement for Nicaragua', 'tripwires': ['us_ends_trade'], 'hold': ('trade',),
     'why': 'About half of exports go to the United States. Clothing plants would move.'},
]
GREEN_LINES = [
    {'id': 'prisoners', 'label': 'All political prisoners are free', 'tripwires': ['prisoners_all_free'],
     'why': 'It is the first thing that Washington asks for, and it is half of the road to L1.'},
    {'id': 'some_prisoners', 'label': 'Some political prisoners are free', 'tripwires': ['prisoners_freed'],
     'why': 'In January 2026, after the US took Maduro, Managua freed at least 24 prisoners.'},
    {'id': 'us_lifts', 'label': 'The US lifts its tariffs or its emergency', 'tripwires': ['us_lifts'],
     'why': 'It is the other half of the road to L1.'},
    {'id': 'seen', 'label': 'Ortega appears in public', 'tripwires': ['seen_again'],
     'why': 'It would stop the count of days, and it would slow the fight over who comes next.'},
    {'id': 'colombia', 'label': 'Colombia restores relations', 'tripwires': ['ties_back'],
     'why': 'It would lower the risk at sea near San Andr\u00e9s.'},
]

MEANINGS = {
    'power': {
        'plain': ('Daniel Ortega, 81, and Rosario Murillo rule together as co-presidents. Ortega was last seen in public on November 9, 2026. If one of the two is gone for good, the other finishes the term with no vote. '
                  'In July 2026 Ortega said that there will be no more elections.'),
        'global': 'The open question is not the law. It is whether the army accepts Murillo.',
        'not_implied': 'Rumors that Ortega is dying are common. Nobody has confirmed one. Only an official word or two major news agencies count here.',
    },
    'succession': {
        'plain': ('The law names Murillo, and she controls the police. The army is the one force that can refuse. Press reports with unnamed sources say that army leaders prefer Omar Halleslevens, a former army chief, to the couple\'s son Laureano.'),
        'global': 'A split between army and police is the danger, because no vote is planned that could settle it.',
        'not_implied': 'A post that moves from one general to another is a move inside the circle. It is not a coup.',
    },
    'us': {
        'plain': ('Washington renewed its national emergency on Nicaragua in November 2026. Goods outside the trade agreement pay extra tariffs, and another 10% started on January 1, 2027. Gold and coffee are exempt.'),
        'global': 'US forces took Venezuela\'s leader in January 2026 and struck Cuba in December 2026. Nicaragua is the third government of that group.',
        'not_implied': 'A demand to free prisoners is not a threat of force. Officials who speak of "options" are one step closer.',
    },
    'cuba': {
        'plain': ('Cuba is Managua\'s last close friend. When the United States struck Cuba on December 28, 2026, Managua said nothing that day. Its text of December 29 blamed "offensive and aggressive powers" and named nobody. On December 31 US intelligence chiefs wrote to Congress that the two "almost certainly" widened their security ties in 2026, drones included. That is a US claim.'),
        'global': 'If Cuba\'s government falls, Managua loses its model, its advisers and its company. Washington gave drones in Cuba as a reason for its strike there, so the same claim about Nicaragua matters.',
        'not_implied': 'A message of support is not help. A US report about drones is not a threat of force.',
    },
    'venezuela': {
        'plain': 'Venezuela paid for much of Ortega\'s rule with cheap oil. That ended, and since January 2026 Caracas works with Washington.',
        'global': 'If oil, money or old allies move between the two again, the old alliance is alive under new names.',
        'not_implied': 'A story that names both countries is not a tie. Only a movement counts here.',
    },
    'china': {
        'plain': ('Managua left Taiwan for China in December 2021. Chinese firms hold about 80 mining concessions on about 11% of the land, and a Chinese company builds the airport at Punta Huete.'),
        'global': 'A US congresswoman says that Chinese or Russian bombers could use the runway. Nicaragua\'s La Prensa found no public evidence of a base deal.',
        'not_implied': 'A runway is not a base. A signed military deal, aircraft or missiles would be.',
    },
    'russia': {
        'plain': ('Russia admits that it has military advisers in Nicaragua. The assembly renews a permit for foreign troops twice a year. For January to June 2027 it keeps Russia and China and drops Cuba and Venezuela, one outlet reports.'),
        'global': 'US officials call it a Russian base of operations in the hemisphere.',
        'not_implied': 'A permit is paper. Aircraft or ships that stay are the signal.',
    },
    'costa_rica': {
        'plain': ('Most Nicaraguan exiles live in Costa Rica. It got 23,044 new asylum requests from Nicaraguans in 2025 and recognized 902 as refugees. Human Rights Watch counts at least six armed attacks on exiles there since 2021.'),
        'regional': 'Costa Rica has no army. A dispute over illegal gold mining at Crucitas, on the border, adds armed men.',
        'not_implied': 'An attack is not proof that Managua ordered it. A court or a police force that says so is.',
    },
    'colombia': {
        'plain': 'Colombia broke relations with Nicaragua on December 14, 2026. The World Court gave Nicaragua a large part of the sea off San Andr\u00e9s, and Bogot\u00e1 never accepted it in full.',
        'regional': 'With no embassies, a small incident at sea is harder to calm.',
        'not_implied': 'Both sides speak hard. So far no patrol boats have clashed.',
    },
    'oas': {
        'plain': 'A group of foreign ministers of the OAS reports on Nicaragua on January 15, 2027. Nicaragua left the organization in 2023.',
        'regional': 'The report can give a legal cover for pressure, or a road to talks.',
        'not_implied': 'A resolution is words. It matters when governments act on it.',
    },
    'honduras': {
        'plain': 'About 1.14 million people entered Honduras from Nicaragua without papers in 2022 to 2025. In 2026 it was 7,266 by mid-September, after Managua asked 128 nationalities for visas again.',
        'regional': 'Honduras is the road north, and it hosts the main US air base in Central America, Soto Cano.',
        'not_implied': 'Ordinary border news does not light this line.',
    },
    'rights': {
        'plain': ('One monitor listed 72 political prisoners in October 2026, and an opposition editor counts more than 100. Priests were expelled, and most free newsrooms work from abroad.'),
        'global': 'The prisoners are the first thing that Washington names.',
        'not_implied': 'One release is not a change of course. Managua has freed prisoners before and arrested others.',
    },
    'coast': {
        'plain': ('Miskito leader Brooklyn Rivera died in custody on May 30, 2026. Eight people close to him are reported missing. Armed settlers and gold mines press on Indigenous land in the north-east.'),
        'regional': 'People from the coast flee to Honduras and Costa Rica.',
        'not_implied': 'Few reporters reach the coast. Silence here means that nobody looked.',
    },
    'migration': {
        'plain': ('At least 838,363 people left from April 2018 to December 2024, about 13% of the population, one rights group estimates. Families abroad sent home about US$6.8 billion in 2026, or 34% of the economy, by a press estimate.'),
        'regional': 'Costa Rica gets most asylum requests. Honduras gets the people who travel north.',
        'not_implied': 'Numbers alone move no level. Ten thousand people who flee in one week would.',
    },
    'economy': {
        'plain': ('Gold sales were US$2.27 billion from January to September 2026. By our estimate that is well under 1% of the gold that the world mines. About half of all exports go to the United States.'),
        'global': 'The gold matters as a target for sanctions. It does not move the world price.',
        'not_implied': 'A better price for gold helps the government. It does not change who rules.',
    },
}

TRIPWIRE_PLAIN = {
    'ortega_out': ('news that Daniel Ortega died or left power', 'governance'), 'government_falls': ('the fall of the government', 'kinetic'), 'crackdown_kills': ('a crackdown with 10 or more dead', 'kinetic'),
    'street_protests': ('protests in several towns', 'governance'), 'names_us': ('Managua attacks the United States by name', 'diplomatic'), 'second_vote': ('a vote by the assembly on the new constitution', 'governance'),
    'seen_again': ('Daniel Ortega in public', 'governance'), 'power_contested': ('a fight over who holds power', 'governance'), 'commanders_arrested': ('arrests of army commanders', 'governance'),
    'units_shoot': ('shooting between armed units', 'kinetic'), 'circle_moves': ('posts that move inside the circle of power', 'governance'),
    'us_strike': ('a US strike, raid or seizure on Nicaraguan soil', 'kinetic'), 'us_force_threat': ('a US threat of force', 'diplomatic'), 'us_ends_trade': ('an end to the US trade agreement', 'economic'),
    'us_sanctions': ('new US sanctions or visa bans', 'economic'), 'us_citizen_held': ('a US citizen held in Nicaragua', 'diplomatic'), 'us_lifts': ('an end to US tariffs or to the emergency', 'economic'),
    'cuba_shelter': ('Cuban officials or ELN leaders who move to Nicaragua', 'diplomatic'), 'cubans_cross': ('Cubans who travel through Managua again', 'humanitarian'),
    'china_forces': ('Chinese combat forces in Nicaragua', 'kinetic'), 'china_deal': ('a new deal with China', 'economic'), 'canal_step': ('a step on the canal', 'economic'),
    'exile_attack_tied': ('a court or the police tie an attack on exiles to Managua', 'governance'), 'border_clash': ('a deadly clash at a border', 'kinetic'), 'exile_attacked': ('an attack on an exile in Costa Rica', 'kinetic'),
    'sea_incident': ('an incident at sea near San Andr\u00e9s', 'kinetic'), 'ties_back': ('ties with Colombia restored', 'diplomatic'),
    'russia_forces': ('Russian combat forces in Nicaragua', 'kinetic'), 'russia_deal': ('a new deal with Russia', 'diplomatic'),
    'oas_step': ('a step by the OAS', 'diplomatic'), 'ties_cut': ('a government that cuts its ties', 'diplomatic'),
    'honduras_crossings': ('a jump in crossings into Honduras', 'humanitarian'), 'honduras_border': ('a closed border with Honduras', 'diplomatic'), 'honduras_base': ('the US base in Honduras named beside Nicaragua', 'diplomatic'),
    'venezuela_oil': ('oil or money from Venezuela', 'economic'), 'venezuela_people': ('old allies of Maduro who move to Nicaragua', 'diplomatic'), 'venezuela_deal': ('a new deal between Caracas and Managua', 'diplomatic'),
    'prisoners_all_free': ('all political prisoners free', 'diplomatic'), 'prisoners_freed': ('political prisoners free', 'diplomatic'), 'death_in_custody': ('a death in custody', 'governance'), 'new_arrests': ('a wave of arrests', 'governance'),
    'coast_killings': ('killings on Indigenous land', 'kinetic'), 'gold_sanctions': ('sanctions or tariffs on Nicaraguan gold', 'economic'),
}
TRIPWIRE_PLAIN.update(MIGRATION_TRIPWIRE_PLAIN)

TRIPWIRE_MEANING = {
    'ortega_out': 'power', 'government_falls': 'power', 'crackdown_kills': 'power', 'street_protests': 'power', 'names_us': 'us', 'second_vote': 'power', 'seen_again': 'power',
    'power_contested': 'succession', 'commanders_arrested': 'succession', 'units_shoot': 'succession', 'circle_moves': 'succession',
    'us_strike': 'us', 'us_force_threat': 'us', 'us_ends_trade': 'us', 'us_sanctions': 'us', 'us_citizen_held': 'us', 'us_lifts': 'us',
    'cuba_shelter': 'cuba', 'cubans_cross': 'cuba', 'china_forces': 'china', 'china_deal': 'china', 'canal_step': 'china',
    'exile_attack_tied': 'costa_rica', 'border_clash': 'costa_rica', 'exile_attacked': 'costa_rica', 'sea_incident': 'colombia', 'ties_back': 'colombia',
    'russia_forces': 'russia', 'russia_deal': 'russia', 'oas_step': 'oas', 'ties_cut': 'oas',
    'honduras_crossings': 'honduras', 'honduras_border': 'honduras', 'honduras_base': 'honduras', 'venezuela_oil': 'venezuela', 'venezuela_people': 'venezuela', 'venezuela_deal': 'venezuela',
    'prisoners_all_free': 'rights', 'prisoners_freed': 'rights', 'death_in_custody': 'rights', 'new_arrests': 'rights', 'coast_killings': 'coast', 'gold_sanctions': 'economy',
    'mass_deportation_step': 'migration', 'tps_decision': 'migration', 'remittance_shock': 'migration', 'caravan_departs': 'migration', 'third_country_deal': 'migration',
}

SO_WHAT_RULES = [
    {'tripwires': ['us_strike'], 'weight': 9.0,
     'confirmed': 'Two or more outlets report a US strike, raid or seizure in Nicaragua. The army must now choose between its leaders and a deal. Costa Rica and Honduras feel it next.',
     'single': 'One outlet reports a US strike in Nicaragua. No second outlet confirms it yet, so the level does not move.'},
    {'tripwires': ['government_falls', 'units_shoot'], 'weight': 8.5,
     'confirmed': 'Armed force now decides who rules Nicaragua. Watch which side the army takes, and the borders with Costa Rica and Honduras.',
     'single': 'One outlet reports armed force inside the government. No second outlet confirms it yet.'},
    {'tripwires': ['crackdown_kills'], 'weight': 8.0,
     'confirmed': 'The state is killing people in numbers again. In 2018 that drove out the largest group of exiles.'},
    {'tripwires': ['ortega_out'], 'weight': 7.6,
     'confirmed': 'Outlets report that Daniel Ortega is gone. The level moves only if the army or a rival contests Murillo, so watch the army first.',
     'single': 'One outlet reports that Daniel Ortega is gone. Such reports were wrong before. Wait for an official word or for two major news agencies.'},
    {'tripwires': ['us_force_threat'], 'weight': 7.4,
     'confirmed': 'US officials now speak of force in Nicaragua by name. Before the strike on Cuba, reports of such plans ran for about ten days.',
     'single': 'One outlet reports a US threat of force against Nicaragua. No second outlet confirms it yet.'},
    {'tripwires': ['power_contested', 'commanders_arrested'], 'weight': 7.2,
     'confirmed': 'It is contested who comes after Ortega. Murillo has the police. The question is how many commanders she has.'},
    {'tripwires': ['russia_forces', 'china_forces'], 'weight': 7.0,
     'confirmed': 'Combat forces from Russia or China are reported in Nicaragua. That gives Washington its main argument for force.'},
    {'tripwires': ['border_clash', 'exile_attack_tied'], 'weight': 6.6,
     'confirmed': 'Nicaragua\'s quarrel now has victims or proof in a neighboring country. Costa Rica has no army, so it will ask others for help.'},
    {'tripwires': ['us_ends_trade', 'remittance_shock', 'gold_sanctions'], 'weight': 6.0,
     'confirmed': 'A US step touches trade, gold or the money that families send home. That is pressure with no soldiers.'},
    {'tripwires': ['names_us'], 'weight': 5.8,
     'confirmed': 'Managua attacked the United States by name. Through 2026 it grew more careful each time a friend was hit, so this is a change.'},
    {'tripwires': ['circle_moves'], 'weight': 5.4,
     'confirmed': 'Posts are moving inside the circle of power. Each move shows whom Murillo trusts with guns.'},
    {'tripwires': ['honduras_border', 'honduras_crossings', 'honduras_base'], 'weight': 5.0,
     'confirmed': 'The Honduran line is lit: people, the border or the US base there are now part of this story.'},
    {'tripwires': ['venezuela_oil', 'venezuela_people', 'venezuela_deal'], 'weight': 5.0,
     'confirmed': 'The Venezuelan line is lit: something moves between Caracas and Managua again.'},
    {'tripwires': ['coast_killings', 'death_in_custody'], 'weight': 4.8,
     'confirmed': 'People died on Indigenous land or in custody. Few reporters can check it, so read who reports it.'},
]
VECTOR_SO_WHAT = {
    'power': (3.8, 'There is more news than usual about who rules Nicaragua. ' + MEANINGS['succession']['not_implied']),
    'us': (3.6, 'There is more news than usual about the United States and Nicaragua. ' + MEANINGS['us']['not_implied']),
    'friends': (3.2, 'There is more news than usual about Cuba and Nicaragua. ' + MEANINGS['cuba']['not_implied']),
    'powers': (3.0, 'There is more news than usual about China, Russia and Nicaragua. ' + MEANINGS['china']['not_implied']),
    'neighbors': (2.9, 'There is more news than usual about the neighbors. ' + MEANINGS['costa_rica']['not_implied']),
    'rights': (2.8, 'There is more news than usual about prisoners, the church or the coast. ' + MEANINGS['rights']['not_implied']),
    'migration': (2.6, 'There is more news than usual about migration. ' + MEANINGS['migration']['not_implied']),
    'economy': (2.2, 'There is more news than usual about gold and trade. ' + MEANINGS['economy']['not_implied']),
}
STANDING_SO_WHAT = [
    'The question that few people ask: which comes first, a fight over who follows Ortega or pressure from Washington, and would one set off the other? If Cuba shakes too, do Cubans travel through Managua again?',
    'Asifah does not make its own predictions. This tracker reads what open sources report about Nicaragua, to help inform geopolitical analysts.',
]



CONFIG = {
    'unasked_question': UNASKED['nicaragua'], 'ripples': RIPPLES['nicaragua'], 'ripples_as_of': FACTS_AS_OF,
    'slug': 'nicaragua', 'name': 'Nicaragua', 'flag': '🇳🇮', 'version': VERSION, 'facts_as_of': FACTS_AS_OF,
    'source_class': 'absorber',
    'hold': hold,
    'actors': ACTORS, 'vectors': VECTORS,
    'rss_feeds': {},
    'google_queries': [
        ('Nicaragua Ortega Murillo', 'es-419', 'US'), ('Nicaragua ejército sucesión Halleslevens Avilés', 'es-419', 'US'), ('Nicaragua Estados Unidos Trump', 'es-419', 'US'),
        ('Nicaragua ataque militar Pentágono', 'es-419', 'US'), ('Nicaragua presos políticos', 'es-419', 'US'), ('nicaragüenses Costa Rica exiliados', 'es-419', 'US'),
        ('Nicaragua China Rusia', 'es-419', 'US'), ('Nicaragua Cuba Venezuela', 'es-419', 'US'), ('Nicaragua migrantes Honduras frontera', 'es-419', 'US'),
        ('nicaragüenses (deportados OR migrantes OR remesas OR asilo)', 'es-419', 'US'), ('Nicaraguans (deported OR migrants OR asylum OR TPS OR remittances)', 'en-US', 'US'),
        ('Nicaragua Ortega Murillo', 'en-US', 'US'), ('Nicaragua (strike OR "military options" OR "military action" OR Pentagon OR warships)', 'en-US', 'US'), ('Nicaragua army succession', 'en-US', 'US'),
        ('Nicaragua sanctions tariffs', 'en-US', 'US'),
        ('site:confidencial.digital OR site:laprensani.com', 'es-419', 'US'), ('site:divergentes.com OR site:despacho505.com OR site:articulo66.com', 'es-419', 'US'),
        ('site:100noticias.com.ni OR site:nicaraguainvestiga.com', 'es-419', 'US'), ('site:infobae.com/nicaragua', 'es-419', 'US'), ('site:el19digital.com Murillo', 'es-419', 'US'),
    ],
    'gdelt_en': ['Nicaragua Ortega Murillo', 'Nicaragua army'],
    'gdelt_es': ['Nicaragua Ortega Murillo', 'Nicaragua ejercito'],
    'newsapi_queries': ['Nicaragua Ortega', 'Nicaragua Trump', 'Nicaragua Murillo'],
    'brave_queries': ['Nicaragua news', 'Nicaragua Ortega Murillo', 'Nicaragua army succession'],
    'scrub': ['nicaragua street', 'calle nicaragua', 'avenida nicaragua', 'miss nicaragua', 'estadio nicaragua'],
    'context_terms': ('nicaragua', 'nicaraguense', 'nicaraguenses', 'nicaraguan', 'nicaraguans', 'managua', 'daniel ortega', 'rosario murillo', 'ortega y murillo', 'ortega-murillo', 'ortega murillo', 'ortega and murillo', 'sandinista',
                      'sandinistas', 'punta huete', 'bluefields', 'bilwi', 'halleslevens', 'brooklyn rivera',
                      'murillo in charge', 'murillo takes over', 'murillo takes power', 'murillo asume', 'after ortega dies', 'muerte de ortega', 'death of ortega', 'regimen de ortega', 'regimen ortega', 'ortega regime', 'dictador ortega', 'dictadura de ortega'),
    'own_outlets': ('confidencial', 'la prensa nicaragua', 'laprensani', 'la prensa (nicaragua)', 'despacho 505', 'despacho505', 'articulo 66', 'articulo66', '100% noticias', '100noticias', 'divergentes', 'nicaragua investiga',
                    'nicaraguainvestiga', 'havana times', 'onda local', 'nicaragua actual', 'el 19 digital', 'el19digital', 'la mesa redonda', 'galeria news', 'intertextual'),
    'own_tld': '.ni/',
    'foreign_markers': ('honduras', 'guatemala', 'el salvador', 'costa rica', 'mexico', 'venezuela', 'colombia', 'argentina', 'milei', 'ecuador', 'noboa', 'bukele', 'cuba', 'espana', 'ucrania', 'israel', 'peru', 'panama', 'chile',
                        'mlb', 'beisbol', 'grandes ligas', 'champions'),
    'exclusions': {
        'us_sanctions': _p(_YEARS, r"\blifts?\b|\blevanta\w*\b|\b(?:cuba|venezuela|iran)\b"),
        'us_citizen_held': _p(_YEARS),
        'second_vote': _p(r"\b(?:peru|venezuela|el salvador|honduras|cuba)\b"),
        'death_in_custody': _p(r"\bbrooklyn rivera\b|\brivera\b", _YEARS, r"\bcuba\b|\bvenezuela\b"),
        'prisoners_freed': _p(r"\bcuba\b|\bvenezuela\b|\bdemand\w*|\bexige\w*|\bpide\w*|\burge\w*|\breclama\w*|\bunconditional\w*|\bpromet\w*|\bpromis\w*|\bvow\w*|\bseguir\b|\bpor la liberacion\b|\bwork(?:s|ing)? for\b|\bcalls? for\b|\bllama\w*|\b(?:must|should|debe\w*)\b", _YEARS),
        'exile_attacked': _p(_YEARS, r"\b(?:since 2021|desde 2021|at least six|al menos seis)\b"),
        'ties_cut': _p(r"\bcolombia\b", _YEARS),
        'china_deal': _p(_YEARS, r"\biran\b|\binstitut\w*|\bsegun\b|\bhonduras\b|\btaiwan\b"),
        'honduras_border': _p(r"\?|\bif\b|\bcould\b|\bpodria\w*|\bcosta rica\b", _YEARS),
        'honduras_crossings': _p(r"\?|\b(?:cafe|coffee|tourist\w*|turist\w*|dengue|exports?|exportac\w*)\b|\bcaen?\b|\bdrop\w*|\bfall\w*|\breduc\w*|\bdisminu\w*", _YEARS),
        'venezuela_oil': _p(r"\?|\b(?:stop\w*|ends?|ended|without|sin|dejo|dejaron|suspend\w*|perdio|lost|used to|sanction\w*|sanciona\w*)\b", _YEARS),
        'venezuela_people': _p(r"\?|\bcould\b|\bpodria\w*|\brumor\w*", _YEARS),
        'coast_killings': _p(_YEARS, r"\bcolombia\b|\bhonduras\b|\bbrazil\b|\bperu\b"),
        'remittance_shock': _p(r"\bmexico\b|\bhonduras\b|\bguatemala\b|\bel salvador\b"),
        'cuba_shelter': _p(r"\?|\bcould\b|\bmay\b|\bpodria\w*|\brumor\w*", _YEARS),
    },
    'red_lines': RED_LINES, 'green_lines': GREEN_LINES,
    'meanings': MEANINGS, 'tripwire_plain': TRIPWIRE_PLAIN, 'tripwire_meaning': TRIPWIRE_MEANING,
    'actor_meaning': {'rulers': 'power', 'succession': 'succession', 'us_nicaragua': 'us', 'cuba_nicaragua': 'cuba', 'china_nicaragua': 'china', 'costa_rica': 'costa_rica', 'colombia_nicaragua': 'colombia', 'russia_nicaragua': 'russia',
                      'oas_neighbors': 'oas', 'honduras_nicaragua': 'honduras', 'venezuela_nicaragua': 'venezuela', 'prisoners_exiles': 'rights', 'caribbean_coast': 'coast', 'migration': 'migration', 'economy': 'economy'},
    'vector_pressure': {'power': 'governance', 'us': 'diplomatic', 'friends': 'diplomatic', 'powers': 'diplomatic', 'neighbors': 'diplomatic', 'rights': 'governance', 'migration': 'humanitarian', 'economy': 'economic'},
    'so_what_rules': SO_WHAT_RULES, 'vector_so_what': VECTOR_SO_WHAT, 'standing_so_what': STANDING_SO_WHAT,
    'quiet_so_what': ('The news on Nicaragua is quiet in this scan. These events would change that: a US threat of force that names it, arrests of army commanders, protests in several towns, or Ortega in public again.'),
    'background': MEANINGS['power']['plain'],
    'hold_l5_note': 'L5 comes only from the rules in the card above: a government forced out, US troops who stay, armed units that fight in several places, or 100 or more dead.',
    'spokes': [
        ('us', 'us_nicaragua', 'hemispheric_adversary',
         'Washington keeps a national emergency, tariffs and sanctions on Nicaragua, and it asks Managua to free its prisoners. It struck Cuba in December 2026 and took Venezuela\'s leader in January 2026.'),
        ('china', 'china_nicaragua', 'strategic_foothold',
         'Chinese firms hold mining land and build the airport at Punta Huete. Beijing gains a friend close to Panama. Managua gains money that comes with no questions about prisoners.'),
        ('russia', 'russia_nicaragua', 'hemispheric_foothold',
         'Moscow admits military advisers in Nicaragua and trains its police. It is Russia\'s foothold closest to Panama, and Washington\'s main argument against Managua.'),
    ],
    'spoke_options': {
        'us': {'hostile': True, 'lines': {
            'pressure': 'US pressure on Nicaragua is in the news.',
            'mixed': 'US pressure on Nicaragua is in the news, and so are contacts between the two.',
            'talks': 'Contacts between Washington and Managua are in the news.',
            'migration': 'Deportations from the United States to Nicaragua are in the news.'}},
        'china': {'lines': {'support': 'Chinese money or projects in Nicaragua are in the news.', 'talks': 'Contacts between China and Nicaragua are in the news.'}},
    },
    'hub_names': {'us': 'US', 'china': 'China', 'russia': 'Russia'},
    'fingerprints': {'nicaragua_us_strike': ['us_strike'], 'nicaragua_power_contested': ['power_contested', 'commanders_arrested', 'units_shoot', 'government_falls'], 'nicaragua_ortega_out': ['ortega_out']},
    'extra_reads': {'migration': migration_read('nicaragua'), 'succession': _stored('succession'), 'words': _stored('words'), 'strike_signs': _stored('strike_signs')},
    'extra_signals': [migration_signal('nicaragua', 'migration', actor='migration')],
}

tracker = CountryRhetoricTracker(CONFIG)


def scan_nicaragua_rhetoric(force=False):
    return tracker.scan(force=force)


def register_nicaragua_rhetoric_endpoints(app, force_gate=None, start_background=True):
    tracker.register(app, force_gate=force_gate, start_background=start_background, warmup_seconds=960)
