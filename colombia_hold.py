"""
colombia_hold.py -- Asifah Analytics -- WHA backend
v1.0.0 -- 26 December 2026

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

import armed_groups as G
from haiti_hold import _backed, _day, _headline, _ts, fold

__version__ = '1.0.0'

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
_NO = _c(r"\bwithout (?:(?:the )?(?:" + _GOV + r")(?:'s)? |any |prior |its |their )*(?:approval|consent|permission|authori[sz]ation|notice|agreement)\b|\bunilateral\w*|\bunauthori[sz]ed\b|\b(?:never|not|did not) (?:been )?(?:approv\w+|authori[sz]\w+|consulted|informed)\b"
         r"|\bsin (?:la |el |ninguna |previa )*(?:autorizacion|aprobacion|permiso|aval|consentimiento|aviso)\b|\bno autoriz\w+|\bno (?:fue|fueron) (?:autorizad\w+|consultad\w+|informad\w+)")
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
    return bool(_HERE.search(t) or re.search(r"\beln\b|clan del golfo", t)) and not _HEDGE.search(t) and not _DENY.search(t) and not _NOT_CITY.search(t) and any(rx.search(t) for rx in _CITY_RX)


def border(title):
    t = fold(title)
    if _HEDGE.search(t) or _DENY.search(t) or _NOT_BORDER.search(t):
        return False
    if re.search(_BOTH + r"[^?]{0,40}\b" + _FIGHT + r"\b", t) or re.search(r"\b" + _FIGHT + r"\b[^?]{0,30}(?:between|entre)[^?]{0,20}" + _BOTH, t):
        return True
    return bool(re.search(_CO_F + r"[^?]{0,30}\b" + _FIGHT + r"\b[^?]{0,40}" + _VE_F, t) or re.search(_VE_F + r"[^?]{0,30}\b" + _FIGHT + r"\b[^?]{0,40}" + _CO_F, t)
                or re.search(r"\b" + _FIGHT + r"\b[^?]{0,25}(?:between|entre)[^?]{0,15}(?:" + _CO_F + r"[^?]{0,15}" + _VE_F + '|' + _VE_F + r"[^?]{0,15}" + _CO_F + ')', t))


def leader(title):
    t = fold(title)
    return bool(_HERE.search(t) or 'espriella' in t) and not _HEDGE.search(t) and not _DENY.search(t) and not G._OLD.search(t) and not _NOT_LEADER.search(t) and any(rx.search(t) for rx in _LEADER_RX)


def mass(title):
    return bool(_HERE.search(fold(title))) and G.mass_casualty(title)


def truce(title):
    t = fold(title)
    return bool(_DEAL.search(t) and _SIGNED.search(t) and _PARTY.search(t) and _BOTH_SIDES.search(t)) and not (_HEDGE.search(t) or _DENY.search(t) or _NOT_DEAL.search(t))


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
        for name, fn in (('city', city), ('border', border), ('mass', mass), ('leader', leader), ('truce', truce)):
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
