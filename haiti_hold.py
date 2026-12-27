"""
haiti_hold.py -- Asifah Analytics -- WHA backend
v1.1.0 -- 26 December 2026 -- a departure is a watch; only a security vacuum after it brings L5
v1.2.0 -- 27 December 2026 -- the government falls: L5 only while nobody takes over

HAITI'S HELD LEVEL (Rachel, Dec 26 2026)

  Haiti rests at L4. Gangs hold about half of the capital, foreign soldiers fight
  there, and no elected government is in office. A quiet news week does not change
  that, so a quiet news week does not lower the level.

  UP TO L5, when 2 or more outlets report one of these in the last 72 hours:
    government  the prime minister or the government falls, and nobody takes over
    ports       gangs take the airport or the fuel port in Port-au-Prince
    vacuum      a foreign force left in the last 30 days, and gangs take back ground
                or a named place has no force to hold it
  L5 stays for 7 days after the newest such report. Then the level goes back to L4.
  WHEN THE GOVERNMENT FALLS (v1.2.0): L5 starts, because nobody holds the office. When 2 or
  more outlets report that someone took over (a new, interim or acting prime minister, or a
  council), the level goes back to L4 at once. A handover is not a vacuum.

  DOWN TO L3, when both of these are true:
    vote        2 or more outlets report that Haiti held its national vote
    quiet       then 30 days pass with no mass killing and no major battle that
                2 or more outlets report
  A new mass killing or battle brings L4 back and starts the 30 days again.

HOW IT READS
  * The headline decides, never the article text, and never a social post.
  * A plan, a threat, a demand or a warning is not an event. "Gangs threaten the
    airport" does not count. "Salvadoran troops will leave when the hostages come
    home" does not count.
  * Soldiers who rotate or choose to go home are not a pull-out. On Dec 23 2026,
    293 Salvadorans went home and others took their places. That is not L5.
  * A FORCE THAT LEAVES DOES NOT CHANGE THE LEVEL. It can leave a security vacuum,
    or it can leave because the ground is calmer. Two outlets on a departure start
    a 30-day watch at L4. L5 needs a second fact in that watch: two outlets on
    ground that was lost. If the ground stays quiet, the days count toward L3 as
    they always do.
  * The reason that a government gives for leaving is a claim, not proof. What
    happens to the ground is the test.
  * "Security vacuum" in a headline with no gang move and no named place is
    comment, not an event. It does not count.
  * No reading is not quiet: more than 72 hours between two good scans starts the
    30 days again.
  * On any error, with no saved record, L4 holds.

The war rule for Ukraine and Sudan (war_floor.py, Africa backend) is the pattern.
No fetch, no AI call. One small Redis record: haiti:hold_state.

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

import re
import unicodedata
from datetime import datetime, timedelta, timezone

__version__ = '1.2.0'

KEY = 'haiti:hold_state'
WINDOW_HOURS = 72
KEEP_L5_DAYS = 7
LEFT_WATCH_DAYS = 30
QUIET_DAYS = 30
RECORD_TTL_HOURS = 24 * 400
MASS_KILLING = 10
# The first round is set for July 18 2027. A headline about "the vote" before this
# date is about an old vote or a plan.
EARLIEST_VOTE = datetime(2027, 7, 17, tzinfo=timezone.utc)

REST = 'gangs hold about half of the capital, foreign soldiers fight there, and no elected government is in office'


def _c(p):
    return re.compile(p, re.I)


_HAITI = _c(r"\bhaiti\w*|port-au-prince|puerto principe|fils-aime|\bpnh\b|viv ansanm|toussaint louverture|varreux")
# Not an event: a plan, a threat, a demand, a doubt, a denial, or history.
_HEDGE = _c(
    r"\?|\bcould\b|\bmay\b|\bmight\b|\bwould\b|\bwill\b|\bif\b|\bunless\b|\buntil\b|\bplan\w*|\bpropos\w*|\bcalls? (?:for|on)\b|\burg\w+|\bdemand\w*|"
    r"\bthreat\w*|\bvow\w*|\bwarn\w*|\bfear\w*|\brisk\w*|\bnear(?:s|ing|ly)?\b|\bclose to\b|\bon the brink\b|\bpressur\w*|\brefus\w*|\breject\w*|\bden(?:y|ies|ied)\b|"
    r"\brumou?r\w*|\bfake\b|\btr(?:y|ies|ied|ying) to\b|\battempt\w*|\bfail\w*|\bfoil\w*|\brepel\w*|\bthwart\w*|\brepuls\w*|\bset to\b|\bto (?:leave|withdraw|resign|step)\b|"
    r"\banniversar\w*|\byears? (?:ago|after|since|on)\b|\bsince 20\d\d\b|\bin 20(?:0\d|1\d|2[0-5])\b|\b202[0-5]\b|"
    r"\bpodr[ia]\w*|\bsi\b|\bpide\w*|\bexig\w*|\bamenaz\w*|\badvier\w*|\bniega\b|\bintent\w*|\bcuando\b|\bhasta\b|\baniversario\b|\bhace \w+ anos\b|"
    r"\bpourrai\w*|\bappel\w* a\b|\breclam\w*|\bmenac\w*|\brefuse\b|\bdement\b|\btent\w+ de\b|\bquand\b|\bjusqu\w*|\bil y a \w+ ans\b")

_PM = r"(?:prime minister|premier ministre|primer ministro|\bpm\b|fils-aime)"
_GOVERNMENT = [
    _c(_PM + r"(?:[\s,'-]+[\w'.-]+){0,4}?[\s,]+(?:has |have |a |ha |is |was |est |fue |es )?(?:been |ete |sido )?"
       r"(?:resigns?|resigned|steps? down|stepped down|quits?|ousted|toppled|overthrown|removed from (?:office|power)|forced (?:out|from office)|assassinated|"
       r"demissionne\w*|remet sa demission|renverse|assassine|renuncia|renuncio|dimite|dimitio|derrocado|asesinado|destituido|limoge)\b"),
    _c(_PM + r"(?: \w+){0,3} (?:is |was |has been )?(?:killed|shot dead)(?=$|[,:;]| (?:in|by|at|during|as|after|outside)\b)"),
    _c(_PM + r"(?:[\s,'-]+[\w'.-]+){0,3}?[\s,]+(?:flees?|fled|fuit|a fui|huye|huyo) (?:the country|haiti|into exile|to exile|abroad|le pays|del pais|el pais)"),
    _c(r"(?:government|gouvernement|gobierno)(?: of haiti| haitien| haitiano| d'haiti| de haiti)?[\s,]+(?:has |a |ha |is |est |es )?(?:been )?"
       r"(?:collapses?|collapsed|falls?|fallen|toppled|overthrown|ousted|s'effondre|effondre|tombe|renverse|cae|cayo|colapsa|derrocado)\b(?! (?:short|behind|foul|silent|flat|victim|back|below|further|in (?:line|step)|out (?:with|over|of)|apart over|sous|on|to (?:an? |its )?(?:new|record|low)))"),
    _c(r"\bcoup(?: d'etat)?\b(?:[\s,'-]+[\w'.-]+){0,3}?[\s,]+(?:in haiti|topples|ousts|en haiti)|(?:golpe de estado en haiti)|gangs? (?:seize|take|overrun|storm and seize) (?:the )?(?:national palace|prime minister's office|villa d'accueil)"),
]
# Someone took over after the fall.
_NEW_PM = r"(?:(?:new|interim|acting|caretaker|transitional) (?:haitian? |haiti's )?(?:prime minister|premier|pm|government|cabinet|leader)|(?:nouveau|nouvelle) (?:premier(?:e)? ministre|gouvernement)|premier ministre (?:par interim|interimaire|de transition)|(?:nuevo|nueva) (?:primer(?:a)? ministr[oa]|gobierno)|primer ministro (?:interino|de transicion))"
_TAKEN_OVER = [
    _c(_NEW_PM + r"(?: [\w'.,-]+){0,4}? (?:(?:is |was |has been |est |a ete |fue |es )?(?:named|appointed|sworn in|installed|chosen|nomme\w*|investi\w*|installe\w*|nombrad[oa]|designad[oa]|juramentad[oa])|takes? (?:office|over|power|charge)|took (?:office|over|power|charge)|assumes? (?:office|power)|prend (?:ses fonctions|le pouvoir)|entre en fonction|asume|asumio|toma posesion|jura)\b"),
    _c(r"\b(?:names?|named|appoints?|appointed|installs?|installed|swears? in|swore in|picks?|nomme|designe|installe|nombra|nombro|designa|designo|juramenta)\b(?: [\w'.,-]+){0,6}? (?:as )?(?:(?:a|an|the|un|une|el|le|son|its|haiti's) )?" + _NEW_PM),
    _c(r"\b(?:sworn in|takes? over|took over|installed|appointed|named|takes? office|investi|installe|nomme|asume|juramentado|nombrado)(?: [\w'.,-]+){0,2}? (?:as |comme |como )(?:haiti(?:'s|an)? |the |le |el |de )?(?:new |interim |acting |nouveau |nuevo )?(?:prime minister|premier|pm|premier ministre|primer ministro)\b"),
    _c(r"\b(?:succeeds?|succeeded|replaces?|replaced|remplace|succede a|reemplaza a) (?:alix didier )?fils-aime\b"),
    _c(r"\b(?:presidential|transition(?:al)?|governing) council(?: [\w'.,-]+){0,2}? (?:takes?|took|assumes?|assumed) (?:over|power|control|office)\b|\bconseil (?:presidentiel|de transition)(?: [\w'.,-]+){0,3}? (?:prend|assume) le pouvoir\b"),
]


_GANG = r"(?:gangs?|gangsters?|gang (?:members|coalition|alliance)|viv ansanm|bandits?|armed (?:men|groups?)|groupes? armes?|bandes? armees?|bandas(?: armadas| criminales)?|pandill\w+|grupos armados)"
_TAKE = (r"(?:(?:have |has |had |ont |han )?(?:seiz(?:e|es|ed)|tak(?:e|es|en) (?:over|control of)|takes?|took(?: over| control of)?|captur(?:e|es|ed)|overr[ua]n\w*|occup(?:y|ies|ied)|now (?:hold|control)s?|"
         r"prennent(?: le controle de)?|pris(?: le controle de)?|s'emparent d\w+|occupent|toman|tomaron|tomado|ocupan|ocuparon|se apoderan d\w+|se apoderaron d\w+|capturan|capturaron)|(?:se sont empares? d\w+))")
_PLACE = (r"(?:toussaint louverture|(?:international |main |capital's |country's )*airport|aeroport\w*|aeropuerto|varreux|(?:main )?(?:fuel|oil|petroleum) (?:terminal|depot|port)|"
          r"terminal (?:petrolier|petrolero|de combustible|varreux|de varreux)|(?:main |the |capital's )port\b(?!-au)|port terminal|puerto(?! principe)|port de port-au-prince|port of port-au-prince)")
_PORTS = [
    _c(_GANG + r"(?:[\s,'-]+[\w'.-]+){0,5}?[\s,]+" + _TAKE + r"(?:[\s,'-]+[\w'.-]+){0,5}?[\s,'-]+" + _PLACE),
    _c(_PLACE + r"(?:[\s,'-]+[\w'.-]+){0,5}?[\s,]+(?:falls? to|fell to|(?:is |was |has been |now |est |a ete |fue )?(?:seized|captured|overrun|taken(?: over)?|occupied|controlled|prise?|tomado|ocupado) (?:by|par|por))(?: the| les| des| las| el)?[\s,]+(?:[\w'.-]+[\s,]+){0,2}?" + _GANG),
]
_NOT_PORTS = _c(r"\bretak\w*|\bretook\b|\brecaptur\w*|\bregain\w*|\brecover\w*|\bfrom gangs?\b|\bback from\b|\broads?\b|\broutes?\b|\bcarreter\w*|\bnear\b|\bpres de\b|\bcerca\b|\bneighbou?rhood\b|\bbuses?\b|\btrucks?\b|"
                r"\breprennent\b|\breprend\b|\brecuper\w*|\baim\b|\bfire (?:at|on)\b|\bpolice (?:seize|take|capture)\w*")

_FORCE_SV = r"(?:[el]{2} salvador|salvadoran|salvadorian|salvadore[nñ]\w*|salvadorien\w*|bukele)"
_FORCE_UN = r"(?:gang suppression force|\bgsf\b|\bfrg\b|\bun(?:-backed)? force|u\.n\.(?:-backed)? force|multinational force|international force|foreign (?:troops|forces)|force multinationale|force de repression|fuerza multinacional|fuerza de represion|tropas extranjeras)"
_PULLOUT = [
    _c(_FORCE_SV + r"[^?]*?\b(?:withdraws?|withdrew|withdrawn|pulls? out|pulled out|pull(?:s|ed)? (?:all )?(?:its |his )?(?:troops|soldiers|forces) out|ends? (?:its |the )?(?:haiti )?(?:mission|deployment)|"
       r"retira|retiro|retiran|retiraron|se retira|completa (?:la )?retirada|retire (?:ses|toutes ses) (?:troupes|soldats))\b"),
    _c(r"\b(?:last|all|toutes? les|todas las|todos los|ultimas?|ultimos?|derniers?|dernieres?)(?: of)?(?: the)?(?: remaining)? (?:" + _FORCE_SV + r" )?(?:troops|soldiers|forces|soldats|troupes|tropas|soldados|militares)(?: " + _FORCE_SV + r")?\b[^?]*?\b(?:left|leave|leaves|gone|home|withdrawn|quitt\w+|salen|salieron|abandon\w+|regresan|regresaron)\b"),
    _c(_FORCE_UN + r"[^?]*?\b(?:withdraws?|withdrew|withdrawn|pulls? out|pulled out|leaves? haiti|left haiti|ends? (?:its )?mission|disband\w*|mandate (?:expires|expired|ends|ended|lapses|lapsed)|se retire|quitte haiti|se retira|sale de haiti)\b"),
]
# A departure lifts nothing by itself, so the plain wordings count too.
_PULLOUT += [
    _c(_FORCE_SV + r"(?:'s)?(?: (?:troops|soldiers|forces|army|military|contingent|soldats|troupes|tropas|soldados|militares|ejercito|armee))?(?: have| has)? (?:leaves?|left|quit(?:s|tent|te)?|exits?|depart(?:s|ed)?|salen de|salieron de|sale de|abandonan?|abandonaron|dejan?|dejaron) (?:de )?haiti\b(?! (?:base|hospital|hotel|mission talks))"),
    _c(r"\b(?:tropas|soldados|militares|troupes|soldats|armee|ejercito) " + _FORCE_SV + r"(?: \w+)? (?:leaves?|quittent|quitte|salen de|salieron de|sale de|abandonan?|abandonaron|dejan?|dejaron) (?:de )?haiti\b"),
    _c(_FORCE_SV + r"[^?]*?\b(?:(?:completes?|completed|finishes|finished|ends?|ended|orders?|ordered|completa|ordena|acheve|ordonne) (?:the |its |full |total |a |el |la |le |full |su )*(?:withdrawal|pull-?out|exit|retirada|retiro|retrait)|"
       r"(?:(?:brings?|brought) (?:back )?home (?:all |the |its |his |remaining )*(?:troops|soldiers|forces)|(?:brings?|brought|orders?|ordered) (?:all |the |its |his |remaining )*(?:troops|soldiers|forces) (?:back )?(?:home|out of haiti))|retire (?:ses|toutes ses) (?:troupes|soldats|forces))\b"),
]
SV_EXIT = _PULLOUT[-3:]      # rhetoric_tracker_haiti.py and rhetoric_tracker_el_salvador.py read these too
_NOT_PULLOUT = _c(r"\brotat\w*|\brelie(?:f|v\w+)\b|\brel[eo]v\w*|\brotaci\w*|\bvolunt\w*|\bchose\w*|\bchoose\w*|\boptar\w*|\bgroup of\b|\bgrupo de\b|\bcontingents?\b|\bcontingente\b|\bwounded\b|\bherid\w*|\binjured\b|\bbodies\b|\bremains\b|"
                  r"\b(?:two|three|four|five|six|dos|tres|cuatro|cinco|seis|deux|trois|quatre|cinq) (?:\w+ )?(?:troops|soldiers|soldados|militares|soldats)\b|\bsome\b|\balgunos\b|\b\d{1,3}(?:,\d{3})?\b(?: \w+){0,2} (?:troops|soldiers|soldados|militares|soldats)|\bfrom (?:\w+ ){1,3}(?:district|neighbou?rhood|base|plant)\b|\bmandate (?:extended|renewed)|\brenew\w*|\bextend\w*|\bprorrog\w*|\bprolong\w*")
_REPLACED = _c(r"\breplac\w*|\breempla\w*|\bremplac\w*|\btake(?:s|n)? over from\b|\bnew (?:troops|contingent|force) (?:arrive|deploy|land)\w*|\breliev\w*|\breleva\w*")

# Ground that the foreign forces fight for or hold (Dec 2026).
_NAMED = (r"(?:martissant|village[- ]de[- ]dieu|carrefour|fontamara|grand[- ]?ravine|gressier|bel[- ]air|delmas|solino|nazon|kenscoff|petion-?ville|"
          r"cite soleil|croix-des-bouquets|canaan|tabarre|leogane|mirebalais)")
_GROUND = (r"(?:" + _NAMED + r"|port-au-prince|puerto principe|(?:district|neighbou?rhood|area|town|base|outpost|position|street|road|quartier|zone|barrio|calle)s?\b)")
_SITE = r"(?:airport|aeroport\w*|aeropuerto|varreux|(?:fuel |oil )?(?:terminal|depot)|national palace|palais national|palacio nacional)"
_REGAIN = (r"(?:(?:have |has |had |ont |han )?(?:retak(?:es?|en)|retook|recaptur(?:es?|ed)|regain(?:s|ed)?(?: control(?: of)?)?|reclaim(?:s|ed)?|reoccup(?:y|ies|ied)|return(?:s|ed)? to|"
           r"(?:moves?|moved|comes?|came|push|pushed) back (?:into|in|to)|(?:takes?|took|seizes?|seized|wins?|won) back|"
           r"repren(?:d|nent)(?: le controle d\w+)?|repris(?: le controle d\w+)?|reviennent (?:a|dans)|reoccupent|"
           r"recuperan|recuperaron|retoman|retomaron|vuelven a|volvieron a|regresan a|regresaron a))")
_VACUUM = [
    # The gang is the subject. "Troops fight gangs, retake Martissant" and "from gangs" are not.
    _c(r"(?:^|[:;,] |\b(?:as|after|and|where|the|les|des|las|los) )(?:\w+ )?" + _GANG + r"(?: [\w'.-]+){0,2}? " + _REGAIN + r"(?: [\w'.-]+){0,4}?[\s,'-]+" + _GROUND),
    _c(_GROUND + r"(?: [\w'.-]+){0,3}? (?:falls?|fell|retombe\w*|vuelve\w*|cae|cayo) (?:back )?(?:to|under|into|aux? mains?|en manos|bajo)(?: [\w'.-]+){0,3}? " + _GANG),
    _c(r"\b(?:police|troops|soldiers|forces?|policia|soldados|soldats)(?: [\w'.-]+){0,2}? (?:abandon(?:s|ed|nent|an|aron)?|desert(?:s|ed)?)(?: [\w'.-]+){0,4}?[\s,'-]+(?:" + _GROUND + r"|" + _SITE + r")"),
    _c(r"(?:" + _NAMED + r"|" + _SITE + r")(?: [\w'.-]+){0,3}? (?:(?:is |was |are )?(?:left )?(?:unguarded|undefended|unprotected|abandoned)|sans protection|sin (?:proteccion|vigilancia)|(?:left |is |now )?without (?:police|troops|soldiers|guards|security))\b"),
    _c(r"\bno (?:police|troops|soldiers|force|one)\b(?: [\w'.-]+){0,2}? (?:holds?|guards?|controls?|patrols?|left in|remains? in)(?: [\w'.-]+){0,3}?[\s,'-]+(?:" + _GROUND + r"|" + _SITE + r")"),
]
_NOT_VACUUM = _c(r"\b(?:against|fight\w*|battl\w*|driv\w*|drove|beat|push(?:es|ed)? (?:out|back)|oust\w*|clear\w*|kill\w*|captur\w*|arrest\w*|contra|contre|from)\s+(?:the |de |les |las |los |armed |out )*(?:gangs?|pandill\w+|bandas|bandits)\b|"
                 r"\bresidents?\b|\bfamil\w+\b|\bschools?\b|\btalks?\b|\bnegotiat\w*|\bdialog\w*|\bceasefire\b|\bhostages?\b|\breleased\b")

_VOTE = _c(r"\b(?:vote[sd]?|voters|voting|polls? (?:open\w*|clos\w*)|goes? to the polls|went to the polls|ballots? count\w*|turnout|(?:first[- ]round|election|preliminary|provisional|official) results|held (?:its |the |a )?(?:\w+ )?elections?|"
           r"vot(?:an|aron|o)\b|acud\w+ a las urnas|resultados|escrutinio|participacion|votent|ont vote|aux urnes|resultats|depouillement|premier tour)\b")
_NOT_VOTE = _c(r"\bpostpon\w*|\bdelay\w*|\bcancel\w*|\breport[ée]\w* (?:les|des) elections|\baplaz\w*|\bsuspen\w*|\bun security council\b|\bcouncil votes?\b|\bcongress\b|\bsenate\b|\bassembly\b|\basamblea\b|\bregist\w*|\bcandidat\w*|\bahead of\b|\bprepar\w*|\bcampa\w*")

_BATTLE = _c(r"\bmassacre\w*|\bmasacre\w*|\bmajor (?:battle|clash\w*|offensive|assault|attack)\b|\boffensive\b|\bofensiva\b|\bheavy (?:fighting|gunfire|clashes)\b|\bintense (?:fighting|clashes|gun ?battles?)\b|\bgun ?battles?\b|\bbattle for\b|\bfighting (?:rages|erupts|kills)\b|"
             r"\bviolents affrontements\b|\bintensos (?:combates|enfrentamientos)\b|\bcombats\b")
_NUM = _c(r"\b(\d{2,4})\b(?:[\s,'-]+[\w'.-]+){0,4}?[\s,]+(?:killed|dead|die|deaths|bodies|morts|tues|muertos|asesinad\w*|fallecid\w*)\b|\b(?:kills?|killed|killing|leav\w+|deja|dejan|fait|mata\w*|tue|tuent|death toll (?:of|at|rises to|hits))\s+(?:at least |more than |over |some |about |up to |al menos |mas de |au moins |plus de )?(\d{2,4})\b(?! (?:years|days|percent))")
_DOZENS = _c(r"\b(?:dozens|scores|hundreds|decenas|cientos|dizaines|centaines)\b[^?]{0,40}\b(?:killed|dead|massacred|muert\w*|asesinad\w*|morts|tues)\b|\b(?:kills?|killed|mata\w*|tue\w*)\s+(?:dozens|scores|hundreds|decenas|cientos|des dizaines|des centaines)\b")
_NOT_NOW = _c(r"\banniversar\w*|\baniversario\b|\banniversaire\b|\byears? (?:ago|after|since|on)\b|\b20(?:0\d|1\d|2[0-6])\b|\bearthquake\b|\bseisme\b|\bterremoto\b|\bhurricane\b|\bfloods?\w*|\binundacion\w*|\bboat\b|\bshipwreck\b|\bcrash\b|\bcholera\b|\btrial\b|\bsince january\b|\bthis year\b|\bquarter\b")


def fold(t):
    t = str(t or '').replace('\u2019', "'").replace('\u2018', "'").replace('\u2013', '-')
    return ''.join(c for c in unicodedata.normalize('NFKD', t) if not unicodedata.combining(c)).lower()


def _headline(a):
    t = ' '.join(str(a.get('title') or '').split())
    return fold(re.sub(r"\s[-\u2013|]\s[^-\u2013|]{2,45}$", '', t))


_PM_SPEAKS = _c(_PM + r"(?: \w+){0,3}:? (?:says?|said|tells?|told|announces?|announced|dit|declare|dice|anuncia)\b")
# "Pull out of Martissant" is a move inside Haiti, and "se retira de debate" is no move at all.
_LEAVES_ELSEWHERE = _c(r"\b(?:pull(?:s|ed)? out of|withdraws? from|withdrew from|withdrawn from|se retire d[eu]|se retira(?:n|ron)? de|retira\w* de)\s+(?!haiti|the country|port-au-prince|puerto principe|pais)")


def trigger(title):
    """'government', 'ports', 'pullout' or None for one headline. Pure."""
    t = fold(title)
    if not _HAITI.search(t):
        return None
    if _HEDGE.search(t):
        return None
    if any(rx.search(t) for rx in _GOVERNMENT) and not re.search(r"\bformer\b|\bex-?\b|\bmoise\b|\bhenry\b|\bpolice chief\b|ancien\b|\bexprim\w*", t) and not _PM_SPEAKS.search(t):
        return 'government'
    if any(rx.search(t) for rx in _PORTS) and not _NOT_PORTS.search(t):
        return 'ports'
    if any(rx.search(t) for rx in _PULLOUT) and not _NOT_PULLOUT.search(t) and not _REPLACED.search(t) and not _LEAVES_ELSEWHERE.search(t):
        return 'pullout'
    return None


def is_vacuum(title):
    """Gangs take back ground, or a named place has no force to hold it. Pure.
    It matters only after a foreign force left (state)."""
    t = fold(title)
    if _HEDGE.search(t) or _NOT_VACUUM.search(t) or not (_HAITI.search(t) or re.search(_NAMED, t)):
        return False
    return any(rx.search(t) for rx in _VACUUM)


def is_successor(title):
    """Someone took over the government. Pure. It matters only after a fall (state)."""
    t = fold(title)
    return bool(_HAITI.search(t) and any(rx.search(t) for rx in _TAKEN_OVER)) and not _HEDGE.search(t) and not re.search(r"\bpolice chief\b|\bno (?:new|successor)\b|\bwithout\b|\bsans\b|\bsin\b|\bnobody\b|\bno one\b", t)


def is_vote(title):
    t = fold(title)
    return bool(_HAITI.search(t) and _VOTE.search(t) and not _NOT_VOTE.search(t) and not _HEDGE.search(t))


def is_loud(title):
    """A mass killing (10 or more dead) or a major battle in Haiti."""
    t = fold(title)
    if not _HAITI.search(t) or _NOT_NOW.search(t):
        return False
    if _BATTLE.search(t) or _DOZENS.search(t):
        return True
    return any(int(m.group(1) or m.group(2)) >= MASS_KILLING for m in _NUM.finditer(t))


SAYS = {
    'government': 'the government of Haiti has fallen, and nobody has taken over',
    'ports': 'gangs hold the airport or the fuel port, and the capital depends on both',
    'vacuum': 'a foreign force left, and gangs take back ground that no other force holds',
}
SAYS_LEAD = {
    'government': 'The government of Haiti fell, and nobody has taken over.',
    'ports': 'Gangs took the airport or the fuel port in Port-au-Prince.',
    'vacuum': 'A foreign force left Haiti, and gangs take back the ground.',
}


def _backed(items, now):
    """(newest report date, lead item, outlets) when 2 or more outlets carry it in the window."""
    import banner_gate
    sup = banner_gate.support(items, hours=WINDOW_HOURS, min_outlets=2, now=now)
    outlets = [o for o in sup.get('outlets') or [] if o and o != 'unknown']
    if len(outlets) < 2:
        return None
    fresh = [a for a in items if banner_gate.is_fresh(a, WINDOW_HOURS, now)]
    newest = max(min(banner_gate._item_time(a), now) for a in fresh)
    lead = max(fresh, key=lambda a: (str(a.get('language') or 'en')[:2] == 'en', banner_gate._item_time(a)))
    return newest, lead, outlets


def _ts(record, key):
    try:
        v = record.get(key)
        return datetime.fromisoformat(v) if v else None
    except (TypeError, ValueError, AttributeError):
        return None


def _day(d):
    return '%s %d' % (d.strftime('%B'), d.day)


def state(articles, redis_get, redis_set, now=None):
    """{'floor', 'reason', 'info', 'act'} for the engine's hold step."""
    now = now or datetime.now(timezone.utc)
    info = {'version': __version__, 'floor': 4, 'trigger': '', 'since': None, 'until': None, 'vote_held': None,
            'quiet_days': 0, 'quiet_days_needed': QUIET_DAYS, 'loud_now': None, 'line': ''}
    out = {'floor': 4, 'reason': REST, 'info': info, 'act': None}
    try:
        import banner_gate
        record = redis_get(KEY)
        record = dict(record) if isinstance(record, dict) else {}
        found = {'government': [], 'ports': [], 'pullout': []}
        votes, loud, vacuum, successor, replaced = [], [], [], [], False
        for a in articles or []:
            if not isinstance(a, dict) or banner_gate.is_social(a):
                continue
            t = _headline(a)
            k = trigger(t)
            if k:
                found[k].append(a)
            if is_vacuum(t):
                vacuum.append(a)
            if is_successor(t):
                successor.append(a)
            if is_vote(t):
                votes.append(a)
            if is_loud(t):
                loud.append(a)
            if (_REPLACED.search(t) and _HAITI.search(t) and not _HEDGE.search(t)
                    and re.search(r"troops|soldiers|force|soldados|tropas|soldats|troupes", t) and banner_gate.is_fresh(a, WINDOW_HOURS, now)):
                replaced = True

        # ── up to L5 ──
        # A departure alone only starts a watch. It lifts nothing.
        left = _ts(record, 'left_last')
        gone = _backed(found['pullout'], now) if found['pullout'] else None
        if gone:
            if left is None:
                record['left_since'] = gone[0].isoformat()
            left = max(gone[0], left or gone[0])
            record['left_last'] = left.isoformat()
            if any(re.search(_FORCE_SV, _headline(a)) for a in found['pullout']):
                record['sv_left'] = left.isoformat()      # rhetoric_tracker_el_salvador.py reads this
        if left and now - left > timedelta(days=LEFT_WATCH_DAYS):
            left = None
            for f in ('left_since', 'left_last'):
                record.pop(f, None)
        found['vacuum'] = vacuum if left else []

        five, five_last = str(record.get('five') or ''), _ts(record, 'five_last')
        # v1.2.0: someone took over after the fall. The same fall no longer counts. A later one does.
        fell = _backed(found['government'], now) if found['government'] else None
        heir = _backed(successor, now) if successor and (fell or five == 'government' or record.get('heir')) else None
        took = _ts(record, 'heir')
        if heir:
            took = max(heir[0], took or heir[0])
            record['heir_item'] = {'title': str(heir[1].get('title') or '')[:240], 'url': str(heir[1].get('url') or ''), 'source': str(heir[1].get('source') or heir[1].get('outlet') or '')}
        if took and (now - took > timedelta(days=LEFT_WATCH_DAYS) or (fell and not heir and fell[0] - took > timedelta(days=KEEP_L5_DAYS))):
            took = None
        if took:
            record['heir'] = took.isoformat()
            found['government'] = []
            if five == 'government':
                for f in ('five', 'five_last', 'five_since', 'five_item', 'five_outlets'):
                    record.pop(f, None)
                five, five_last = '', None
        else:
            record.pop('heir', None)
            record.pop('heir_item', None)
        for k in ('government', 'ports', 'vacuum'):
            hit = _backed(found[k], now) if found[k] else None
            if hit and (five_last is None or hit[0] > five_last or not five):
                newest, lead, outlets = hit
                if five != k or _ts(record, 'five_since') is None or (five_last and now - five_last > timedelta(days=KEEP_L5_DAYS)):
                    record['five_since'] = newest.isoformat()
                five, five_last = k, newest
                record['five_item'] = {'title': str(lead.get('title') or '')[:240], 'url': str(lead.get('url') or ''),
                                       'source': str(lead.get('source') or lead.get('outlet') or ''),
                                       'language': str(lead.get('language') or 'en')[:2],
                                       'published': newest.isoformat()}
                record['five_outlets'] = outlets[:5]
                break
        if five and five_last and now - five_last > timedelta(days=KEEP_L5_DAYS):
            for f in ('five', 'five_last', 'five_since', 'five_item', 'five_outlets'):
                record.pop(f, None)
            five, five_last = '', None

        # ── down to L3 ──
        vote, last_loud, last_scan, gap = (_ts(record, k) for k in ('vote_held', 'last_loud', 'last_scan', 'gap_until'))
        if vote is None and now >= EARLIEST_VOTE and votes:
            v = _backed(votes, now)
            if v:
                vote = v[0]
        hit = _backed(loud, now) if loud else None
        info['loud_now'] = bool(hit)
        if hit and (last_loud is None or hit[0] > last_loud):
            last_loud = hit[0]
        if last_scan and now - last_scan > timedelta(hours=WINDOW_HOURS):
            gap = now
        if five:
            record.update(five=five, five_last=five_last.isoformat())
        for k, v in (('vote_held', vote), ('last_loud', last_loud), ('gap_until', gap), ('last_scan', now)):
            if v:
                record[k] = v.isoformat()
            else:
                record.pop(k, None)
        saved = redis_set(KEY, record, RECORD_TTL_HOURS)
        watch = ''
        if left:
            end = left + timedelta(days=LEFT_WATCH_DAYS)
            info.update(left_since=record.get('left_since'), left_watch_until=end.isoformat(), replaced=replaced)
            watch = (' A foreign force left. That alone does not change the level. If gangs take back ground by %s, the level goes to L5.'
                     % _day(end)) + (' Reports name a replacement.' if replaced else '')

        if took and now - took <= timedelta(days=KEEP_L5_DAYS):
            info.update(took_over=took.isoformat(), took_over_item=record.get('heir_item'))
            watch = ' The government fell, and someone took over. That alone keeps the level at L4.' + watch

        if five:
            until = five_last + timedelta(days=KEEP_L5_DAYS)
            info.update(floor=5, trigger=five, since=record.get('five_since'), until=until.isoformat(),
                        outlets=record.get('five_outlets') or [], item=record.get('five_item'))
            info['line'] = ('L5 stays until 7 days pass with no new report of this. The newest report is from %s.' % _day(five_last))
            info['say'] = SAYS_LEAD[five]
            out.update(floor=5, reason=SAYS[five],
                       act={'at': 5, 'say': SAYS_LEAD[five], 'item': record.get('five_item') or {}})
            return out
        if vote:
            since = max(t for t in (vote, last_loud, gap) if t)
            days = max(0, int((now - since).total_seconds() // 86400))
            info.update(vote_held=vote.isoformat(), quiet_since=since.isoformat(), quiet_days=days)
            if days >= QUIET_DAYS and saved is not False:
                info['floor'] = 3
                info['line'] = 'Haiti voted, and %d days passed with no mass killing and no major battle.' % days + watch
                out.update(floor=3, reason='it is a country with armed gangs and foreign soldiers, even after a vote and %d quiet days' % days)
                return out
            info['line'] = ('Haiti voted. The level can go to L3 after %d days with no mass killing and no major battle. So far: %d.'
                            % (QUIET_DAYS, days)) + watch
            out['reason'] = REST.replace('and no elected government is in office', 'and the peace after the vote is not yet %d days old' % QUIET_DAYS)
            return out
        info['line'] = 'The level rests at L4 until Haiti votes and 30 days pass with no mass killing and no major battle.' + watch
        return out
    except Exception as e:
        print('[Haiti Hold] failed closed at L4: %s' % str(e)[:100])
        info['line'] = 'The level rests at L4.'
        return out
