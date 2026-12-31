"""
cuba_us_acts.py -- Asifah Analytics -- what the US military does at Cuba, from this week's headlines
v1.0.0 -- 26 December 2026

THE RULE
  * L3: two or more outlets report US forces moving to Cuba, standing off its coast, or
    training at its edge.
  * L4: two or more outlets report that the US struck Cuba, or that US troops landed there.
  * One outlet alone reads L2.
  * Drills, plans, options, votes and threats never read L4.

WHY IT EXISTS
  On Dec 24 2026 a US Navy ship was filmed close to Cuba's north coast. The tracker looked
  for exact phrases, such as "off cuba", and read almost none of the headlines: "US warship
  spotted off Cuban coast", "Buque de guerra de EEUU avistado frente a las costas de Cuba".
  The same gap hid a US strike: "US launches airstrikes on Cuba" matched no phrase at all.

It reads headlines that the scan already has: this week's, dated, from news outlets only.
No fetch, no AI call.
"""

import re

__version__ = '1.1.0'

# Text arrives in lower case with accents off (the tracker's _fold).
_US = (r"(?:\bu\. ?s\.(?: ?a\.)?(?!\w)|\bus\b|\busa\b|\bamerican\b|\bunited states\b|\bpentagon\b|\bwashington\b|\btrump\b|\bsouthcom\b|"
       r"\bee\.? ?uu\b\.?|\beeuu\b|\bestados unidos\b|\bestadounidens\w+|\bnorteamerican\w+|\beua\b|сша|америк\w*|美国|美军|美軍|美國)")
_SHIP = (r"(?:\bwarships?\b|\b(?:navy|naval) (?:\w+ )?(?:ships?|vessels?|sea base|base ship|destroyers?|fleet)\b|\bsea base\b|\bdestroyers?\b|"
         r"\baircraft carriers?\b|\bamphibious (?:\w+ )?ships?\b|\bnavy (?:deploy|send|move)\w*|"
         r"\bbuques? (?:de guerra|militar\w*|naval\w*|de la (?:marina|armada))|\bportaaviones\b|\bdestructor(?:es)?\b|\bnavios? de guerra\b|"
         r"корабл\w*|эсмин\w*|авианос\w*|军舰|战舰|航母)")
_TROOPS = (r"(?:\bmarines\b|\binfantes de marina\b|\bfuzileiros\b|\btroops\b|\bsoldiers\b|\bmilitary (?:personnel|exercises?|build-?up)\b|\btropas\b|"
           r"\bsoldados\b|\bmilitares\b|\bejercicios militares\b|морпех\w*|войск\w*|военн\w*|陆战队|美军|部队)")
_SIDE = r"(?:(?:north|south|east|west)(?:ern|eastern|western)? )?"
_NEAR = (r"(?:\bguantanamo\b|\bgtmo\b|гуантанамо|关塔那摩|"
         r"\b(?:near|off|around|close to|toward|towards|outside|surrounding|approach\w*) (?:the )?" + _SIDE + r"(?:(?:coasts?|shores?|waters) (?:of |off )?)?(?:cuba\w*|havana)\b|"
         r"\bcuba(?:n|'s|\u2019s)? " + _SIDE + r"(?:coasts?|shores?|waters|coastline)\b|"
         r"\b(?:frente a|cerca de|junto a|proxim\w+ a|ante|en) (?:las? |los )?(?:costas?|aguas|litoral)(?: \w+)? (?:de )?cuba\w*|\bcostas? (?:\w+ )?(?:de cuba|cubanas?)\b|"
         r"\b(?:cerca de|frente a|rumbo a|hacia) (?:cuba|la habana)\b|у (?:берегов|побережья) кубы|(?:близ|около|возле) кубы|古巴(?:附近|近海|海岸|沿海|外海))")
_OFFSHORE = r"\b(?:off|near) (?:the |its |island'?s? )?" + _SIDE + r"(?:coast|shores?|island)\b"       # counts only when the headline names Cuba
_MOVE = (r"(?:\b(?:deploy\w*|sends?|sending|sent|heads?|heading|arriv\w*|reinforc\w*|exercises?|drills?|moves?|moved|moving|mobili[sz]\w*|position\w*|"
         r"station\w*|patrol\w*|sail\w*|spot|spots|spotted|seen|sighted|filmed|photographed|appears?|build-?up|gather\w*|mass(?:es|ed|ing)|"
         r"desp?lieg\w*|desplegar\w*|envia\w*|enviar\w*|envio|refuerza\w*|ejercicios?|maniobras?|llega\w*|avist\w*|visto|navega\w*|moviliza\w*|zarpa\w*|acerca\w*)\b|"
         r"перебр\w*|учени\w*|направ\w*|замеч\w*|отправ\w*|演习|增兵|部署|现身|逼近|派)")
_OTHER_NAVY = r"\b(?:russian?|chinese|china|iranian|iran|venezuelan|mexican|cuban|rus[oa]s?|chin[oa]s?|irani\w*|cuban[oa]s?) (?:navy |naval )?(?:warships?|ships?|destroyers?|troops|soldiers|navy|forces|submarines?|buques?|tropas)\b"
_NO_MOVE = (r"\b(?:den(?:y|ies|ied)|no plans?|niega\w*|desmiente\w*|descarta\w*|rules? out|migrants?|migrantes|detainees?|detenidos|prisoners?|"
            r"anniversar\w*|aniversario|withdr\w+|retira\w*|years? ago)\b")
_CLAUSE = re.compile(r"\b(?:as|amid|after|while|raising|raises|fuels?|fueling|mientras|ante|tras|en medio de)\b|[;:|]|, | - | \u2013 | \u2014 ")

_CUBA = r"(?:\bcuba\w*|\bhavana\b|\bla habana\b|\bsantiago de cuba\b|\bcienfuegos\b|\bmariel\b)"
_FEW = r"(?:[ ,]+[\w'\u2019.-]+){0,4}[ ,]+"
_USA = r"(?:\bu\. ?s\.|\bus\b|\bunited states\b|\bamerican\b)"
_RAID = r"(?:air ?strikes?|missile strikes?|drone strikes?|strikes?|bombing(?: raids?)?|bombardment|(?:military |ground |full-scale )?(?:attacks?|assault|invasion|operation)|missiles?)"
_STRIKE = [re.compile(p) for p in (
    _USA + r"(?:[ ][\w'\u2019-]+){0,3} (?:strikes|struck|bombs|bombed|bombards|bombarded|attacks|attacked|shells|shelled|invades|invaded)" + _FEW.replace('{0,4}', '{0,3}') + _CUBA,
    r"(?:launch(?:es|ed)?|carr(?:ies|ied) out|conduct(?:s|ed)|beg(?:ins|an)|starts?|started|unleash(?:es|ed)|fir(?:es|ed))(?: [\w'\u2019-]+){0,3} " + _RAID + r"(?: [\w'\u2019-]+){0,2} (?:on|against|in|at|of|into|inside)(?: [\w'\u2019-]+){0,4} " + _CUBA,
    _USA + r"(?: \w+){0,2} (?:air ?strikes?|strikes?|missiles?|bombs?|warplanes?|jets) (?:hit|hits|kill|kills|killed|destroy\w*|pound\w*|rock|rocks|rocked|struck|strike)\b.*" + _CUBA,
    _CUBA + r".*\b(?:killed|dead|wounded|injured|hit|struck|destroyed|explosions?)\b.{0,30}\b(?:in|by|after|from) (?:an? |the )?" + _USA + r" (?:\w+ )?(?:air ?strikes?|strikes?|attacks?|raids?|missiles?|bomb\w*)",
    r"\bexplosions? (?:heard |reported |rock\w* )?(?:in |across |near )?" + _CUBA + r".*" + _USA + r".{0,20}(?:strikes?|attack)",
    r"\b(?:ee\.? ?uu\.?|eeuu|estados unidos)(?: \w+){0,2} (?:bombardea|bombardeo|ataca|ataco|invade|invadio)(?: \w+){0,4} (?:cuba|la habana)",
    r"\b(?:lanza|lanzo|lanzan|inicia|inicio)(?: \w+){0,3} (?:ataques?|bombardeos?|misiles|invasion)(?: \w+){0,3} (?:contra|sobre|en|a) (?:cuba|la habana)",
    # Dec 28 2026: headlines on the US strike on Havana. A strike as a noun counts when something follows
    # it. "Attack" alone is also said of sanctions, so it needs "military", a blast or a place that was hit.
_USA + r" (?:military )?(?:has |have )?hits? (?:(?:[\w'\u2019-]+ ){0,3}(?:targets?|sites?|bases?|port|facilit\w+|warehouses?) (?:in|at|on|near|around|outside) (?:the )?(?:port of |central |western |eastern )?|(?=havana (?:port|naval|military|shipyard|harbou?r)\b))" + _CUBA,
    r"\bcondemns? (?:the )?" + _USA + r" (?:military (?:air ?strikes?|strikes?|attack|aggression)|air ?strikes?|strikes?|bombing) (?:on|against|in|of) (?:the )?" + _CUBA,
    _USA + r" (?:military |precision )?(?:air ?strikes?|strikes?|bombing) (?:on|in|against|of) (?:the )?" + _CUBA + r"(?:['\u2019]s)? (?:[\w'\u2019-]+ ){0,3}(?:hits?|kill\w*|destroy\w*|leaves?|draws?|sparks?|damag\w*)\b",
    r"\b(?:explosion(?:es)?|bombas?|muertos|heridos)\b.*\bataques? (?:\w+ ){0,2}(?:de|del) (?:ee\.? ?uu\.?|eeuu|estados unidos)\b.*(?:cuba|la habana)",
    r"\b(?:explosion(?:es)?|bombas?|muertos|heridos)\b.*(?:cuba|la habana).*\bataques? (?:\w+ ){0,2}(?:de|del) (?:ee\.? ?uu\.?|eeuu|estados unidos)\b",
    # Dec 31 2026: past tense only. "США нанесут по Кубе удары" is a threat, and it counted as a strike.
    r"сша.{0,25}(?<!не )(?:\bнанес(?:ли|ла|ло|ены?|ена|ено)?\b(?! бы\b)|атаковал\w*|разбомбил\w*|бомбят).{0,30}(?:куб|гаван)",
    r"(?:美国|美军|美國|美軍).{0,8}(?:空袭|轰炸|入侵|袭击|攻击)了?.{0,4}古巴")]
_LAND = [re.compile(p) for p in (
    r"(?:" + _USA + r"(?: \w+)?|\bus) (?:troops|marines|forces|soldiers|paratroopers|special forces)(?: have| has)? (?:land|lands|landed|storm\w*|seiz\w*|captur\w*|enter|enters|entered|invad\w*)(?: [\w'\u2019-]+){0,4} " + _CUBA,
    r"\bmarines (?:land|landed|storm\w*)(?: [\w'\u2019-]+){0,4} " + _CUBA,
    r"\btropas (?:de (?:ee\.? ?uu\.?|eeuu|estados unidos)|estadounidenses|norteamericanas) (?:desembarca\w*|entran|entraron|invad\w*|toman|tomaron)(?: \w+){0,3} (?:cuba|la habana)",
    r"(?:морпех\w*|войска) сша.{0,20}высадил\w*.{0,20}куб", r"(?:美军|美軍).{0,6}登陆.{0,4}古巴")]
# Words for a strike that has not happened, is only talk, or is another kind of strike.
_NOT_YET = re.compile(
    r"\b(?:plans?|planning|planned|prepar\w*|read(?:y|ies)|weigh\w*|consider\w*|options?|threat\w*|vows?|blocks?|oppos\w*|avert\w*|prevent\w*|reject\w*|"
    r"rechaz\w*|repudi\w*|fears?|imminent|looming|ahead of|wants?|urg\w*|calls? for|rules? out|den(?:y|ies|ied)|not|never|won't|no|votes?|voted|poll|senate|"
    r"congress|simulat\w*|war ?games?|exercis\w*|drills?|training|histor\w*|anniversar\w*|years? ago|1[89]\d\d|200\d|201\d|202[0-5]|what if|decid\w*|decision|approv\w*|"
    r"orders?|ordered|authori[sz]\w*|possible|potential|amenaz\w*|planea\w*|prepara\w*|posible|podria\w*|eventual|descarta\w*|niega\w*|if|si|until|bay of pigs|"
    r"guantanamo|gtmo|sanctions?|sanciones|tariffs?|visas?|deal|deals|accord|agreement|acuerdo|balance|off list|terror(?:ism)? list|record|remarks|"
    r"cyber\w*|baseball|beisbol|drug boats?|narco\w*|drug strikes?|human rights|embargo|verbal\w*|critic\w*|policy|slams?|near cuba|off cuba|condemn\w* (?:the )?(?:u\. ?s\.|us|american) attacks)\b"
    r"|\?|могут|может|план\w*|готов\w*|возможн\w*|угро\w*|可能|考虑|威胁|计划|准备|若|如果|关塔那摩|гуантанамо")


def moves(text, hedged):
    """'ship', 'troops' or '' for one headline: US forces that move to, stand off, or train near Cuba."""
    if re.search(_NO_MOVE, text) or not re.search(r"cuba|havana|habana|guantanamo|\bgtmo\b|куб|гуантанамо|古巴|关塔那摩", text):
        return ''
    parts = [text] if not hedged(text) else [c for c in _CLAUSE.split(text) if c and not hedged(c)]
    for p in parts:
        if re.search(_OTHER_NAVY, p) or not (re.search(_US, p) or re.search(r"\bmarines\b|infantes de marina", p)):
            continue
        near = re.search(_NEAR, p) or re.search(_OFFSHORE, p)
        ship, troops = re.search(_SHIP, p), re.search(_TROOPS, p)
        if near and (ship or troops) and (re.search(_MOVE, p) or (ship and ship.start() < near.start())):
            return 'ship' if ship and not re.search(r"\bmarines\b|infantes de marina|морпех|troops|tropas", p) else 'troops'
    return ''


# Dec 28 2026: "US hits Venezuela port facility; Cuba condemns it" is a strike on another place.
_ELSEWHERE = (r"\b(?:venezuela\w*|caracas|iran\w*|tehran|teheran|yemen\w*|houthis?|syria\w*|siria|iraq\w*|irak|nigeria\w*|somalia\w*|colombia\w*|ecuador\w*|mexic\w*|"
              r"haiti\w*|panama\w*|nicaragua\w*|lebanon|libano|gaza|afghan\w*|caribbean|caribe|pacific|pacifico|boats?|lanchas?)\b")


def _on_cuba(m, text):
    """True when the match names no other place that was hit: inside it, or right after it."""
    return bool(m) and not re.search(_ELSEWHERE, m.group(0)) and not re.match(r"\s*(?:on|in|against|near|off|en|contra|sobre) (?:the )?" + _ELSEWHERE, text[m.end():])


def attack(text, hedged):
    """'landing', 'strike' or '' for one headline: the US struck Cuba, or landed there. The whole
    headline must be plain: no plan, threat, vote, doubt or look back."""
    if hedged(text) or _NOT_YET.search(text):
        return ''
    text = re.sub(r"[\"\u2018\u201c\u201d\u00ab\u00bb]|(?<!\w)['\u2019]|(?<=\w)['\u2019](?!\w)", '', text)     # 'precision' strike
    if any(rx.search(text) for rx in _LAND):
        return 'landing'
    return 'strike' if any(_on_cuba(rx.search(text), text) for rx in _STRIKE) else ''
