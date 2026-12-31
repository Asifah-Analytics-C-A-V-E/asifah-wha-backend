"""
cuba_exile_offer.py -- Asifah Analytics -- is this story an offer of exile to Cuba's leaders?
v1.0.0 -- 31 December 2026

WHY. The word "exile" next to the name "Castro" was enough for the step "Ultimatum or exile offer to Havana".
On December 31, 2026, a portrait of Fidel Castro's daughter, who lives in exile in Miami, counted as the second
outlet for the offer, so the page said that two outlets confirmed it. Only one had reported an offer.

THE TEST. One sentence of the headline or the summary must hold all three:
  1. a word for exile, asylum or safe passage that is not about the exile community or a person who lives in exile;
  2. a word for an offer, a demand or a choice, close to it ("accept exile or risk invasion");
  3. a leader of today: Raul Castro, the president, "Cuban leaders" or the Castro family. Not Fidel, and not a daughter.
     When the next sentence says "them" or "ellos", the leader can be in the sentence before it.
An offer to somebody else (doctors, migrants, dissidents) does not count, and neither does a denial.

It only takes stories away: each module keeps its own words, and then asks this file. It reads text that the scan already has.
No fetch. It has no level of its own.
"""

import re
import unicodedata

__version__ = '1.0.0'


def _fold(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', str(s or '')) if not unicodedata.combining(c)).lower().replace('\u2019', "'")


def _c(p):
    return re.compile(_fold(p))


# The community, and people who already live in exile.
_LIVES = _c(
    r"\b(?:exiles|exiled|exiliad[oa]s?|exilad[oa]s?)\b|\b(?:cuban|cuban-american|miami|historic|anti-castro|dissident|prominent|longtime|a|an) exile\b(?! (?:in|to|or|deal|offer|abroad|for)\b)|"
    r"\bexile (?:communit\w+|groups?|leaders?|figures?|activists?|organi[sz]ations?|media|radio|press|politics|circles|opposition|movement|hub|life|writer|artist|journalist)\b|"
    r"(?<!life )(?<!live )(?<!living )(?<!future )(?<!retirement )(?<!settle )\b(?:in|from) (?:\w+ )?exile\b|\b(?:after|since|during|decades of|years of|his|her|their own) exile\b|\b(?:went|fled|gone|escaped|forced) into exile\b|"
    r"\bexilio (?:cuban[oa]|historico|anticastrista|miamense|venezolano|de miami|en miami|en florida|de cuba)\b|\b(?:lider(?:es)?|figuras?|voces|sectores|comunidad|organizaciones|prensa|medios|radio|activistas?|opositor(?:es)?|congresistas?|parte) del exilio\b|"
    r"(?<!vivir )(?<!vida )\b(?:desde|en) el exilio\b|\bal exilio (?:cubano|en miami|desde)\b|\bel exilio (?:celebra|pide|reacciona|aplaude|exige|espera|teme|critica|apoya|rechaza)\w*|\b(?:huyo|partio|salio|marcho|fue) al exilio\b|\bsu exilio\b|"
    r"кубинск\w+ эмигра\w+|в изгнании|в эмиграции|流亡(?:者|社区|人士|群体)")

_EXILE = (r"(?:\bexile\b|\bexilio\b|\bsafe passage\b|\bpolitical asylum\b|\basylum\b|\brefuge\b|\brefugio\b|\basilo\b|\bsalida segura\b|\bsalvoconductos?\b|\bexilios?\b|изгнани\w*|убежищ\w*|эмиграци\w*|流亡|庇护)")
_OFFER = (r"(?:\b(?:offer(?:s|ed|ing)?|accept(?:s|ed|ing)?|propos\w+|press(?:es|ed|ing)?|pressur\w+|push(?:es|ed|ing)?|urg(?:es|ed|ing)|tell|tells|told|demand\w*|choose|choice|deal|terms|ultimatum|must|option|guarantee\w*|refus\w+|reject\w*|spurn\w*|"
          r"go(?:es|ing)? into|leave (?:\w+ )?for|agree\w*|negotiat\w+|considers?|weighs?|mull\w*|deadline|"
          r"ofrec\w+|oferta\w*|acept\w+|propone\w*|propuso|propuesta|presion\w*|exig\w+|ultimatum|debe\w*|opcion|garanti\w+|rechaz\w+|negoci\w+|plante\w+|irse al|marcharse al|salir al|elegir|"
          r"oferec\w+|aceit\w+|propos\w+)\b|предлож\w*|предлага\w*|соглас\w*|принят\w*|принял\w*|ультиматум\w*|требу\w*|отказ\w*|提议|提出|接受|要求|最后通牒|选择|拒绝)")
# "Exile or invasion", "el exilio o la fuerza".
_OR = r"(?:\bor\b|\bo\b|\bou\b|\bor else\b|或|или)"
_NEAR = r"[^\n]{0,70}?"
_BOUND = _c(_OFFER + _NEAR + _EXILE + r"|" + _EXILE + _NEAR + _OFFER + r"|" + _EXILE + r"(?: [\w'-]+){0,4} " + _OR)

_LEADER = _c(
    r"\braul castro\b(?!'s? (?:daughter|son|grandson|brother|sister|niece|nephew))|\braul guillermo\b|\brodriguez castro\b|\bthe castros\b|\blos castro\b|\bcastro (?:family|brothers)\b|\bcastros?'s? (?:family|grandson)\b|\b(?:familia|clan) castro\b|\bnieto de (?:raul )?castro\b|"
    r"(?<!fidel )(?<!mariela )(?<!daughter of )(?<!hija de )(?<!hijo de )(?<!alina )(?<!anti-)(?<!antonio )(?<!joaquin )(?<!julian )\bcastro\b(?!'s? (?:daughter|son|sister|niece|critic|regime|era|revolution|opponent|cuba))(?!-era| critics?| opponents?)|"
    r"(?<!under )(?<!bajo )\bdiaz[- ]canel\b(?! (?:critics?|opponents?))|\bcuban (?:leaders?|leadership|president|rulers?|officials|regime|elite|top brass|generals|government)\b|\b(?:cuba|havana)'s (?:\w+ )?(?:leaders?|leadership|rulers?|president|government)\b|\bleaders? (?:of|in) (?:cuba|havana)\b|"
    r"\b(?:lideres|lider|dirigentes|dirigencia|gobernantes?|jerarcas|altos cargos|presidente|gobierno|regimen|funcionarios) (?:cuban[oa]s?|de cuba|de la habana|castrista)\b|\bcupula\b|"
    r"(?<!фидел)(?<!фиделя )(?<!фидель )кастро|диас-канел\w*|кубинск\w+ (?:руководств\w*|лидер\w*|власт\w*)|古巴(?:领导人|领导层|高层)|迪亚斯-卡内尔|劳尔")
_THEM = _c(r"\b(?:them|they|their|him|he|both|ellos|les|le|ambos|sus familias)\b")
# Somebody else: the one closest to the word "exile" is the one it is about.
_OTHERS = _c(
    r"\b(?:doctors?|medics|migrants?|refugees?|dissidents?|activists?|opponents?|prisoners?|artists?|athletes?|players?|journalists?|soldiers|sailors|defectors?|families of|children|cubans|venezuelans?|maduro|machado|"
    r"medicos?|migrantes?|refugiad\w+|disidentes?|activistas?|opositor\w*|pres[oa]s?|artistas?|deportistas?|periodistas?|militares|soldados|desertores?|ninos|cubanos|venezolanos?|врач\w*|мигрант\w*|диссидент\w*|мадуро|医生|移民|马杜罗)\b")
# Havana as the one that offers: "Diaz-Canel offers asylum to Maduro".
_HAVANA_OFFERS = _c(r"(?:\bdiaz[- ]canel|\braul castro|\bcastro|\bcuban (?:government|president|leaders?|regime)|\bcuba|\bhavana|\bla habana|\b(?:gobierno|regimen) cubano) (?:\w+ )?(?:offers|grants|gives|ofrece|ofrecio|concede|concedio|otorga|forces|fuerza|obliga)\b")
_DENIAL = _c(r"\b(?:no|denies|denied|deny|never|without|false|fake|debunk\w*|niega\w*|nego|desmient\w+|desmintio|falso|falsa|sin|nunca) (?:[\w'-]+ ){0,5}?(?:offer\w*|exile|asylum|oferta\w*|ofrec\w*|exilio|asilo)\b")
_SENTENCE = re.compile(r"(?<=[a-z0-9)\"'\u00e0-\u024f]{3})[.!?]+(?:\s+|$)|[\n;|]+|(?<=[\u3002\uff01\uff1f])")


def _sentences(article):
    out = []
    for k in ('title', 'description', 'snippet'):
        text = re.sub(r'<[^>]+>', ' ', str(article.get(k) or '')).replace('&nbsp;', ' ').replace('&#39;', "'")
        out += [s for s in (_LIVES.sub(' ', x).strip() for x in _SENTENCE.split(_fold(text)) if x) if s]
    return out


def _about_a_leader(s, before):
    """True when the offer in this sentence goes to a leader of today."""
    m = _BOUND.search(s)
    if not m or _DENIAL.search(s) or _HAVANA_OFFERS.search(s):
        return False
    word = re.search(_fold(_EXILE), s)
    gap = lambda rx: min((max(x.start() - word.end(), word.start() - x.end(), 0) for x in rx.finditer(s)), default=None)
    ours, others = gap(_LEADER), gap(_OTHERS)
    if ours is None:
        return bool(others is None and _THEM.search(s) and _LEADER.search(before))
    return others is None or ours <= others


def is_offer(article):
    """True when the headline or the summary reports an offer of exile, or a demand to accept it, to Cuba's leaders."""
    rows = _sentences(article or {})
    return any(_about_a_leader(s, rows[i - 1] if i else '') for i, s in enumerate(rows))
