"""
cuba_scenario_watch.py -- Asifah Analytics -- WHA backend
v1.0.0 -- 21 December 2026

"IF WASHINGTON MOVES": the forcible-regime-change scenario for Cuba, read from
open sources. Four lanes, all evidence-graded, none of them a forecast:

  1. US SIGNALS     What Washington is doing and saying this cycle: the troop
                    build-up at Guantanamo, the exile offer to Cuban leaders,
                    Pentagon option planning, threats from principals, new
                    sanctions, ships and surveillance -- and the off-ramp
                    (talks, mediation), read the same way.
  2. CUBA'S ALERT   Havana's answer: combat readiness, defence as "first
                    priority", "theatre of operations" warnings, reserves and
                    exercises, a declared state of war.
  3. PARTNERS       How Cuba's partners say they would react -- Russia first,
                    then China, Venezuela, Nicaragua, Mexico, Brazil, Iran and
                    the regional and UN bodies -- read in Russian, Spanish,
                    Portuguese, Chinese and English. Each partner gets a stance
                    rung (concern -> condemnation -> diplomatic action ->
                    material support -> security warning) graded by outlets.
  4. CONSEQUENCES   What open sources say would follow a forcible change:
                    migration, humanitarian cost, occupation, great-power
                    fallout, international law, the region, markets,
                    Guantanamo, US politics. Counted and quoted, never scored.

Framing rule (Rachel, Dec 19 2026): "we're not doing our own predictions. We
are analyzing what we are reading in open source to help inform geopolitical
analysts." So every line here is attributed: an outlet in this scan, or a
dated on-the-record statement in REFERENCE (re-verify by REVERIFY_BY).

EVIDENCE
  * 2+ separate outlets = confirmed; one = reported once; hedged or social
    wording = rumour (US and Cuba lanes, via evidence_gate.TripwireLedger).
  * Partner stance: a partner's own STATE MEDIA (RIA, TASS, RT, Xinhua...)
    tells you what that government wants said, so it is shown -- but it never
    counts as a corroborating outlet (wha_discipline VOICE-OF rule). A stance
    seen only there reads "state media only".
  * Nothing here moves the Cuba theatre level.

SOURCES (free only). Google News RSS search feeds, fetched ONCE per Cuba scan
(the tracker already runs every 12 hours -- no new loop, about 8 small XML
requests per scan). Google News is used because it is the one multi-language
source that reliably returns on Render: on Dec 21 2026 GDELT returned nothing
in Spanish, Russian or Chinese, Telegram was flood-waited for 15 hours and the
Brave import failed.

COPYRIGHT 2025-2026 Asifah Analytics. All rights reserved.
"""

import re
import time
import unicodedata
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

import cuba_exile_offer

try:
    import requests
except ImportError:                                   # pragma: no cover
    requests = None

try:
    from evidence_gate import TripwireLedger, is_hedged, outlet_of
except ImportError:                                   # pragma: no cover
    def is_hedged(t): return False

    def outlet_of(a):
        o = a.get('outlet')
        if o:
            return str(o).lower()
        s_ = a.get('source')
        return str((s_.get('name') if isinstance(s_, dict) else s_) or 'unknown').lower()

    class TripwireLedger:
        def __init__(self): self._h = {}

        def add(self, tw, a, text=None):
            r = self._h.setdefault(tw, {'o': set(), 'items': []})
            r['o'].add(outlet_of(a))
            if len(r['items']) < 4:
                r['items'].append({'title': str(a.get('title') or '')[:160], 'outlet': outlet_of(a),
                                   'url': a.get('url') or ''})

        def result(self, tw):
            r = self._h.get(tw)
            if not r:
                return {'grade': 'none', 'outlets': [], 'rumint_outlets': [], 'items': []}
            o = sorted(r['o'])
            return {'grade': 'corroborated' if len(o) >= 2 else 'single_source', 'outlets': o,
                    'rumint_outlets': [], 'items': r['items']}

try:
    from wha_discipline import voice_of
except ImportError:                                   # pragma: no cover
    def voice_of(a): return None

__version__ = '1.0.0'
SCENARIO_AS_OF = 'Dec 21 2026'
REVERIFY_BY = 'Feb 4 2027'
SOCIAL_FEED_TYPES = ('reddit', 'bluesky', 'telegram', 'social')


# ─────────────────────────────────────────────────────────────────────────
# TEXT
# ─────────────────────────────────────────────────────────────────────────
def _fold(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', str(s or ''))
                   if not unicodedata.combining(c)).lower()


_NON_WORD = re.compile(r'[^\w]+', re.UNICODE)
_TAG = re.compile(r'<[^>]+>')


def _norm(s):
    """Folded, punctuation -> space, padded. ' u.s. ' -> ' u s '."""
    return ' ' + _NON_WORD.sub(' ', _fold(_TAG.sub(' ', str(s or '')))).strip() + ' '


def _nterm(t):
    """Normalise a term the same way. Leading/trailing spaces in the source term are kept,
    so ' us ' only matches the whole word while 'осужд' matches any ending."""
    core = _NON_WORD.sub(' ', _fold(t)).strip()
    return (' ' if t[:1] == ' ' else '') + core + (' ' if t[-1:] == ' ' else '')


def _text(a):
    return _norm(' '.join(str(a.get(k) or '') for k in ('title', 'description', 'snippet')))


def _terms(lst):
    return [_nterm(t) for t in lst if _nterm(t).strip()]


def _any(text, terms):
    return any(t in text for t in terms)


def _combo_hit(text, combos):
    """combos: list of tuples of term-lists; a combo hits when every slot has a term present."""
    for combo in combos:
        if all(_any(text, slot) for slot in combo):
            return True
    return False


# ─────────────────────────────────────────────────────────────────────────
# SHARED VOCABULARY (five languages; folded at import)
# ─────────────────────────────────────────────────────────────────────────
CUBA = _terms(['cuba', 'cuban', 'cubano', 'cubana', 'havana', 'habana', 'havana ', 'diaz-canel', 'castro',
               'куба', 'кубы', 'кубе', 'кубу', 'кубой', 'кубин', 'гаван', 'диас-канел', 'кастро',
               '古巴', '哈瓦那'])
US = _terms([' us ', ' u s ', 'united states', 'washington', 'trump', 'rubio', 'hegseth', 'pentagon',
             'white house', 'american', 'estados unidos', ' ee uu ', ' eeuu ', ' eua ', 'washington',
             'pentagono', 'casa blanca', 'norteamerican', 'estadounidense', 'americano',
             'сша', 'вашингтон', 'трамп', 'рубио', 'хегсет', 'пентагон', 'белый дом', 'американ',
             '美国', '华盛顿', '特朗普', '鲁比奥', '五角大楼', '美方'])
# Deliberately strong words only: 'strike', 'attack' or 'military' alone match
# blackout strikes and budget stories.
INTERVENTION = _terms(['invasion', 'invade', 'military action', 'military operation', 'regime change',
                       'military intervention', 'operation against cuba', 'topple', 'oust', 'use of force',
                       'invadir', 'intervencion', 'accion militar', 'operacion militar', 'cambio de regimen',
                       'agresion militar', 'derrocar', 'ofensiva militar', 'uso de la fuerza',
                       'invasao', 'intervencao', 'acao militar', 'operacao militar', 'mudanca de regime',
                       'вторжен', 'военная операци', 'военной операци', 'военную операци', 'военного вмешательств',
                       'смена режима', 'смену режима', 'смены режима', 'свержен', 'агресси',
                       '入侵', '军事行动', '军事干涉', '政权更迭', '颠覆', '武力'])


# ─────────────────────────────────────────────────────────────────────────
# 1. US SIGNALS  -- each signal is a list of combos (all slots must hit)
# ─────────────────────────────────────────────────────────────────────────
_GTMO = _terms(['guantanamo', 'gtmo', 'гуантанамо', '关塔那摩'])
_TROOPS = _terms(['troops', 'marines', 'soldiers', 'special operations', 'special forces', 'service members',
                  'national guard', 'tropas', 'marines ', 'infantes de marina', 'soldados', 'fuerzas especiales',
                  'militares', 'fuzileiros', 'tropas', 'морпех', 'морской пехот', 'военных', 'военнослужащ',
                  'войск', 'спецназ', '部队', '士兵', '海军陆战队', '特种部队', '军人'])
_BUILD = _terms(['send', 'sends', 'sending', 'deploy', 'deployment', 'move', 'moving', 'buildup', 'build up',
                 'arrive', 'exercise', 'envia', 'enviara', 'despliegue', 'despliega', 'traslada', 'movera',
                 'refuerzo', 'ejercicio', 'envio', 'enviam', 'envia', 'перебро', 'направ', 'отправ', 'учени',
                 '派遣', '部署', '增兵', '演习'])
_EXILE = _terms(['exile', 'exilio', 'exilio ', 'safe passage', 'asylum', 'refuge', 'refugio', 'asilo',
                 'exilio', 'изгнан', 'убежищ', 'эмигра', '流亡', '庇护'])
_LEADERS = _terms(['castro', 'diaz-canel', 'diaz canel', 'cuban leaders', 'cuban officials', 'cupula',
                   'dirigentes cubanos', 'lideres cubanos', 'кастро', 'диас-канел', 'диас канел',
                   'кубинского руководства', 'кубинских лидеров', '古巴领导人'])
_PLAN = _terms(['pentagon', 'southcom', 'southern command', 'jsoc', 'joint special operations',
                'pentagono', 'comando sur', 'пентагон', '五角大楼', '南方司令部'])
_OPTIONS = _terms(['plan', 'option', 'operation', 'meeting', 'contingency', 'operacion', 'opciones', 'planes',
                   'reunion', 'операци', 'план', 'совещан', '行动', '计划', '方案'])
_PRINCIPALS = _terms(['trump', 'rubio', 'hegseth', 'vance', 'трамп', 'рубио', 'хегсет', '特朗普', '鲁比奥'])
_THREAT = _terms(['regime change', 'failed state', 'has to change', 'regimes will fall', 'is next',
                  'something will happen', 'days are numbered', 'cambio de regimen', 'estado fallido',
                  'tiene que cambiar', 'regimenes caeran', 'caera', 'смена режима', 'смену режима',
                  'несостоявш', 'режимы падут', 'падет', '政权更迭', '失败国家'])
_SANCTION = _terms(['sanction', 'sanciones', 'sancoes', 'санкци', '制裁'])
_NEW = _terms(['new ', 'announce', 'impose', 'nuevas', 'anuncia', 'impone', 'novas', 'новые', 'новых',
               'ввел', 'ввели', '新', '宣布'])
_SHIPS = _terms(['destroyer', 'warship', 'aircraft carrier', 'amphibious', 'surveillance flight', 'reconnaissance',
                 'spy plane', 'p-8', 'b-52', 'drone flights', 'buque de guerra', 'portaaviones',
                 'destructor', 'vuelos de reconocimiento', 'vuelos espia', 'эсминец', 'авианос',
                 'разведыват', 'военные корабли', '驱逐舰', '航母', '侦察'])
_TALKS = _terms(['talks', 'dialogue', 'negotiat', 'mediat', 'back channel', 'dialogo', 'negociac',
                 'conversaciones', 'mediacion', 'conversas', 'negociacao', 'переговор', 'диалог',
                 'посредн', '谈判', '对话', '斡旋'])

# Ties cut, diplomats thrown out: the end of a channel, not talks.
_BREAK = _terms(['severing diplomatic', 'severs diplomatic', 'severs ties', 'severs remaining ties', 'severed ties', 'severance of diplomatic', 'cuts diplomatic', 'breaks diplomatic',
                 'cuts ties', 'breaks ties', 'breaks off relations', 'diplomats to leave', 'diplomatic personnel to leave', 'diplomats out', 'expels', 'rompe relaciones', 'rompe las relaciones',
                 'ruptura de relaciones', 'expulsa', 'expulsion de', 'разрыв дип', 'разрывает дип', 'разорвал', '断交'])

# An offer, a start or a call for talks: it counts also in a story that mentions the break.
_TALK = r'(?:talks|dialogue|negotiat\w*|mediat\w*|dialogo|negociac\w*|negociar|conversaciones|mediacion|mediar|dialogar|переговор\w*|диалог\w*)'
_REFUSED = re.compile(r'\b(?:no|not|never|refus\w*|reject\w*|rul\w+ out|end(?:s|ed|ing)?|halt\w*|suspend\w*|cancel\w*|rechaza\w*|descarta\w*|suspende\w*|sin|отказ\w*)(?: \w+){0,4} ' + _TALK + r'\b')
_OFFER = re.compile(
    r'\b(?:ready|open|willing|offer\w*|propos\w*|calls?|called|calling|urg\w+|appeal\w*|wants?|seeks?|push\w*|agree\w*|start\w*|begin\w*|began|resum\w*|hold\w*|host\w*|invit\w*|try|tries|return'
    r'|ofrece\w*|propone\w*|pide\w*|llama\w*|insta\w*|dispuest\w*|abiert\w*|busca\w*|quiere\w*|inicia\w*|reanuda\w*|acuerda\w*|готов\w*|предлага\w*|призва\w*|начал\w*)'
    r'(?: \w+){0,5} ' + _TALK + r'\b|\b' + _TALK + r' (?:to )?(?:begin|start|resume|continue|go on|are on|under way|underway|possible|comienzan|continuan|siguen|empiezan)\b')

US_SIGNALS = [
    {'id': 'gitmo_buildup', 'label': 'US troop build-up at Guantanamo',
     'combos': [(_GTMO, _TROOPS, _BUILD)]},
    {'id': 'exile_offer', 'label': 'Exile offer or ultimatum to Cuban leaders',
     'combos': [(_EXILE, _LEADERS), (_terms(['ultimatum', 'ultimato', 'ультиматум', '最后通牒']), CUBA),
                (_terms(['fate of maduro', 'suerte de maduro', 'destino de maduro', 'участь мадуро',
                         'судьбу мадуро']),)]},
    {'id': 'op_planning', 'label': 'Option planning at the Pentagon',
     'combos': [(_PLAN, _OPTIONS, CUBA)]},
    {'id': 'principal_threats', 'label': 'US principals threaten or call for regime change', 'statement': True,
     'combos': [(_PRINCIPALS, _THREAT, CUBA)]},
    {'id': 'new_sanctions', 'label': 'New US sanctions on Cuba',
     'combos': [(_SANCTION, _NEW, CUBA, US)]},
    {'id': 'ships_surveillance', 'label': 'US warships, aircraft or surveillance near Cuba',
     'combos': [(_SHIPS, CUBA, US)]},
]
US_OFFRAMP = {'id': 'talks', 'label': 'Talks, mediation or an off-ramp',
              'combos': [(_TALKS, CUBA, US)], 'not': _BREAK}


# ─────────────────────────────────────────────────────────────────────────
# 2. CUBA'S ALERT
# ─────────────────────────────────────────────────────────────────────────
CUBA_ALERT = [
    {'id': 'combat_readiness', 'rung': 2, 'label': 'Combat readiness raised / high alert', 'statement': True,
     'combos': [(_terms(['combat readiness', 'military readiness', 'high alert', 'maximum alert',
                         'strengthens defen', 'bolsters defen', 'refuerza su defensa', 'refuerza la defensa',
                         'refuerza preparacion', 'refuerza la preparacion', 'disposicion combativa',
                         'preparacion combativa', 'alerta maxima', 'maxima alerta', 'alerta militar',
                         'alerta combativa',
                         'боеготовност', 'боевую готовность', 'боевой готовност', 'повышенной готовност',
                         '战备', '高度戒备']), CUBA)]},
    {'id': 'defense_priority', 'rung': 2, 'label': 'Defence declared the first priority', 'statement': True,
     'combos': [(_terms(['defense', 'defence', 'defensa', 'оборон', '国防']),
                 _terms(['first priority', 'top priority', 'primera prioridad', 'prioridad maxima',
                         'maxima prioridad', 'приоритет', '首要']), CUBA)]},
    {'id': 'hell_on_earth', 'rung': 2, 'label': '"Hell on earth" / "theatre of operations" warnings', 'statement': True,
     'combos': [(_terms(['hell on earth', 'theatre of operations', 'theater of operations', 'bloodbath',
                         'infierno en la tierra', 'infierno para', 'teatro de operaciones', 'bano de sangre',
                         'ад на земле', 'адом на земле', 'театр военных действий', '人间地狱', '血洗']), CUBA)]},
    {'id': 'mobilisation', 'rung': 3, 'label': 'Reserves, militias or national exercises called up', 'statement': True,
     'combos': [(_terms(['ejercicio bastion', 'bastion exercise', 'mobiliz', 'mobilis', 'reservists', 'militia',
                         'movilizacion',
                         'milicias de tropas territoriales', 'reservistas', 'ejercicio estrategico',
                         'мобилизац', 'резервист', 'ополчен', '动员', '民兵']), CUBA)]},
    {'id': 'war_footing', 'rung': 4, 'label': 'State of war or general mobilisation declared', 'statement': True,
     'combos': [(_terms(['state of war', 'martial law', 'general mobilization', 'estado de guerra',
                         'situacion excepcional', 'movilizacion general', 'ley marcial',
                         'военное положение', 'всеобщая мобилизац', '战争状态', '总动员']), CUBA)]},
]


# ─────────────────────────────────────────────────────────────────────────
# 3. PARTNERS  -- actor names in each partner's own language and in Spanish
# ─────────────────────────────────────────────────────────────────────────
PARTNERS = {
    'russia': {'name': 'Russia', 'flag': '🇷🇺', 'langs': ['ru', 'es', 'en'],
               'terms': _terms(['russia', 'russian', 'kremlin', 'moscow', 'putin', 'lavrov', 'zakharova',
                                'peskov', 'ryabkov', 'medvedev', 'nebenzia', 'nebenzya', 'rusia', ' ruso ',
                                ' rusa ', 'kremlin', 'moscu', 'zajarova', 'riabkov', 'nebenzia', 'russia',
                                'россия', 'россии', 'российск', 'кремл', 'москв', 'путин', 'лавров',
                                'захаров', 'песков', 'рябков', 'медведев', 'небенз', ' мид рф ',
                                '俄罗斯', '俄方', '普京', '拉夫罗夫'])},
    'china': {'name': 'China', 'flag': '🇨🇳', 'langs': ['zh', 'es', 'en'],
              'terms': _terms(['china', 'chinese', 'beijing', 'xi jinping', 'wang yi', 'mao ning', 'lin jian',
                               'guo jiakun', 'pekin', ' chino ', ' china ', 'китай', 'пекин',
                               '中国', '中方', '北京', '习近平', '王毅', '毛宁', '林剑', '郭嘉昆'])},
    'venezuela': {'name': 'Venezuela', 'flag': '🇻🇪', 'langs': ['es'],
                  # Government voices only: "the next Venezuela" comparisons are everywhere.
                  'terms': _terms(['delcy rodriguez', 'gobierno venezolano', 'gobierno de venezuela',
                                   'cancilleria venezolana', 'venezuelan government', 'yvan gil', 'jorge rodriguez',
                                   'miraflores', 'venezuela condena', 'venezuela rechaza', 'caracas condena',
                                   'правительство венесуэл', 'делси родригес', '委内瑞拉政府'])},
    'nicaragua': {'name': 'Nicaragua', 'flag': '🇳🇮', 'langs': ['es'],
                  'terms': _terms(['ortega', 'murillo', 'managua', 'gobierno de nicaragua', 'gobierno nicaraguense',
                                   'nicaragua condena', 'nicaragua rechaza', 'nicaraguan government',
                                   'никарагуа', 'ортега', '尼加拉瓜'])},
    'mexico': {'name': 'Mexico', 'flag': '🇲🇽', 'langs': ['es'],
               'terms': _terms(['sheinbaum', 'gobierno de mexico', 'mexican government', 'cancilleria mexicana',
                                ' sre ', 'palacio nacional', 'mananera', 'mexico condena', 'mexico rechaza',
                                'mexico pide', 'шейнбаум', 'правительство мексик', '墨西哥政府', '辛鲍姆'])},
    'brazil': {'name': 'Brazil', 'flag': '🇧🇷', 'langs': ['pt', 'es'],
               'terms': _terms(['lula', 'itamaraty', 'amorim', 'mauro vieira', 'governo brasileiro',
                                'gobierno de brasil', 'brazilian government', 'brasil condena', 'brasil rechaza',
                                'лула', '卢拉', '巴西政府'])},
    'iran': {'name': 'Iran', 'flag': '🇮🇷', 'langs': ['es', 'en'],
             'terms': _terms(['iran', 'iranian', 'tehran', 'teheran', 'irani', 'araghchi', 'baghaei',
                              'pezeshkian', 'иран', 'тегеран', '伊朗', 'ایران'])},
    'regional_un': {'name': 'Regional & UN bodies', 'flag': '🌎', 'langs': ['es', 'en', 'pt'],
                    'terms': _terms(['celac', 'alba-tcp', ' alba ', 'caricom', ' oas ', ' oea ',
                                     'united nations', 'naciones unidas', ' onu ', ' un general assembly',
                                     'security council', 'consejo de seguridad', 'conselho de seguranca',
                                     'guterres', ' g77 ', 'grupo de puebla', ' оон ', 'совбез',
                                     'совет безопасности', '联合国', '安理会'])},
}

STANCE_RUNGS = {
    1: {'label': 'Voices concern or calls for dialogue',
        'terms': _terms(['concern', 'calls for dialogue', 'urges restraint', 'de-escalat', 'restraint',
                         'preocupacion', 'preocupa', 'llama al dialogo', 'insta', 'moderacion', 'desescala',
                         'multilateral', 'vias diplomaticas',
                         'preocupacao', 'dialogo', 'обеспокоен', 'озабочен', 'призыв', 'призвал', 'сдержанност',
                         'диалог', '关切', '关注', '克制', '对话'])},
    2: {'label': 'Condemns, opposes or backs Cuba\'s sovereignty',
        'terms': _terms(['condemn', 'reject', 'oppose', 'solidarity', 'sovereignty', 'firmly support',
                         'violation of international law', 'unacceptable', 'warns against', 'denounce',
                         'condena', 'rechaza', 'repudia', 'se opone', 'solidaridad', 'soberania',
                         'violacion del derecho internacional', 'apoyo', 'respald', 'inaceptable',
                         'no la invasion', 'contra la invasion', 'contra una invasion', 'rechazo a la intervencion',
                         'denuncia', 'condena', 'repudia', 'rejeita', 'soberania', 'solidariedade', 'contra a invasao',
                         'contra invasao', 'осуди', 'осужда', 'недопустим', 'суверенитет', 'солидарн', 'поддерж',
                         'нарушение международного права', 'агресси', 'неприемлем',
                         '谴责', '反对', '坚定支持', '主权', '干涉内政', '违反联合国宪章', '支持古巴'])},
    3: {'label': 'Takes diplomatic action (UN, mediation, joint statements)',
        'terms': _terms(['security council', 'emergency session', 'emergency meeting', 'general assembly',
                         'recall ambassador', 'summons', 'joint statement', 'mediate', 'mediation', 'offers to mediate',
                         'consejo de seguridad', 'sesion de emergencia', 'reunion de emergencia', 'asamblea general',
                         'retira embajador', 'convoca', 'declaracion conjunta', 'mediacion', 'mediar',
                         'conselho de seguranca', 'mediacao', 'nota conjunta', 'declaracao conjunta',
                         'совбез', 'совет безопасности', 'генассамбле', 'генеральной ассамбле', 'созвать',
                         'посредни', 'совместное заявление', '安理会', '联合国大会', '斡旋', '联合声明'])},
    4: {'label': 'Pledges material support (oil, fuel, aid, credit)',
        'terms': _terms(['oil shipment', 'send oil', 'tanker', 'humanitarian aid', 'aid ship', 'food aid',
                         'fuel deliver', 'diesel', 'credit line', 'envio de petroleo', 'petrolero', 'ayuda humanitaria',
                         'barco con ayuda', 'donativo', 'donacion', 'combustible', 'credito', 'diesel',
                         'ajuda humanitaria', 'envio de petroleo', 'combustivel', 'гуманитарн', 'поставк',
                         'нефт', 'танкер', 'топлив', 'дизел', '援助', '人道主义', '粮食', '大米', '石油'])},
    5: {'label': 'Warns of a security or military response',
        'terms': _terms(['military assistance', 'military aid', 'military support', 'will defend', 'respond militarily',
                         'warships', 'naval visit', 'red line', 'mutual defense', 'air defense', 'military response',
                         'will not abandon', 'serious consequences', 'ayuda militar', 'apoyo militar', 'defendera',
                         'buques de guerra', 'respuesta militar', 'linea roja', 'graves consecuencias',
                         'no dejara sola', 'no abandonara', 'ajuda militar', 'apoio militar', 'resposta militar',
                         'военн помощ', 'военную помощ', 'военная помощ', 'военную поддерж', 'военная поддерж',
                         'ответные меры', 'ответных мер', 'красная линия', 'красной линии', 'серьезные последств',
                         'военные корабли', 'не оставит', 'не оставим', 'защитит', 'защищать кубу',
                         '军事援助', '军舰', '红线', '严重后果'])},
}
_PROX = {'zh': 40, 'default': 160}


def _near(text, a_terms, b_terms, window):
    apos = [m for t in a_terms for m in _positions(text, t)]
    if not apos:
        return False
    bpos = [m for t in b_terms for m in _positions(text, t)]
    return any(abs(x - y) <= window for x in apos for y in bpos)


def _positions(text, term):
    out, i = [], text.find(term)
    while i >= 0 and len(out) < 20:
        out.append(i)
        i = text.find(term, i + 1)
    return out


# ─────────────────────────────────────────────────────────────────────────
# 4. CONSEQUENCES -- "what sources say would follow"
# ─────────────────────────────────────────────────────────────────────────
CONSEQUENCES = [
    {'id': 'migration', 'label': 'Migration toward Florida and the region',
     'terms': _terms(['migration', 'migrant', 'exodus', 'rafters', 'mariel', 'refugees', 'florida straits',
                      'migracion', 'migrantes', 'exodo', 'balseros', 'refugiados', 'estrecho de florida',
                      'migracao', 'refugiados', 'мигра', 'беженц', 'исход', '移民', '难民'])},
    {'id': 'humanitarian', 'label': 'Humanitarian cost and casualties',
     'terms': _terms(['humanitarian', 'casualties', 'civilian', 'bloodbath', 'hunger', 'blackout', 'deaths',
                      'humanitaria', 'victimas', 'civiles', 'bano de sangre', 'hambre', 'apagon', 'muertos',
                      'humanitaria', 'vitimas', 'гуманитар', 'жертв', 'мирных', 'кровав', '人道', '伤亡', '平民'])},
    {'id': 'occupation', 'label': 'Occupation, insurgency and the day after',
     'terms': _terms(['occupation', 'occupy', 'stabiliz', 'stabilis', 'insurgency', 'guerrilla', 'day after',
                      'nation-building', 'transition', '50 000', 'ocupacion', 'ocupar', 'estabiliz', 'insurgencia',
                      'transicion', 'dia despues', 'ocupacao', 'transicao', 'оккупац', 'партизан', 'переходн',
                      '占领', '游击', '过渡'])},
    {'id': 'great_power', 'label': 'Great-power fallout: Russia and China',
     'terms': _terms(['sphere of influence', 'monroe doctrine', 'missile crisis', '1962', 'ukraine', 'taiwan',
                      'precedent', 'esfera de influencia', 'doctrina monroe', 'crisis de los misiles', 'ucrania',
                      'taiwan', 'precedente', 'doutrina monroe', 'сфера влияния', 'сферы влияния',
                      'доктрин монро', 'доктрина монро', 'карибск', 'украин', 'тайван', 'прецедент',
                      '门罗主义', '势力范围', '导弹危机', '乌克兰', '台湾'])},
    {'id': 'law_un', 'label': 'International law and the UN',
     'terms': _terms(['international law', 'un charter', 'sovereignty', 'security council', 'derecho internacional',
                      'carta de la onu', 'soberania', 'consejo de seguridad', 'direito internacional', 'carta da onu',
                      'международное право', 'международного права', 'устав оон', 'суверенитет',
                      '国际法', '联合国宪章', '主权'])},
    {'id': 'region', 'label': 'The region: Latin America and the Caribbean',
     'terms': _terms(['latin america', 'caribbean', 'region', 'hemisphere', 'nicaragua', 'mexico', 'brazil',
                      'colombia', 'celac', 'america latina', 'caribe', 'region', 'hemisferio', 'america latina',
                      'regiao', 'латинск', 'карибск', 'регион', '拉美', '拉丁美洲', '加勒比'])},
    {'id': 'markets', 'label': 'Markets: oil, shipping, tourism, remittances',
     'terms': _terms(['oil price', 'shipping', 'tourism', 'remittances', 'airlines', 'insurance', 'markets',
                      'precio del petroleo', 'turismo', 'remesas', 'aerolineas', 'mercados', 'navieras',
                      'cotacao', 'remessas', 'цен на нефть', 'туризм', 'рынк', '油价', '旅游', '市场'])},
    {'id': 'guantanamo', 'label': 'The Guantanamo base inside a war zone',
     'terms': _GTMO},
    {'id': 'us_politics', 'label': 'US politics: Congress, war powers, Florida',
     'terms': _terms(['congress', 'war powers', 'senate', 'diaspora', 'exile community', 'cuban american',
                      'congreso', 'poderes de guerra', 'senado', 'diaspora', 'exilio cubano', 'congresso',
                      'конгресс', 'сенат', '国会'])},
]

# Dated, attributed, on-the-record notes. Each is something a named person or
# outlet SAID -- not Asifah's projection. Re-verify by REVERIFY_BY.
REFERENCE = {
    'us': [
        {'date': 'Dec 11 2026', 'text': 'The New York Times reported the US pressed Díaz-Canel, Raúl Castro and Raúl Guillermo Rodríguez Castro to accept exile in Turkey or face the fate of Maduro. Havana calls such reports "fables".', 'source': 'New York Times, via Grupo Animal and Diario Las Américas'},
        {'date': 'Dec 15-16 2026', 'text': 'Three US officials told NBC the Pentagon is moving hundreds of troops (special operations, National Guard) to Guantanamo for exercises in the coming weeks; some equipment may stay. The Pentagon called it "a routine part of maintaining military readiness". The WSJ reported Marines moved there (Dec 19).', 'source': 'NBC News, via Voz and Al Jazeera; WSJ, via Vedomosti'},
        {'date': 'Dec 17-18 2026', 'text': 'CNN reported a Pentagon meeting with the Southern Command and Joint Special Operations commanders on Cuba options. An official told ABC that military action is not imminent.', 'source': 'CNN; ABC News'},
        {'date': 'Dec 19 2026', 'text': 'Secretary Rubio: Cuba is "a failed state, and it has to change". President Trump, asked about a coup: "some regimes will fall."', 'source': 'Fox News, via The National; MK.ru'},
    ],
    'cuba': [
        {'date': 'Dec 12-13 2026', 'text': 'Gen. Roberto Legrá Sotolongo (armed forces chief of staff) said Cuba raised its forces\' combat readiness; Díaz-Canel called defence the country\'s "first priority".', 'source': 'The Defense Post, citing state media'},
        {'date': 'Dec 19 2026', 'text': 'Díaz-Canel told the National Assembly Cuba has prepared a "theatre of operations" that would make the island "hell on earth for any invader".', 'source': 'Al Jazeera; Vedomosti; The National'},
        {'date': 'Dec 20 2026', 'text': 'UN Ambassador Ernesto Soberón: any US operation would be a "massive violation" of international law and the UN Charter; nobody in Cuba is thinking of surrendering.', 'source': 'Fox News Sunday, via The National'},
    ],
    'russia': [
        {'date': 'Dec 15 2026', 'text': 'Lavrov said he asked Rubio directly about regime change in Cuba and was told "No, we want to work politically, diplomatically." He raised Russia\'s humanitarian diesel deliveries.', 'source': 'RIA Novosti (Russian state media)'},
        {'date': 'Jan 26 2026', 'text': 'The Kremlin called a possible US naval blockade of Cuba "alarming".', 'source': 'AGI; Diario Las Américas'},
    ],
    'china': [
        {'date': 'Dec 2026', 'text': 'Foreign Ministry spokespeople Mao Ning and Guo Jiakun said China "firmly supports" Cuba\'s sovereignty and opposes outside interference.', 'source': 'Grupo Animal, citing the Chinese Foreign Ministry'},
        {'date': 'Jul 16 2026', 'text': 'Spokesman Lin Jian: the US "needs to immediately stop its military threats" against Cuba; China "firmly opposes" the threat of force.', 'source': 'Anadolu, via The Express Tribune'},
    ],
    'mexico': [
        {'date': '2026', 'text': 'President Sheinbaum says Mexico keeps sending a monthly aid ship to Cuba and calls for multilateral routes "and not invasion". Mexico stopped oil shipments by Jan 27 2026.', 'source': 'La Prensa (Honduras); Grupo Animal; Reuters'},
        {'date': 'Apr 18 2026', 'text': 'Joint statement with Brazil and Spain: concern over Cuba\'s humanitarian crisis, respect for its territorial integrity and international law.', 'source': 'Gazeta do Povo'},
    ],
    'brazil': [
        {'date': 'Dec 16 2026', 'text': 'Unconfirmed: Lula offered Rubio that Brazil could take in Cuba\'s top leaders to avoid a US operation. Neither government confirmed it.', 'source': 'ABC (Spain), via elTOQUE and Diario Las Américas'},
        {'date': '2026', 'text': 'Lula says he opposes an invasion of Cuba as he did those of Venezuela, Ukraine and Iran.', 'source': 'InfoMoney'},
    ],
    'venezuela': [
        {'date': 'Dec 21 2026 check', 'text': 'Since the Jan 3 2026 raid Caracas works with Washington and Venezuelan oil to Cuba stopped. No December statement by the Rodríguez government on a Cuba operation found.', 'source': 'Reuters; New York Times (background)'},
    ],
    'nicaragua': [
        {'date': 'Dec 29 2026', 'text': 'One day after the US strike, an unsigned text from Managua stood with Cuba. It blamed "offensive and aggressive powers" and did not name the United States.', 'source': 'Infobae'},
        {'date': 'Feb 2026', 'text': 'Nicaragua ended visa-free entry for Cubans.', 'source': 'El País'},
    ],
    'iran': [
        {'date': 'Dec 21 2026 check', 'text': 'No December statement found. The US case against Havana cites Iranian and Russian attack drones in Cuba (Axios, May 2026); Cuba calls it a pretext.', 'source': 'Axios; BBC'},
    ],
    'regional_un': [
        {'date': '2026', 'text': 'The UN General Assembly voted 136-9 to debate US sanctions on Cuba.', 'source': 'Anadolu, via The Express Tribune'},
    ],
    'consequences': {
        'occupation': {'date': 'Dec 18 2026', 'text': 'Michael O\'Hanlon (Brookings): stabilising Cuba could take 50,000 US troops for five years; experts quoted see a Maduro-style raid as likelier than invade-and-occupy.', 'source': 'PBS'},
        'migration': {'date': 'background', 'text': 'The 1980 Mariel boatlift brought about 125,000 Cubans to Florida in six months -- the precedent analysts cite for a collapse.', 'source': 'historical record'},
        'law_un': {'date': 'Dec 20 2026', 'text': 'Cuba\'s UN ambassador calls any operation a "massive violation" of the UN Charter.', 'source': 'Fox News Sunday, via The National'},
        'great_power': {'date': 'Dec 15 2026', 'text': 'Lavrov raised regime change with Rubio at the Miami G20; China says it "firmly supports" Cuban sovereignty. Neither has said what it would do.', 'source': 'RIA Novosti; Chinese Foreign Ministry'},
        'humanitarian': {'date': 'Dec 2026', 'text': 'State oil company Cupet reported zero days of diesel cover; blackouts of 24-30+ hours under the US fuel blockade.', 'source': 'Grupo Animal; UNE (Cuban grid operator)'},
    },
}


# ─────────────────────────────────────────────────────────────────────────
# FETCH -- Google News RSS, one pass per Cuba scan
# ─────────────────────────────────────────────────────────────────────────
_LOCALES = {
    'ru': ('ru', 'RU', 'RU:ru'),
    'es': ('es-419', 'US', 'US:es-419'),
    'pt': ('pt-BR', 'BR', 'BR:pt-419'),
    'zh': ('zh-CN', 'CN', 'CN:zh-Hans'),
    'en': ('en-US', 'US', 'US:en'),
}
SCENARIO_FEEDS = [
    {'id': 'ru_cuba_us', 'lang': 'ru',
     'q': 'Куба США (Гуантанамо OR вторжение OR "смена режима" OR "военная операция")'},
    {'id': 'ru_officials', 'lang': 'ru',
     'q': 'Куба (Захарова OR Песков OR Лавров OR Рябков OR Небензя OR "МИД России" OR Кремль)'},
    {'id': 'es_russia', 'lang': 'es',
     'q': 'Rusia Cuba ("Estados Unidos" OR intervención OR invasión OR Guantánamo)'},
    {'id': 'zh_china', 'lang': 'zh',
     'q': '古巴 美国 (外交部 OR 干涉 OR 关塔那摩 OR 军事)'},
    {'id': 'es_region', 'lang': 'es',
     'q': 'Cuba (Sheinbaum OR Lula OR "Delcy Rodríguez" OR Ortega OR CELAC OR ALBA OR CARICOM) (intervención OR invasión OR "Estados Unidos")'},
    {'id': 'pt_brazil', 'lang': 'pt',
     'q': 'Cuba (Lula OR Itamaraty) (intervenção OR invasão OR Guantánamo OR "Estados Unidos")'},
    {'id': 'en_us_posture', 'lang': 'en',
     'q': 'Cuba (Guantanamo OR "regime change" OR invasion OR exile) (Rubio OR Hegseth OR Trump OR Pentagon)'},
    {'id': 'es_cuba_alert', 'lang': 'es',
     'q': 'Cuba (Díaz-Canel OR FAR OR MINFAR) ("disposición combativa" OR "teatro de operaciones" OR alerta OR movilización)'},
]
_UA = 'Mozilla/5.0 AsifahAnalytics/1.0 (+https://asifahanalytics.com)'


def feed_url(feed):
    hl, gl, ceid = _LOCALES[feed['lang']]
    q = urllib.parse.quote(feed['q'] + ' when:7d')
    return f'https://news.google.com/rss/search?q={q}&hl={hl}&gl={gl}&ceid={ceid}'


def parse_google_rss(content, feed):
    """Google News RSS -> article dicts. The real outlet and its domain go into
    'outlet' and the source name, so the evidence gate counts papers, not the
    pipe, and VOICE-OF can see 'ria.ru' / 'tass.ru' / 'xinhuanet.com'."""
    out = []
    root = ET.fromstring(content)
    for item in root.findall('.//item')[:25]:
        title = (item.findtext('title') or '').strip()
        if not title:
            continue
        src_el = item.find('source')
        outlet = (src_el.text or '').strip() if src_el is not None else ''
        domain = ''
        if src_el is not None and src_el.get('url'):
            m = re.match(r'https?://(?:www\.)?([^/]+)', src_el.get('url'))
            domain = m.group(1).lower() if m else ''
        if outlet and title.endswith(' - ' + outlet):
            title = title[: -len(' - ' + outlet)].strip()
        out.append({
            'title': title,
            'description': _TAG.sub(' ', item.findtext('description') or '')[:400],
            'url': (item.findtext('link') or '').strip(),
            'publishedAt': item.findtext('pubDate') or '',
            'outlet': outlet or domain or 'unknown',
            'source': {'name': f"{outlet or domain} ({domain})" if domain else (outlet or 'Google News')},
            'language': feed['lang'],
            'feed_type': 'rss',
            'scenario_feed': feed['id'],
        })
    return out


def fetch_scenario_articles(timeout=(5, 12)):
    """One pass over SCENARIO_FEEDS. Never raises. Returns (articles, per_feed_counts)."""
    articles, counts = [], {}
    if requests is None:
        return articles, counts
    for feed in SCENARIO_FEEDS:
        try:
            r = requests.get(feed_url(feed), timeout=timeout, headers={'User-Agent': _UA})
            if r.status_code != 200:
                counts[feed['id']] = f'HTTP {r.status_code}'
                print(f"[Cuba Scenario] {feed['id']}: HTTP {r.status_code}")
                continue
            got = parse_google_rss(r.content, feed)
            articles.extend(got)
            counts[feed['id']] = len(got)
        except Exception as e:
            counts[feed['id']] = 'error'
            print(f"[Cuba Scenario] {feed['id']}: {str(e)[:80]}")
        time.sleep(0.4)
    print(f"[Cuba Scenario] fetched {len(articles)} items: {counts}")
    return articles, counts


# ─────────────────────────────────────────────────────────────────────────
# BUILD
# ─────────────────────────────────────────────────────────────────────────
STATUS_TEXT = {
    'confirmed': 'confirmed by 2+ outlets this cycle',
    'reported_once': 'reported by one outlet -- not yet confirmed',
    'rumour': 'rumoured or hedged wording only',
    'state_media_only': 'said only in state media so far',
    'not_seen': 'not seen this cycle',
}
_GRADE_TO_STATUS = {'corroborated': 'confirmed', 'single_source': 'reported_once', 'rumint': 'rumour'}


def _is_voice(a):
    try:
        return bool(voice_of(a))
    except Exception:
        return False


# Cuba's own state media say what Havana wants said. They count for what Havana says, and not as an
# independent outlet for what other governments do (Dec 28 2026).
HAVANA_MEDIA = re.compile(r"prensa.?latina|granma|cubadebate|radio (?:rebelde|habana|reloj)|juventud ?rebelde|trabajadores\.cu|\bacn\b|agencia cubana|\.cu\b", re.I)
_CU_HOST = re.compile(r"^https?://[^/]+\.cu(?:[/:]|$)|^https?://(?:www\.)?plenglish\.com", re.I)


def is_havana_media(a, outlet=None):
    return bool(HAVANA_MEDIA.search(str(outlet or outlet_of(a))) or _CU_HOST.search(str(a.get('url') or a.get('link') or '')))


def _item(a, extra=None):
    d = {'title': str(a.get('title') or '')[:200], 'outlet': outlet_of(a),
         'url': a.get('url') or a.get('link') or '',
         'published': a.get('publishedAt') or a.get('published') or '',
         'lang': a.get('language') or a.get('lang') or ''}
    if extra:
        d.update(extra)
    return d


def _grade_signals(articles, signals):
    """Event signals go through the shared evidence gate (hedged wording = rumour).
    STATEMENT signals ('statement': True -- a threat, a warning, an alert) are the
    words themselves: 'Cuba warns of a bloodbath' is a fact that Cuba warned, so
    hedge words do not demote them. Social posts still count as rumour."""
    led = TripwireLedger()
    said = {}
    for a in articles:
        t = _text(a)
        for s in signals:
            if not _combo_hit(t, s['combos']) or (_any(t, s.get('not') or ()) and not _OFFER.search(_REFUSED.sub(' ', t))):
                continue
            if s['id'] == 'exile_offer' and not _combo_hit(t, s['combos'][1:]) and not cuba_exile_offer.is_offer(a):
                continue                                  # Dec 31 2026: a story about a person in exile is not an offer
            if s.get('statement'):
                rec = said.setdefault(s['id'], {'o': set(), 'soc': set(), 'items': []})
                (rec['soc'] if str(a.get('feed_type') or '').lower() in SOCIAL_FEED_TYPES else rec['o']).add(outlet_of(a))
                if len(rec['items']) < 4:
                    rec['items'].append({'title': str(a.get('title') or '')[:160], 'outlet': outlet_of(a),
                                         'url': a.get('url') or a.get('link') or ''})
            else:
                led.add(s['id'], a, t)
    out = []
    for s in signals:
        if s.get('statement'):
            rec = said.get(s['id']) or {'o': set(), 'soc': set(), 'items': []}
            g = 'corroborated' if len(rec['o']) >= 2 else 'single_source' if rec['o'] else 'rumint' if rec['soc'] else 'none'
            r = {'grade': g, 'outlets': sorted(rec['o']), 'items': rec['items']}
        else:
            r = led.result(s['id'])
        st = _GRADE_TO_STATUS.get(r.get('grade'), 'not_seen')
        out.append({'id': s['id'], 'label': s['label'], 'rung': s.get('rung'),
                    'status': st, 'status_text': STATUS_TEXT[st],
                    'outlets': (r.get('outlets') or [])[:6], 'items': (r.get('items') or [])[:3]})
    return out


def _partner_read(articles):
    res = {}
    for pid, p in PARTNERS.items():
        rungs = {}
        for a in articles:
            t = _text(a)
            if not _any(t, CUBA) or not (_any(t, US) or _any(t, INTERVENTION)):
                continue
            if not _any(t, p['terms']):
                continue
            lang = a.get('language') or a.get('lang') or ''
            win = _PROX.get(lang, _PROX['default'])
            hit = 0
            for lvl in sorted(STANCE_RUNGS, reverse=True):
                if _near(t, p['terms'], STANCE_RUNGS[lvl]['terms'], win):
                    hit = lvl
                    break
            if not hit:
                continue
            rec = rungs.setdefault(hit, {'outlets': set(), 'voice': set(), 'social': set(), 'items': []})
            o = outlet_of(a)
            voice = _is_voice(a) or is_havana_media(a, o)
            if voice:
                rec['voice'].add(o)
            elif str(a.get('feed_type') or '').lower() in SOCIAL_FEED_TYPES:
                rec['social'].add(o)
            else:
                rec['outlets'].add(o)
            if len(rec['items']) < 4:
                rec['items'].append(_item(a, {'rung': hit, 'state_media': voice}))

        level, status, outlets, voice_o = 0, 'not_seen', [], []
        for lvl in sorted(rungs, reverse=True):                       # confirmed beats higher-but-thin
            above = [rungs[x] for x in rungs if x >= lvl]
            n = set().union(*[r['outlets'] for r in above])
            if len(n) >= 2:
                level, status, outlets = lvl, 'confirmed', sorted(n)
                break
        if not level:
            for lvl in sorted(rungs, reverse=True):
                r = rungs[lvl]
                if r['outlets']:
                    level, status, outlets = lvl, 'reported_once', sorted(r['outlets'])
                    break
                if r['voice']:
                    level, status = lvl, 'state_media_only'
                    break
                if r['social']:
                    level, status = lvl, 'rumour'
                    break
        all_items = [i for lvl in sorted(rungs, reverse=True) for i in rungs[lvl]['items']]
        voice_o = sorted(set().union(*[r['voice'] for r in rungs.values()])) if rungs else []
        state_top = max([lvl for lvl, r in rungs.items() if r['voice']] or [0])
        res[pid] = {
            'id': pid, 'name': p['name'], 'flag': p['flag'], 'languages': p['langs'],
            'stance_level': level,
            'stance_label': STANCE_RUNGS[level]['label'] if level else 'No stance on a US operation seen this cycle',
            'status': status, 'status_text': STATUS_TEXT[status],
            'outlets': outlets[:6],
            'state_media_outlets': voice_o[:4],
            'state_media_stance': STANCE_RUNGS[state_top]['label'] if state_top else '',
            'items': all_items[:4],
            'on_record': REFERENCE.get(pid, []),
        }
    return res


def _consequence_read(articles):
    lanes = []
    for c in CONSEQUENCES:
        outlets, items = set(), []
        for a in articles:
            t = _text(a)
            if not (_any(t, CUBA) and _any(t, INTERVENTION)):
                continue
            if not _any(t, c['terms']):
                continue
            outlets.add(outlet_of(a))
            if len(items) < 3:
                items.append(_item(a, {'state_media': _is_voice(a)}))
        lanes.append({'id': c['id'], 'label': c['label'], 'outlet_count': len(outlets),
                      'outlets': sorted(outlets)[:6], 'items': items,
                      'on_record': REFERENCE['consequences'].get(c['id'])})
    lanes.sort(key=lambda x: -x['outlet_count'])
    return lanes


def _lc(label):
    """Lower-case the first letter for mid-sentence use, but not 'US' or '"Hell'."""
    return label if (len(label) > 1 and (label[1].isupper() or not label[0].isalpha())) else label[:1].lower() + label[1:]


def _names(xs):
    return ', '.join(_lc(x['label']) for x in xs)


def build_cuba_scenario(articles, feed_counts=None):
    """articles: the scan's pool AFTER the stale filter and BEFORE split_voice
    (state media must be visible here, then excluded from corroboration)."""
    articles = [a for a in (articles or []) if isinstance(a, dict)]
    scored = [a for a in articles if not _is_voice(a)]      # US + Cuba lanes count real outlets only

    apart = [a for a in scored if not is_havana_media(a)]   # what Washington does: independent outlets only
    us = _grade_signals(apart, US_SIGNALS)
    offramp = _grade_signals(apart, [US_OFFRAMP])[0]
    alert = _grade_signals(scored, CUBA_ALERT)
    partners = _partner_read(articles)
    consequences = _consequence_read(articles)

    us_conf = [s for s in us if s['status'] == 'confirmed']
    us_once = [s for s in us if s['status'] == 'reported_once']
    al_conf = [s for s in alert if s['status'] == 'confirmed']
    al_top = max([s['rung'] for s in al_conf] or [0])

    # plain read -- every clause is "what sources show", never a forecast
    parts = []
    if us_conf:
        parts.append(f"US signals confirmed this cycle: {_names(us_conf)}.")
    elif us_once:
        parts.append(f"US signals reported by one outlet only: {_names(us_once)}.")
    else:
        parts.append('No US escalation signal reached two outlets this cycle.')
    if offramp['status'] in ('confirmed', 'reported_once'):
        parts.append('Talk of negotiation or mediation is also in the reporting.')
    if al_conf:
        parts.append(f"Havana's alert, confirmed: {_names(al_conf)}.")
    said = [p for p in partners.values() if p['stance_level'] and p['status'] in ('confirmed', 'reported_once')]
    said.sort(key=lambda p: -p['stance_level'])
    if said:
        parts.append('Partners on record: ' + '; '.join(
            f"{p['name']} -- {_lc(p['stance_label'])}"
            + ('' if p['status'] == 'confirmed' else ' (one outlet)') for p in said[:4]) + '.')
    sm = [p['name'] for p in partners.values() if p['status'] == 'state_media_only']
    if sm:
        parts.append(f"Only state media so far for: {', '.join(sm)}.")
    silent = [p['name'] for p in partners.values() if p['status'] == 'not_seen' and p['id'] != 'regional_un']
    if silent:
        parts.append(f"No stance on a US operation seen this cycle from: {', '.join(silent)}.")
    top_c = [c for c in consequences if c['outlet_count']][:3]
    if top_c:
        parts.append('Most-discussed consequences in the sources: ' + ', '.join(
            f"{_lc(c['label'])} ({c['outlet_count']} outlet{'s' if c['outlet_count'] != 1 else ''})"
            for c in top_c) + '.')

    sec_warn = [p for p in said if p['stance_level'] >= 5 and p['status'] == 'confirmed']
    level = 3 if (len(us_conf) >= 2 and al_conf) or sec_warn else 2
    short = ('Cuba scenario: ' +
             (f"{len(us_conf)} US signal{'s' if len(us_conf) != 1 else ''} confirmed"
              if us_conf else 'no US signal confirmed') +
             (f"; {', '.join(p['name'] for p in said[:3])} on record" if said else '; partners quiet on a US operation'))

    return {
        'version': __version__,
        'as_of': SCENARIO_AS_OF, 'reverify_by': REVERIFY_BY,
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'level': level,
        'short': short[:230],
        'read': ' '.join(parts),
        'us_signals': us, 'us_offramp': offramp, 'us_on_record': REFERENCE['us'],
        'cuba_alert': alert, 'cuba_alert_top_rung': al_top, 'cuba_on_record': REFERENCE['cuba'],
        'partners': list(partners.values()),
        'consequences': consequences,
        'feed_counts': feed_counts or {},
        'articles_read': len(articles),
        'framing': ('What open sources and officials are saying, graded by how many separate outlets carry it. '
                    'Asifah does not forecast whether the US will act. State media shows what a government wants '
                    'said; it never counts as corroboration.'),
        'evidence_note': ('Confirmed = 2+ separate outlets this cycle (last 10 days). "On the record" notes are '
                          f'dated statements checked on {SCENARIO_AS_OF}; re-verify by {REVERIFY_BY}.'),
    }


def build_top_signal(scenario):
    """One top_signal for the Cuba payload / WHA BLUF. Never moves the theatre level."""
    if not scenario or not scenario.get('read'):
        return None
    lvl = int(scenario.get('level') or 2)
    return {'category': 'cuba_regime_change_scenario', 'theatre': 'cuba', 'level': lvl,
            'priority': {2: 7, 3: 10}.get(lvl, 7), 'pressure_type': 'diplomatic',
            'short_text': scenario['short'], 'long_text': scenario['read'] + ' ' + scenario['framing'],
            'standing': lvl < 3,
            'meaning': 'What Washington, Havana and Cuba\'s partners are saying about a forcible US move -- read, not forecast.'}


def partner_brief(scenario, pid):
    """Compact partner read for a hub spoke (e.g. spoke:russia:cuba)."""
    for p in (scenario or {}).get('partners') or []:
        if p.get('id') == pid:
            return {k: p.get(k) for k in ('stance_level', 'stance_label', 'status', 'status_text',
                                          'outlets', 'state_media_outlets', 'state_media_stance')}
    return None
