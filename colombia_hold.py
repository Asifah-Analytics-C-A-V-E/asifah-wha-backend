"""
colombia_hold.py -- Asifah Analytics -- WHA backend
v1.0.0 -- 26 December 2026
v1.1.0 -- 28 December 2026 -- the four events that take Colombia to L5
v1.2.0 -- 28 December 2026 -- a follow-up or a retelling of an attack on a leader is not a new attack

COLOMBIA'S LEVEL RULES

  Settled by the site owner (Dec 26 2026): a US strike in Colombia with the approval of
  the legitimate government is support. It never counts as US pressure.
  Proposed, for the site owner to confirm: the resting level and the rules below.

  RESTS AT L3. The army fights armed groups with about 29,000 members. In 2026
  the groups used explosive drones hundreds of times. A quiet news week does not
  end that war, so it does not lower the level. To rest at L2, change
  RESTING_LEVEL. The three L3 events below then set L3 by themselves.

  L3 EVENTS, when 2 or more outlets report one in the last 72 hours:
    mass     one attack kills 5 or more people, or hurts 20 or more
    leader   an attack on the president or another national leader
    week     attacks on 5 or more of the last 7 days
  UP TO L4, when 2 or more outlets report one of these in the last 72 hours:
    city     an armed group takes a city
    border   Colombian and Venezuelan forces fight each other
    us       the US strikes in Colombia without the government's approval
  L4 stays for 7 days after the newest such report.
  UP TO L5 (the site owner's rule, Dec 28 2026), when 2 or more outlets report one of these as done:
    us2      the US strikes a second time without the government's approval, or US troops land
             without it
    war      Colombian and Venezuelan forces fight for more than one day, or one side hits a city
    coup     the army takes power, or removes the president by force
    cities   armed groups hold two or more cities, or one department capital, for three days
  L5 also stays for 7 days after the newest such report. The shared level rule (level_gate.py) asks
  for one more sign, such as talk that has risen since last week or several active threads. Without
  it, the level is L4.
  DOWN TO L2, when both of these are true:
    truce    2 or more outlets report a ceasefire or peace deal with the ELN or
             the FARC dissidents
    quiet    then 30 days pass with no mass-casualty attack

A US STRIKE: WHO APPROVED IT?
  approved   the headlines say that Bogota approved, asked for or joined it. Support.
  against    the headlines say that Bogota did not approve it, or that Bogota
             protests. An attack on Colombia: L4 on 2 outlets.
  unclear    the headlines do not say. The page says so, and it is not L4.
  A US strike at sea or in Venezuela is not a strike in Colombia. A critic who is
  not in the government cannot withdraw Bogota's approval.

  The headline decides, never the article text and never a social post. A plan, a
  threat or a warning is not an event. On any error the resting level holds.
  haiti_hold.py is the pattern. No fetch, no AI call. One Redis record.

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

import re
from datetime import datetime, timedelta, timezone

import act_watch as W
import armed_groups as G
from haiti_hold import _backed, _day, _headline, _ts, fold

__version__ = '1.2.0'   # Dec 28 2026: a follow-up or a retelling of an attack on a leader is not a new attack

KEY = 'colombia:hold_state'
RESTING_LEVEL = 3
WINDOW_HOURS = 72
KEEP_L4_DAYS = 7
QUIET_DAYS = 30
CAMPAIGN_DAYS = 5
RECORD_TTL_HOURS = 24 * 400

REST = 'the army fights armed groups with about 29,000 members, and the groups attack in many parts of the country'


def _c(p):
    return re.compile(p, re.I)


_PLACES = (r"colombia\w*|bogota|medellin|\bcali\b|cucuta|ocana|catatumbo|norte de santander|arauca|saravena|tame|narino|pasto|tumaco|ipiales|cauca|popayan|buenaventura|"
           r"choco|quibdo|antioquia|bajo cauca|putumayo|caqueta|guaviare|guainia|vichada|bolivar department|sur de bolivar|cesar|tibu|el tarra|abrego|jamundi|villavicencio")
_HERE = _c(r"\b(?:" + _PLACES + r")\b")
_GROUP = (r"(?:\beln\b|national liberation army|ejercito de liberacion nacional|dissidents?|disiden\w+|\bfarc\b|\bemc\b|\bembf\b|segunda marquetalia|clan del golfo|gulf clan|\begc\b|"
          r"gaitanistas?|mordisco|calarca|rebels?|guerr?ill\w+|armed (?:groups?|men)|grupos? armados?|narcoterroristas?|paramilitar\w*)")
# Not an event: a plan, a threat, a demand, a doubt or history.
_HEDGE = _c(
    r"\?|\bcould\b|\bmay\b|\bmight\b|\bwould\b|\bwill\b|\bif\b|\bunless\b|\buntil\b|\bplan\w*|\bpropos\w*|\bcalls? (?:for|on)\b|\burg\w+|\bdemand\w*|\bseek\w*|\bconsider\w*|\bweigh\w*|"
    r"\bthreat\w*|\bvow\w*|\bwarn\w*|\bfear\w*|\brisk\w*|\bon the brink\b|\brumou?r\w*|\bfake\b|\btr(?:y|ies|ied|ying) to\b|\battempt\w*|\bfail\w*|\bfoil\w*|\brepel\w*|\bset to\b|\bready to\b|\bdebate\w*|"
    r"\banniversar\w*|\byears? (?:ago|after|since|on)\b|\b(?:19\d\d|20[01]\d|202[0-5])\b|\bsimulat\w*|\bexercise\w*|\bdrills?\b|"
    r"\bpodri\w*|\bsi\b|\bpide\w*|\bexig\w*|\bamenaz\w*|\badvier\w*|\bintent\w*|\bcuando\b|\bhasta\b|\baniversario\b|\bhace \w+ anos\b|\bbusca\w*|\bestudia\w*|\bplantea\w*|\bpropon\w*|\bsimulacro\w*|\bejercicios?\b|\btemor\w*|\briesgo\w*|\bfrustra\w*")
_DENY = _c(r"\bden(?:y|ies|ied)\b|\bniega\w*|\bnego\b|\bdesmiente\w*|\brule[sd]? out\b|\bdescarta\w*|\bfalse\b|\bfals[oa]\b")

# ── a city falls ──
_CITY = (r"(?:(?:the )?(?:city|cities|capital) of [a-z]+|[a-z]+ city|(?:la )?ciudad(?: de [a-z]+)?|capital(?: city)?|bogota|medellin|cali|cucuta|ocana|tumaco|buenaventura|popayan|pasto|quibdo|arauca city|"
         r"ciudad de arauca|villavicencio|florencia|mocoa|valledupar|barrancabermeja|bucaramanga|ipiales|jamundi|apartado|caucasia|riohacha|maicao|yopal|neiva|ibague|monteria|sincelejo|cartagena|barranquilla|santa marta)")
_TAKE = (r"(?:(?:have |has |had |han |ha )?(?:seiz(?:e|es|ed)|tak(?:e|es|en) (?:over|control of)|took (?:over|control of)|captur(?:e|es|ed)|overr[ua]n\w*|occup(?:y|ies|ied)|now (?:hold|control)s?|"
         r"toman?|tomaron|tomado|ocupan?|ocuparon|controlan|se tom(?:an|aron|o)|se apodera\w* de))")
_CITY_RX = [_c(_GROUP + r"(?:[\s,'-]+[\w'.-]+){0,3}?[\s,]+" + _TAKE + r"[\s,]+(?:el control de |control of |the |la |of |de )*" + _CITY + r"\b"),
            _c(r"\b" + _CITY + r"[\s,]+(?:has |have |is |was |cae |cayo |esta )?(?:falls?|fell|fallen|seized|captured|overrun|taken|cae|en manos|tomada|ocupada)\b[^?]{0,30}" + _GROUP)]
_NOT_CITY = _c(r"\bretak\w*|\bretook\b|\brecaptur\w*|\bregain\w*|\brecuper\w*|\bstreets?\b|\bcalles?\b|\broads?\b|\bvias?\b|\bbuses?\b|\btrucks?\b|\bprison\w*|\bcarcel\b|\bneighbou?rhoods?\b|\bbarrios?\b|\bcomunas?\b|\bterminal\b|\bpolice (?:post|station)\b|\bestacion\b|\bheadlines\b|\bextorsi\w+")

# ── Colombian and Venezuelan forces fight ──
_CO_F = r"(?:colombian (?:and venezuelan )?(?:troops|soldiers|army|forces|military|marines|police)|(?:tropas|soldados|militares|ejercito|fuerzas|uniformados) (?:de colombia|colombian[oa]s?)|colombia(?:'s)? (?:army|military|troops))"
_VE_F = r"(?:venezuelan (?:and colombian )?(?:troops|soldiers|army|forces|military|national guard|guards?)|(?:tropas|soldados|militares|ejercito|fuerzas|guardia nacional|guardias) (?:de venezuela|venezolan[oa]s?)|venezuela(?:'s)? (?:army|military|troops|national guard)|\bfanb\b)"
_BOTH = r"(?:(?:colombian and venezuelan|venezuelan and colombian) (?:troops|soldiers|forces|armies)|(?:tropas|soldados|militares|fuerzas|ejercitos) (?:de colombia y venezuela|colombian[oa]s y venezolan[oa]s|venezolan[oa]s y colombian[oa]s|de venezuela y colombia))"
_FIGHT = r"(?:clash(?:es|ed)?|exchange (?:of )?(?:fire|gunfire|shots)|trade (?:fire|shots)|open(?:s|ed)? fire on|fire(?:s|d)? on|fires? at|firefight|shoot(?:s|out)?|shot|shell(?:s|ed)|kill(?:s|ed)?|enfrentamientos?|se enfrentan?|se enfrentaron|combates?|tiroteo|disparan?|dispararon|atacan?|atacaron|matan?|mataron|choque armado)"
_NOT_BORDER = _c(r"\bjoint(?:ly)?\b|\btogether\b|\bconjunt\w+|\bcoordina\w*|\bcooperat\w*|\bfootball\b|\bfutbol\b|\bwar of\b|\bagainst (?:the )?(?:eln|rebels|dissidents|guerrillas)\b|\bcontra (?:el |las |la )?(?:eln|disidencias|guerrilla)\b|\beln\b|\bdisidenc\w*|\bguerrill\w*")

# ── a US strike in Colombia ──
_US = r"(?:\bus\b|\bu\.s\.|\busa\b|\bamericans?\b|\bunited states\b|\bpentagon\b|\bsouthcom\b|\bee\.? ?uu\b\.?|\beeuu\b|\bestados unidos\b|\bestadounidenses?\b|\bnorteamerican[oa]s?\b|\bcomando sur\b|\btrump\b)"
# "US tourist killed in Medellin" and "Trump attacks Petro" are not strikes, so killed,
# hit and attacked count only with a target of war behind them.
_TARGET = r"(?=(?:[\s,]+[\w'.-]+){0,4}?[\s,]+(?:eln|farc|rebels?|guerrill\w+|dissidents?|disiden\w+|camps?|campamentos?|clan|cartels?|narco\w*|targets?|objetivos?|commanders?|cabecillas?|labs?|laborator\w+)\b)"
_HIT = (r"(?:(?:air|drone|missile|military)[ -]?strikes?|airstrikes?|strikes?|struck|bomb(?:s|ed|ings?)?|raid(?:s|ed)?|missiles?|bombarde\w+|bombardeos?|incursion|ataques? (?:aereos?|con drones|militar(?:es)?)|"
        r"(?:hits?|attack(?:s|ed)?|kill(?:s|ed)?|ataques?|atac(?:a|an|o|aron)|abate\w*|abatio|matan?|mato|mataron)" + _TARGET + ")")
_US_HIT = [_c(_US + r"(?:'s)?(?:[\s,'-]+(?!backed\b|help|support|intelligence|aid\b|apoyo|with\b)[\w'.-]+){0,4}?[\s,-]+" + _HIT + r"\b"),
           _c(_HIT + r"(?:[\s,]+[\w'.-]+){0,3}?[\s,]+(?:by|from|de|por)(?: the| los| las| el)?[\s,]+" + _US)]
_ON_SOIL = _c(r"\b(?:in|inside|on|within|into|near|en|dentro de|sobre)(?: the| el| la| suelo| territorio| territory of)?(?:[\s,'-]+[\w'.-]+){0,3}?[\s,]+(?:" + _PLACES + r")\b|\bcolombian (?:soil|territory|camp|jungle|town|village)\b|\b(?:suelo|territorio) colombiano\b|\bstrikes? (?:on )?colombia\b|\bbombs? colombia\b|\bbombarde\w+ (?:a )?colombia\b|\battacks? colombia\b|\bataca (?:a )?colombia\b")
_ELSEWHERE = _c(r"\bboats?\b|\bvessels?\b|\bships?\b|\bspeedboats?\b|\bsubmarin\w*|\blanchas?\b|\bembarcaci\w+|\bbarcos?\b|\bbuques?\b|\bat sea\b|\ben el mar\b|\bcaribbean\b|\bcaribe\b|\bpacific\b|\bpacifico\b|\bvenez\w+|\bcaracas\b|\bapure\b|\bzulia\b|\btachira\b|\becuador\w*|\bmexic\w+|\biran\w*|\byemen\w*|\bcuba\w*"
                r"|\btariffs?\b|\baranceles?\b|\bvisas?\b|\bverbal\w*|\bcritic\w*|\bconsulate\b|\bembassy\b|\bembajada\b|\bdelegation\b|\bdelegaci\w+|\bbase\b|\bon us\b|\bcyber\w*|\bstrikes? (?:a |down |back)\b|\bstrikes? (?:trade )?deals?\b|\bhits? (?:out|record)\b|\bworkers?\b|\bunion\b|\bhuelga\b")
_GOV = r"(?:bogota|colombia(?:'s)?(?: government| president| senate| foreign ministry| foreign minister)?|de la espriella|colombian (?:government|president|senate|foreign ministry|authorities)|(?:el )?gobierno(?: colombiano| de colombia| nacional)?|cancilleria|(?:el )?senado|(?:the )?senate|presidente? (?:de colombia|colombiano|de la espriella))"
_YES = _c(r"\b(?:with|at|after|following|under)(?: the)?(?: full)? (?:approval|consent|permission|blessing|agreement|authori[sz]ation|request|invitation|go-ahead)(?: of| from)? ?(?:" + _GOV + r")?|\bwith (?:" + _GOV + r")(?:'s)? (?:approval|consent|permission|blessing|agreement|authori[sz]ation|go-ahead)\b"
          r"|\bat (?:" + _GOV + r")(?:'s)? (?:request|invitation)\b|\b(?:" + _GOV + r") (?:approv\w+|authori[sz]\w+|back(?:s|ed)|confirms? joint|thanks?|requested|agreed|autoriz\w+|aprob\w+|avala\w*|respald\w+|agradec\w+|solicit\w+)\b"
          r"|\bjoint(?:ly)?\b|\btogether with colombia\w*|\balongside colombia\w*|\b(?:in )?coordinat\w+ with (?:" + _GOV + r"|colombian)|\bconjunt\w+|\ben coordinacion con\b|\bcon (?:la )?(?:autorizacion|aprobacion|permiso|consentimiento|aval|el aval|visto bueno)\b|\ba (?:peticion|solicitud) de\b|\bus and colombian? (?:forces|troops)\b|\bcolombian and us\b")
# "without government approval", "without the consent of ...". The US Congress is not the government in Bogota.
_NO = _c(r"\bwithout (?:(?:the )?(?:" + _GOV + r")(?:'s)? |any |prior |its |their |the |a |an |local |national |official |formal |explicit |state |host |government(?:'s|al)? |colombian )*(?:approval|consent|permission|authori[sz]ation|notice|agreement|go-ahead|green light|knowledge)\b(?! (?:of|from|by) (?:the )?(?:us |american )?(?:congress|lawmakers))|"
         r"\bwithout (?:consulting|informing|telling|notifying|asking) (?:the )?(?:" + _GOV + r")|\bsin (?:consultar|informar|avisar|notificar) (?:a |al )?(?:" + _GOV + r")|\bunilateral\w*|\bunauthori[sz]ed\b|\b(?:never|not|did not) (?:been )?(?:approv\w+|authori[sz]\w+|consulted|informed)\b"
         r"|\bsin (?:la |el |ninguna |ningun |previa |previo |debida |debido |expresa |expreso |una |un |contar con |tener )*(?:autorizacion|aprobacion|permiso|aval|consentimiento|aviso|visto bueno|luz verde)\b(?! (?:de|del) (?:el )?(?:congreso|legislativo)(?: de (?:los |las )?(?:ee|estados)| estadounidense))|\bno autoriz\w+|\bno (?:fue|fueron) (?:autorizad\w+|consultad\w+|informad\w+)")
_PROTEST = _c(r"\b(?:" + _GOV + r")(?:[\s,]+\w+){0,2}?[\s,]+(?:condemns?|condemned|protests?|protested|denounces?|denounced|rejects?|rejected|summons?|recalls?|condena|condeno|protesta|protesto|rechaza|rechazo|denuncia|denuncio|repudia|llama a consultas)\b")
_CRITIC = _c(r"\bpetro\b|\bex-?president\w*|\bformer president\b|\bcepeda\b|\bopposition\b|\boposicion\b|\bpacto historico\b|\bngos?\b|\bong\b|\bactivists?\b|\bactivistas\b|\bsenator\b|\bsenador[a]?\b")
_SOVEREIGN = _c(r"\bviolat\w* (?:of )?(?:colombian? |its |our |the )?(?:\w+ )?sovereignty\b|\bviola\w* (?:de |a |la )*(?:la |nuestra )?soberania\b")

# ── a truce ──
_DEAL = _c(r"(?:\b(?:ceasefire|cease-fire|truce|peace (?:deal|agreement|accord))\b|\bcese al fuego\b|\balto el fuego\b|\btregua\b|\bacuerdo de paz\b)")
_SIGNED = _c(r"\b(?:sign(?:s|ed)?|agree[sd]?(?: to| on)?|begins?|began|takes? effect|took effect|reach(?:es|ed)?|announce[sd]?|starts?|firma\w*|acuerdan?|acordaron|pactan?|pactaron|entra en vigor|entro en vigor|inicia|comienza|anuncia\w*)\b")
_PARTY = _c(r"\beln\b|\bdissidents?\b|\bdisiden\w+|\bmordisco\b|\bcalarca\b|\bestado mayor central\b")
_BOTH_SIDES = _c(r"\b(?:" + _GOV + r")\b")
_NOT_DEAL = _c(r"\bend(?:s|ed)?\b|\bbreak\w*|\bbroke\w*|\bviolat\w*|\bcollaps\w*|\bsuspend\w*|\breject\w*|\bno (?:habra|hay|christmas)\b|\bsin (?:tregua|acuerdo)\b|\brompe\w*|\brechaza\w*|\btermina\w*|\bfin (?:de|del)\b|\bunilateral\w*|\bterritorial dispute\b|\bbetween (?:the )?eln and\b|\bentre el eln y\b")

# ── a national leader ──
_LEADER = r"(?:de la espriella|(?:the |el |colombian |colombia's )?president(?:e|ial)?(?! petro)|vice ?president\w*|jose manuel restrepo|(?:defen[cs]e|interior|foreign) minister|ministr[oa] de(?:l)? (?:defensa|interior)|jorge mora)"
_LEADER_RX = [_c(r"\b(?:attack|attempt|assassination attempt|drone attack|bomb|atentado|ataque|explosive|dron(?:es)?)\b[^?]{0,45}?\b(?:on|against|targeting|targets?|aimed at|contra|dirigido (?:a|contra)|near|cerca de(?:l)?|hacia)\b[^?]{0,30}?\b" + _LEADER),
              _c(_LEADER + r"\b(?:'s (?:helicopter|convoy|motorcade|plane))?[^?]{0,30}?\b(?:survives?|survived|escapes?|escaped|targeted|attacked|shot|wounded|killed|sobrevive|sale ileso|salio ileso|ileso|herido|asesinado|victima de (?:un )?atentado)\b")]
_NOT_LEADER = _c(r"\bverbal\w*|\bcritic\w*|\bopposition attacks\b|\bvows?\b|\bpromet\w*|\bcondemn\w*|\bcondena\w*|\border(?:s|ed)?\b|\bordena\w*|\binvestiga\w*|\bcaptur\w*|\barrest\w*|\bcarcel\b|\bjail\w*|\bprison\b|\bextradi\w*|\bcharged\b|\bimputa\w*|\bsays?\b|\bdice\b|\bfiscal\w*")

# Dec 28 2026: a follow-up is not a new attack. On Dec 27 and 28 the leader line lit again from
# "Colombia Deploys Troops After Drone Attack Targeting President" and from a spokesman who blamed
# FARC dissidents for the Pasto attack. Both tell of the attack of Dec 9.
#   * The leader is the one hurt, killed or who escaped: that is the attack itself, whatever
#     follows "after" ("Colombian president killed after bomb attack in Cali").
#   * Otherwise a headline that tells what came after an attack ("after", "tras"), who did it
#     ("blames", "atribuye", "culprits") or what was offered for them ("reward") is a follow-up,
#     unless "second", "new" or "another" stands beside the attack word.
#   * An attack already known (KNOWN_LEADER_ATTACKS, and each attack that two outlets confirmed,
#     saved by state()) is old news once 7 days have passed: a headline that names its place is a
#     retelling, unless it says that the attack is a new one. After 60 days the place is forgotten.
# "Assassination attempt" is an event, not a hedge.
_ATTEMPT = _c(r"\bassassination attempts?\b|\battempts? on (?:the )?(?:[\w'-]+ )?(?:life|president\w*)\b|\bintentos? de (?:asesinato|magnicidio)\b")
_VICTIM = _c(_LEADER + r"\b(?:'s (?:helicopter|convoy|motorcade|plane|car))?[^?]{0,20}?\b(?:survives?|survived|escapes?|escaped|wounded|injured|hurt|killed|dies|died|dead|"
             r"shot|unhurt|unharmed|sobrevive|sobrevivio|sale ileso|salio ileso|ilesos?|ilesa|herid[oa]s?|muere|murio|asesinad[oa])\b")
_FOLLOW_UP = _c(r"\b(?:after|following|in the wake of|tras|despues de(?:l)?|luego de(?:l)?)\b(?: (?:the|a|an|el|la|un|una|los|las))?(?: [\w'-]+){0,2}? "
                r"(?:attacks?|attempts?|assassination attempts?|bombings?|atentados?|ataques?)\b"
                r"|\battribut\w*|\batribu\w*|\bblam\w*|\bculpa\w*|\bculprits?\b|\bperpetrators?\b|\bresponsabiliza\w*|\bresponsible for\b|\bresponsables?\b"
                r"|\bautores?\b|\bmanhunt\b|\bhunt\w*|\brewards?\b|\brecompensa\w*|\bdetails?\b|\bdetalles?\b")
_NEW_ATTACK = _c(r"\b(?:second|third|another|new|fresh|otro|otra|nuevo|nueva|segundo|segunda|tercer\w*)\s+(?:(?:drone|bomb|car[- ]bomb|explosive|armed|gun)\s+)?"
                 r"(?:attacks?|assassination attempts?|bombings?|atentados?|ataques?)\b|\b(?:atentados?|ataques?)\s+(?:con dron(?:es)?\s+)?(?:nuevos?|de nuevo)\b|\bagain\b|\bde nuevo\b")
# The attacks on a leader that the page already knows: (day, places named in its reports).
KNOWN_LEADER_ATTACKS = (('2026-12-09', ('pasto',)),)          # the drone attack on the president's helicopter
OLD_AFTER_DAYS = 7
FORGET_AFTER_DAYS = 60
_saved_attacks = []                                            # filled by state() from Redis


def _places(t):
    return sorted({m.group(0) for m in _HERE.finditer(t) if not m.group(0).startswith('colombia')})


def _retelling(t, now):
    """True when the headline names the place of a leader attack that is 7 to 60 days old."""
    for day, places in tuple(KNOWN_LEADER_ATTACKS) + tuple(_saved_attacks):
        try:
            d = datetime.fromisoformat(str(day)[:10]).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        age = now - d
        if timedelta(days=OLD_AFTER_DAYS) < age <= timedelta(days=FORGET_AFTER_DAYS) and any(
                re.search(r"\b%s\b" % re.escape(p), t) for p in places):
            return True
    return False

def us_strike(title):
    """'approved', 'against', 'unclear' or None: does this headline report a US strike
    in Colombia, and does it say whether Bogota approved it? Pure."""
    t = fold(title)
    if _HEDGE.search(t) or _ELSEWHERE.search(t):
        return None
    hit = any(rx.search(t) for rx in _US_HIT)
    if not hit:
        return None
    no = bool(_NO.search(t)) or (not _CRITIC.search(t) and bool(_PROTEST.search(t) or (_SOVEREIGN.search(t) and _BOTH_SIDES.search(t))))
    if not (_ON_SOIL.search(t) or (no and _HERE.search(t))) or (_DENY.search(t) and not no):
        return None
    if no:
        return 'against'
    return 'approved' if _YES.search(t) else 'unclear'


def city(title):
    t = fold(title)
    return bool(_HERE.search(t) or re.search(r"\beln\b|clan del golfo", t)) and not _HEDGE.search(t) and not _DENY.search(t) and not _NOT_CITY.search(t) and (any(rx.search(t) for rx in _CITY_RX) or _more_cities(title))


def border(title):
    t = fold(title)
    if _HEDGE.search(t) or _DENY.search(t) or _NOT_BORDER.search(t):
        return False
    if re.search(_BOTH + r"[^?]{0,40}\b" + _FIGHT + r"\b", t) or re.search(r"\b" + _FIGHT + r"\b[^?]{0,30}(?:between|entre)[^?]{0,20}" + _BOTH, t):
        return True
    return bool(re.search(_CO_F + r"[^?]{0,30}\b" + _FIGHT + r"\b[^?]{0,40}" + _VE_F, t) or re.search(_VE_F + r"[^?]{0,30}\b" + _FIGHT + r"\b[^?]{0,40}" + _CO_F, t)
                or re.search(r"\b" + _FIGHT + r"\b[^?]{0,25}(?:between|entre)[^?]{0,15}(?:" + _CO_F + r"[^?]{0,15}" + _VE_F + '|' + _VE_F + r"[^?]{0,15}" + _CO_F + ')', t))


def leader(title, now=None):
    t = _ATTEMPT.sub('atentado', fold(title))
    if not (_HERE.search(t) or 'espriella' in t) or _HEDGE.search(t) or _DENY.search(t) or G._OLD.search(t) or _NOT_LEADER.search(t):
        return False
    victim = bool(_VICTIM.search(t))
    new = bool(_NEW_ATTACK.search(t))
    if not victim and not new and _FOLLOW_UP.search(t):
        return False                                  # what came after an attack, or who did it
    if not (victim or any(rx.search(t) for rx in _LEADER_RX)):
        return False
    return new or not _retelling(t, now or datetime.now(timezone.utc))


def mass(title):
    return bool(_HERE.search(fold(title))) and G.mass_casualty(title)


def truce(title):
    t = fold(title)
    return bool(_DEAL.search(t) and _SIGNED.search(t) and _PARTY.search(t) and _BOTH_SIDES.search(t)) and not (_HEDGE.search(t) or _DENY.search(t) or _NOT_DEAL.search(t))


# ── up to L5 ──
_BAR5 = _c(r"\banniversar\w*|\baniversario\b|\brojas pinilla\b|\b1953\b|\bblando\b|\bsoft coup\b|\bself-coup\b")
_AGAIN = _c(r"\b(?:second|another|again|new|fresh|third|more|further|segund[oa]|otr[oa]|nuev[oa]s?|de nuevo|otra vez|tercer[oa]?|mas)\b")
_US_FORCE = (_US + r"(?:'s)? (?:(?:army|military|navy|special|ground|combat|marine|airborne) ){0,2}?(?:troops|soldiers|marines|forces|commandos|paratroopers)|(?:tropas|soldados|marines|infantes de marina|fuerzas(?: especiales)?|comandos) "
             r"(?:de (?:los |las )?)?(?:ee\.? ?uu\.?|eeuu|estados unidos|estadounidenses|norteamerican[oa]s)")
_LAND = r"(?:land(?:s|ed)?|invad(?:e|es|ed)|storm(?:s|ed)?|enter(?:s|ed)?|cross(?:es|ed)? into|deploy(?:s|ed)?|arriv(?:e|es|ed)|desembarcan?|desembarcaron|invaden?|invadieron|seiz(?:e|es|ed) (?:[\w'-]+ ){0,2}?(?:port|airport|base|town|city|bridge|island)|entran?|entraron|ingresan|ingresaron|llegan|llegaron)"
_LAND_RX = [_c(r"(?:" + _US_FORCE + r")(?: (?:have|has|han))?(?: [\w'-]+){0,2}? " + _LAND + r"\b"), _c(_US + r"(?:'s)? (?:invades?|invaded|invade|invadio|lands? troops|landed troops|sends? troops|sent troops|envia tropas|envio tropas)\b"),
            _c(r"\binvasion (?:of colombia|a colombia|de colombia)\b")]
_INVADES = _c(r"\binvad\w+|\binvasion\b|\bseiz\w+")
_CO_CITY = r"(?:cucuta|arauca|maicao|riohacha|puerto carreno|bogota|medellin|cali|barranquilla|valledupar|ocana|bucaramanga|colombian (?:border )?city|ciudad (?:fronteriza )?colombiana)"
_VE_CITY = r"(?:san cristobal|maracaibo|caracas|san antonio del tachira|barinas|merida|valencia|venezuelan (?:border )?city|ciudad (?:fronteriza )?venezolana)"
_VE_ANY = r"(?:venezuela(?:n|'s)?|venezolan[oa]s?|caracas|maduro|" + _VE_F + ")"
_CO_ANY = r"(?:colombia(?:n|'s)?|colombian[oa]s?|bogota|" + _CO_F + ")"
_FIRE = r"(?:air ?strikes?|strikes?|missiles?|jets?|warplanes|artillery|rockets?|drones?|shells?|shelling|bombs?|troops|forces|army|ataques? aereos?|misiles?|aviones|cazas|artilleria|cohetes|bombardeos?|tropas|ejercito|fuerzas)"
_STRIKES = r"(?:hits?|strikes?|struck|bomb(?:s|ed)?|shell(?:s|ed)|pound(?:s|ed)?|attack(?:s|ed)?|impactan?|impactaron|golpean?|golpearon|bombardean?|bombardearon|bombardeo|atacan?|atacaron|alcanzan?)"
_HIT_RX = [_c(p) for who, there in ((_VE_ANY, _CO_CITY), (_CO_ANY, _VE_CITY)) for p in (
    r"\b" + who + r"(?:'s)? (?:[\w'-]+ ){0,2}?" + _FIRE + r" (?:[\w'-]+ ){0,2}?" + _STRIKES + r" (?:[\w'-]+ ){0,4}?" + there + r"\b",
    r"\b" + _FIRE + r" (?:de |by |from )?" + who + r" (?:[\w'-]+ ){0,2}?(?:" + _STRIKES + r"|on|en|contra|sobre) (?:[\w'-]+ ){0,4}?" + there + r"\b",
    r"\b" + who + r" (?:bombs|bombed|bombardea|bombardeo|shells|shelled) (?:[\w'-]+ ){0,2}?" + there + r"\b")]
_NOT_HIT = _c(r"\beln\b|\bcamps?\b|\bcampamentos?\b|\bguerr?ill\w*|\bdisiden\w*|\bdissident\w*|\brebels?\b|\bus\b|\bee\.? ?uu\b|\beeuu\b|\bestados unidos\b|\bverbal\w*|\bcritic\w*|\btariff\w*|\baranceles\b|\bfutbol\b|\bfootball\b|\bgoal\b|\bprotest\w*|\bearthquake\b|\btrade\b|\bpolice\b|\bpolicia\b")
_ARMY = r"(?:colombia(?:n|'s)? (?:army|military|armed forces|generals|troops|soldiers)|(?:the )?(?:army|military|armed forces|generals)|(?:las |los )?(?:fuerzas militares|fuerzas armadas|militares|generales|ejercito)(?: (?:de colombia|colombian[oa]s?))?)"
_COUP_RX = [_c(_ARMY + r" (?:have |has |han |ha )?(?:seiz(?:e|es|ed)|tak(?:e|es|en)|took|assum(?:e|es|ed)|toman?|tomaron|tomado|asumen|asumieron|se toman|se tomaron) (?:over |el |full |control del? )*(?:power|poder|government|gobierno|country|pais|control of (?:the )?(?:government|country|presidential palace))\b"),
            _c(_ARMY + r" (?:have |has |han |ha )?(?:oust(?:s|ed)?|overthrow(?:s|n)?|overthrew|topple[sd]?|depose[sd]?|remove[sd]?|arrest(?:s|ed)?|detain(?:s|ed)?|derrocan?|derrocaron|deponen|depusieron|destituyen|destituyeron|detienen|detuvieron|arrestan|arrestaron) (?:a |al |the |el |colombia's |colombian )*(?:president\w*|de la espriella|head of state|gobierno|government)\b(?! (?:of|de|del) (?!colombia|the republic|la republica|la espriella))"),
            _c(r"(?:president\w*|de la espriella) (?:[\w'-]+ ){0,3}?(?:ousted|overthrown|toppled|deposed|removed|derrocado|depuesto) (?:in|by|after|por|en|tras) (?:an? |un |una |the |el |los |las )*(?:military |army |militar )?(?:coup|army|military|golpe de estado|golpe militar|militares|ejercito|fuerzas (?:militares|armadas))\b"),
            _c(r"\b(?:coup|golpe de estado|golpe militar) (?:in|en) (?:colombia|bogota)\b(?=.{0,60}\b(?:oust|overthr|topple|depos|remov|seiz|take|took|derroc|depon|depues|toma|president|army|military|militares)\w*)"),
            _c(r"\bmilitary coup (?:ousts|topples|removes|overthrows) (?:colombia's |colombian |the )?(?:president|government|de la espriella)")]
_NOT_COUP = _c(r"\bvenez\w+|\bperu\w*|\becuador\w*|\bbolivia\w*|\bbrasil\w*|\bbrazil\w*|\bniger\b|\bmali\b|\bex-?president\w*|\bformer president\b|\bexpresident\w*|\bpetro\b|\bcontrol of (?:a |the )?(?:town|city|road|area)\b|\baccus\w*|\bacusa\w*|\bdenunci\w*|\bterritori\w*|\belectric\w*|\bcommander\b|\bcouncil\b")
_CAPITALS = (r"bogota|medellin|cali|cucuta|popayan|pasto|quibdo|arauca|villavicencio|florencia|mocoa|valledupar|bucaramanga|riohacha|yopal|neiva|ibague|monteria|sincelejo|cartagena|barranquilla|santa marta|puerto carreno|inirida|mitu|leticia|"
             r"san jose del guaviare|armenia|pereira|manizales|tunja")
_NAMED = _c(r"\b(?:" + _CAPITALS + r"|ocana|tumaco|buenaventura|jamundi|ipiales|barrancabermeja|apartado|caucasia|maicao|tame|saravena|tibu)\b")
_IS_CAPITAL = _c(r"^(?:" + _CAPITALS + r")$")
_TWO = _c(r"\b(?:two|three|four|five|several|dos|tres|cuatro|cinco|varias) (?:colombian |\w+ )?(?:cities|ciudades)\b")
_STILL = _c(r"\b(?:third|fourth|fifth|sixth|tercer|cuarto|quinto|sexto) (?:straight |consecutive )?(?:day|dia)\b|\bfor (?:three|four|five|six|seven|several|\d+) days\b|\b(?:hace|durante|por|lleva) (?:tres|cuatro|cinco|seis|siete|varios|\d+) dias\b|\bfor (?:a|one|two) weeks?\b|\b(?:una|dos) semanas?\b|\b(?:tres|cuatro|cinco|seis|siete) dias (?:seguidos|consecutivos)\b|\b(?:three|four|five|six|seven) (?:straight|consecutive) days\b|\b(?:day|dia) (?:three|four|five|six|tres|cuatro|cinco|seis|[3-9])\b")
_DAY_TWO = _c(r"\b(?:second|third|fourth|fifth|segundo|tercer|cuarto|quinto) (?:straight |consecutive )?(?:day|dia)\b|\bfor (?:two|three|four|five|several|\d+) days\b|\b(?:dos|tres|cuatro|cinco|varios|\d+) dias (?:de|seguidos)\b|\bfor days\b|\b(?:one|two|a) weeks?\b")
_HOLD = _c(_GROUP + r"(?:[\s,'-]+[\w'.-]+){0,3}?[\s,]+(?:still |now |all )?(?:hold|holds|held|control|controls|controlled|controlan?|dominan?|mantienen?|ocupan?)[\s,]+(?:el control de |control of |the |la |las |of |de |city of |ciudad de )*(?:" + _CITY + r"|(?:two|three|several|dos|tres|varias) (?:\w+ )?(?:cities|ciudades))\b|" + _GROUP + r"(?:[\s,'-]+[\w'.-]+){0,3}?[\s,]+" + _TAKE + r" (?:the |of |de )?(?:two|three|several|dos|tres|varias) (?:\w+ )?(?:cities|ciudades)\b")
# The department capitals that the lists above leave out. Arauca is a city and a department, so the word must stand alone: "ELN holds Arauca for third day".
_ARAUCA = r"arauca(?=\W*$|[,;:.]| (?:for|por|since|desde|durante|hace|after|tras|as|and|y|city|despite|while|mientras|amid)\b)"
_MORE = r"(?:" + _ARAUCA + r"|puerto carreno|inirida|mitu|leticia|san jose del guaviare|pereira|manizales|tunja|armenia(?=.{0,80}\bcolombia))"
_STAY = r"(?:remains? |still |stays? |is |are |sigue |siguen |continua |permanece |esta )*"
_HOLD_MORE = [_c(_GROUP + r"(?:[\s,'-]+[\w'.-]+){0,3}?[\s,]+(?:still |now )?(?:hold|holds|held|occup(?:y|ies|ied)|seiz(?:e|es|ed)|captur(?:e|es|ed)|tak(?:e|es) (?:over|control of)|took (?:over|control of)|overr[ua]ns?|mantienen?|ocupan?|ocuparon|toman?|tomaron|se tom(?:an|aron|o))[\s,]+(?:el control de |control of |the |la |of |de |city of |ciudad de )*" + _MORE + r"\b"),
              _c(r"\b(?:" + _CITY + "|arauca|" + _MORE + r")[\s,]+" + _STAY + r"under (?:the )?(?:full )?" + _GROUP + r" (?:control|rule)\b"),
              _c(r"\b(?:" + _CITY + "|arauca|" + _MORE + r")[\s,]+" + _STAY + r"(?:under the control of |in (?:the )?(?:hands|control) of |held by |controlled by |en (?:manos|poder) del? |bajo (?:el )?control del? )(?:the |el |la |los )?" + _GROUP)]
# "ELN controls Arauca" is how the news speaks of influence there. With a count of days it is a city that is held.
_CONTROL_MORE = _c(_GROUP + r"(?:[\s,'-]+[\w'.-]+){0,3}?[\s,]+(?:still |now )?(?:controls?|controlled|controlan?|dominan?)[\s,]+(?:the |la |city of |ciudad de )*" + _MORE + r"\b")
_ARMED_STRIKE = _c(r"\barmed strikes?\b|\bparo armado\b|\bhostages?\b|\brehen\w*")
_RETAKEN = _c(r"\b(?:retak(?:e|es|en)|retook|recaptur\w*|regain(?:s|ed)?|recuper(?:a|an|o|aron)|retoma\w*)\b")


def _plain(title):
    """No doubt, plan, denial or look back, and no one side's claim. The words are English or Spanish."""
    title = re.sub(r"(?i)^(\W*(?:[\w.'-]+ ){0,3}?(?:coup|golpe de estado|golpe militar|combates|guerra|war|fighting)(?: [\w.'-]+){0,4}):", r"\1,", W.flat(title))     # a topic before a colon, not a speaker
    t = fold(title)
    return '' if _HEDGE.search(t) or _DENY.search(t) or _BAR5.search(t) or not W.told_as_done(title, trust=None, dateline=r"colombia|bogota|urgente|ultima hora|en vivo|cucuta") or re.search(
        r"\b(?:segun|dice|dicen|afirma\w*|asegura\w*|denuncia\w*|reclama\w*|acusa\w*|presunt\w+|supuest\w+|al parecer)\b", t) else t


def us_second(title):
    """A second US strike without Bogota's approval, or US troops that land without it."""
    t = _plain(title)
    if not t:
        return ''
    if us_strike(title) == 'against' and _AGAIN.search(t):
        return 'strike'
    if any(rx.search(t) for rx in _LAND_RX) and _HERE.search(t) and not _YES.search(t) and not _ELSEWHERE.search(re.sub(r"\bbase\b", ' ', t)) and not re.search(r"\b(?:drill|exercise|training|help|support|advis\w+|ayuda|apoyo|entrenamiento|humanitari\w*|visit\w*|leave|left|withdraw\w*)\b", t):
        if _NO.search(t) or _INVADES.search(t) or (not _CRITIC.search(t) and _PROTEST.search(t)):
            return 'land'
    return ''


def city_hit(title):
    """A Colombian or Venezuelan city hit by the other side's forces."""
    t = _plain(title)
    return 'hit' if t and not _NOT_HIT.search(t) and any(rx.search(t) for rx in _HIT_RX) else ''


def war(title):
    """The two armies fight. Two outlets, and reports more than one day apart (act_watch.py)."""
    t = _plain(title)
    return 'fight' if t and (border(title) or (not _NOT_BORDER.search(t) and re.search(_BOTH + r" (?:[\w'-]+ ){0,2}?(?:fight|fought|battle|fighting|combaten|luchan|pelean)\b", t))) else ''


def coup(title):
    t = _plain(title)
    return 'coup' if t and (_HERE.search(t) or 'espriella' in t) and not _NOT_COUP.search(t) and any(rx.search(t) for rx in _COUP_RX) else ''


def _more_cities(title):
    """An armed group took or holds one of the capitals in _MORE, told as done."""
    t = _plain(title)
    return bool(t) and not _NOT_CITY.search(t) and not _ARMED_STRIKE.search(t) and any(rx.search(t) for rx in _HOLD_MORE)


def held_city(title):
    """The name of the city that an armed group took or holds, 'two' for two or more, or ''."""
    t = _plain(title)
    if not t or _NOT_CITY.search(t) or _ARMED_STRIKE.search(t):
        return ''
    if not (city(title) or _HOLD.search(t) or _more_cities(title) or (_STILL.search(t) and _CONTROL_MORE.search(t))):
        return ''
    if _TWO.search(t):
        return 'two'
    m = _NAMED.search(t)
    return m.group(0) if m else ''


def _city_over(title):
    t = fold(title)
    m = _NAMED.search(t)
    return m.group(0) if m and _RETAKEN.search(t) and not _HEDGE.search(t) and not _DENY.search(t) else ''


RULES5 = [{'id': 'coup', 'says': coup}, {'id': 'land', 'says': lambda t: us_second(t) == 'land'}, {'id': 'us2', 'says': lambda t: us_second(t) == 'strike'}, {'id': 'hit', 'says': city_hit},
          {'id': 'war', 'says': war, 'hours': 24, 'longer': lambda t: bool(_DAY_TWO.search(fold(t)))},
          {'id': 'cities', 'says': held_city, 'hours': 72, 'longer': lambda t: bool(_STILL.search(fold(t))), 'over': _city_over}]
SAYS5 = {
    'coup': 'The army took power in Colombia, or removed the president by force.',
    'land': 'US troops landed in Colombia without the approval of the government in Bogot\u00e1.',
    'us2': 'The US struck a second time in Colombia without the approval of the government in Bogot\u00e1.',
    'hit': 'Colombian or Venezuelan forces hit a city on the other side.',
    'war': 'Colombian and Venezuelan forces have fought for more than one day.',
    'cities': 'Armed groups have held two or more cities, or a department capital, for three days.'}
WHY5 = {
    'coup': 'The peace deal of 2016 is at risk, and Washington loses its main partner against drugs.',
    'land': 'Colombia is attacked by its closest partner, and Latin America splits over the US.',
    'us2': 'Colombia is attacked by its closest partner, and Latin America splits over the US.',
    'hit': 'Millions of migrants are between the two armies, and it is a war between two states.',
    'war': 'Millions of migrants are between the two armies, and it is a war between two states.',
    'cities': 'The state has lost control of them, and the war can cross into Venezuela and Ecuador.'}
RULE5 = ('L5 needs one of these, reported as done by two or more outlets: the US strikes a second time or lands troops without Bogot\u00e1\u2019s approval, Colombian and Venezuelan forces fight for more than one day or hit a city, '
         'the army takes power, or armed groups hold two or more cities, or one department capital, for three days. It also needs a second sign, such as talk that has risen since last week.')


def top_event(articles, redis_get, redis_set, now=None):
    """The event that takes Colombia to L5 now, or None (act_watch.py keeps the record)."""
    rows = W.watch('colombia', RULES5, articles, redis_get, lambda k, v, ttl: redis_set(k, v, ttl / 3600.0), now)
    towns = [e for e in rows if e['id'] == 'cities' and e['on']]
    for e in rows:
        if not e['on']:
            continue
        if e['id'] != 'cities':
            return e
        if e['name'] == 'two' or _IS_CAPITAL.search(e['name']) or len({t['name'] for t in towns}) >= 2:
            return e
    return None


SAYS = {
    'city': 'an armed group holds a city, and the state has lost control of it',
    'border': 'Colombian and Venezuelan forces fought each other',
    'us': 'the US struck in Colombia without the approval of its government',
}
SAYS_LEAD = {
    'city': 'An armed group took a city in Colombia.',
    'border': 'Colombian and Venezuelan forces fought each other.',
    'us': 'The US struck in Colombia without the approval of the government in Bogotá.',
}
L3_SAYS = {
    'mass': 'one attack killed 5 or more people, or hurt 20 or more',
    'leader': 'an attack was aimed at a national leader',
    'week': 'attacks were reported on %d of the last 7 days',
}


def read(articles, now=None):
    """What the headlines say, by rule. Pure: no Redis."""
    import banner_gate
    now = now or datetime.now(timezone.utc)
    out = {k: [] for k in ('city', 'border', 'us', 'us_ok', 'us_unclear', 'mass', 'leader', 'truce')}
    pairs = []
    for a in articles or []:
        if not isinstance(a, dict) or banner_gate.is_social(a):
            continue
        t = _headline(a)
        pairs.append((a, t))
        k = us_strike(t)
        if k:
            out[{'against': 'us', 'approved': 'us_ok', 'unclear': 'us_unclear'}[k]].append(a)
        for name, fn in (('city', city), ('border', border), ('mass', mass), ('leader', lambda x: leader(x, now)), ('truce', truce)):
            if fn(t):
                out[name].append(a)
    out['days'], out['day_outlets'] = G.attack_days([(a, t) for a, t in pairs if _HERE.search(fold(t)) or re.search(_GROUP, fold(t))], now, banner_gate._item_time)
    return out


def us_view(articles, now=None):
    """How the US line must read a strike this week: 'approved', 'against', 'unclear' or ''."""
    import banner_gate
    r = read(articles, now)
    now = now or datetime.now(timezone.utc)
    if r['us'] and _backed(r['us'], now):
        return 'against'
    fresh = lambda xs: [a for a in xs if banner_gate.is_fresh(a, 24 * 7, now)]
    if fresh(r['us_ok']):
        return 'approved'
    return 'unclear' if fresh(r['us_unclear']) or fresh(r['us']) else ''


def state(articles, redis_get, redis_set, now=None):
    """{'floor', 'reason', 'info', 'act'} for the engine's hold step."""
    now = now or datetime.now(timezone.utc)
    info = {'version': __version__, 'floor': RESTING_LEVEL, 'resting_level': RESTING_LEVEL, 'trigger': '', 'since': None, 'until': None, 'truce': None,
            'quiet_days': 0, 'quiet_days_needed': QUIET_DAYS, 'l3_events': [], 'attack_days': 0, 'us_strike': '', 'line': ''}
    out = {'floor': RESTING_LEVEL, 'reason': REST, 'info': info, 'act': None}
    try:
        record = redis_get(KEY)
        record = dict(record) if isinstance(record, dict) else {}
        _saved_attacks[:] = [(str(x.get('day')), tuple(x.get('places') or ())) for x in record.get('leader_attacks') or [] if isinstance(x, dict)]
        r = read(articles, now)
        info['us_strike'] = us_view(articles, now)
        info['attack_days'] = len(r['days'])

        # ── up to L4 ──
        four, four_last = str(record.get('four') or ''), _ts(record, 'four_last')
        for k in ('border', 'us', 'city'):
            hit = _backed(r[k], now) if r[k] else None
            if hit and (four_last is None or hit[0] > four_last or not four):
                newest, lead, outlets = hit
                if four != k or _ts(record, 'four_since') is None or (four_last and now - four_last > timedelta(days=KEEP_L4_DAYS)):
                    record['four_since'] = newest.isoformat()
                four, four_last = k, newest
                record['four_item'] = {'title': str(lead.get('title') or '')[:240], 'url': str(lead.get('url') or ''),
                                       'source': str(lead.get('source') or lead.get('outlet') or ''),
                                       'language': str(lead.get('language') or 'en')[:2], 'published': newest.isoformat()}
                record['four_outlets'] = outlets[:5]
                break
        if four and four_last and now - four_last > timedelta(days=KEEP_L4_DAYS):
            for f in ('four', 'four_last', 'four_since', 'four_item', 'four_outlets'):
                record.pop(f, None)
            four, four_last = '', None

        # ── this week's L3 events ──
        loud = _backed(r['mass'], now) if r['mass'] else None
        for k in ('mass', 'leader'):
            hit = (loud if k == 'mass' else _backed(r[k], now)) if r[k] else None
            if hit and k == 'leader':                    # remember where it happened, so a retelling is not new
                day, places = hit[0].date().isoformat(), _places(fold(_headline(hit[1])))
                saved_list = [x for x in record.get('leader_attacks') or [] if isinstance(x, dict) and x.get('day') != day]
                if places:
                    record['leader_attacks'] = (saved_list + [{'day': day, 'places': places}])[-10:]
            if hit:
                info['l3_events'].append({'id': k, 'says': L3_SAYS[k], 'title': str(hit[1].get('title') or '')[:200],
                                          'source': str(hit[1].get('source') or ''), 'url': str(hit[1].get('url') or ''), 'published': hit[0].isoformat()})
        if len(r['days']) >= CAMPAIGN_DAYS and len(r['day_outlets']) >= 2:
            info['l3_events'].append({'id': 'week', 'says': L3_SAYS['week'] % len(r['days'])})

        # ── down to L2 ──
        deal, last_loud, last_scan, gap = (_ts(record, k) for k in ('truce', 'last_loud', 'last_scan', 'gap_until'))
        hit = _backed(r['truce'], now) if r['truce'] else None
        if hit and deal is None:
            deal = hit[0]
        if loud and (last_loud is None or loud[0] > last_loud):
            last_loud = loud[0]
        if last_scan and now - last_scan > timedelta(hours=WINDOW_HOURS):
            gap = now                                    # no reading is not quiet
        if four:
            record.update(four=four, four_last=four_last.isoformat())
        for k, v in (('truce', deal), ('last_loud', last_loud), ('gap_until', gap), ('last_scan', now)):
            if v:
                record[k] = v.isoformat()
            else:
                record.pop(k, None)
        saved = redis_set(KEY, record, RECORD_TTL_HOURS)

        # ── up to L5 ── level_gate.py decides between L4 and L5 (raw is what the event reads by itself)
        five = top_event(articles, redis_get, redis_set, now)
        info['l5_rule'] = RULE5
        if five:
            item = five['item']
            info.update(floor=4, trigger=five['id'], since=five['since'], until=five['until'], outlets=five['outlets'], item=item, say=SAYS5[five['id']], l5_event=five)
            info['line'] = 'This counts until 7 days pass with no new report of it. The newest report is from %s.' % W.day(five['last'])
            out.update(floor=4, raw=5, reason=SAYS5[five['id']][0].lower() + SAYS5[five['id']][1:].rstrip('.'), event=dict(five, evidence='corroborated'),
                       act={'at': 5, 'say': SAYS5[five['id']] + ' ' + WHY5[five['id']], 'item': item, 'by': 'act_watch'})
            return out
        if four:
            until = four_last + timedelta(days=KEEP_L4_DAYS)
            info.update(floor=4, trigger=four, since=record.get('four_since'), until=until.isoformat(),
                        outlets=record.get('four_outlets') or [], item=record.get('four_item'), say=SAYS_LEAD[four])
            info['line'] = 'L4 stays until 7 days pass with no new report of this. The newest report is from %s.' % _day(four_last)
            out.update(floor=4, reason=SAYS[four], act={'at': 4, 'say': SAYS_LEAD[four], 'item': record.get('four_item') or {}})
            return out
        rest = RESTING_LEVEL
        if deal:
            since = max(t for t in (deal, last_loud, gap) if t)
            days = max(0, int((now - since).total_seconds() // 86400))
            info.update(truce=deal.isoformat(), quiet_since=since.isoformat(), quiet_days=days)
            if days >= QUIET_DAYS and saved is not False:
                rest = 2
                info['line'] = 'A truce holds, and %d days passed with no mass-casualty attack.' % days
                out['reason'] = 'armed groups are still in the country, even after a truce and %d quiet days' % days
            else:
                info['line'] = ('A truce is reported. The level can go to L2 after %d days with no mass-casualty attack. So far: %d.' % (QUIET_DAYS, days))
        elif RESTING_LEVEL >= 3:
            info['line'] = ('The army fights armed groups with about 29,000 members. The level rests at L3 until a truce holds and 30 days pass '
                            'with no mass-casualty attack.')
        if info['l3_events'] and rest < 3:
            rest = 3
            out['reason'] = info['l3_events'][0]['says']
        info['floor'] = out['floor'] = rest
        return out
    except Exception as e:
        print('[Colombia Hold] failed closed at L%d: %s' % (RESTING_LEVEL, str(e)[:100]))
        info['line'] = 'The level rests at L%d.' % RESTING_LEVEL
        return out
