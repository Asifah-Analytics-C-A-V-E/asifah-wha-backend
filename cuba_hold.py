"""
cuba_hold.py -- Asifah Analytics -- Cuba's leaders, the L5 events, and how long L4 stays
v1.0.0 -- 31 December 2026

THE FIVE RULES (chosen on December 31, 2026). Each one needs two or more outlets.
  1. Ra\u00fal Castro or the president dies of natural causes, or the president resigns: L3 by itself.
  2. The US kills or captures Ra\u00fal Castro or the president: L4. When only Cuba says so, the
     claim shows, and it is L3 at most by itself. "Killed in a strike on Havana" names no striker:
     it is a death (L3), and it is L4 in a week when two or more outlets name a US strike or landing.
  3. Army units refuse orders or fight each other: L4.
  4. L5, for any one of these:
       ground    US troops stay or fight in Cuba for more than one day after a landing
       fallen    the government falls, or the army takes power
       exchange  the US and Cuba each fire on more than one day, within 7 days. One shot by one side is L4.
       dead      Cuba kills people on US soil, on a US ship or at Guant\u00e1namo
     L5 stays for 7 days after the newest report of it. Then the L4 clock below counts.
  5. L4 goes back to L3 after 30 days with no new act, or after 7 quiet days that follow a deal
     that both governments confirm. An act is a strike, a landing, an attack by Cuba, rule 2,
     rule 3 or an L5 event.
  An event that no rule names has its own door: cuba_l4_acts.unlisted().

THE CLOCK COUNTS FROM THE DAY OF THE ACT, NOT FROM THE NEWEST HEADLINE
  * A story in January about the strike of December 28 does not start the clock again.
  * A new act of a kind that is on record starts it again when two outlets say "again", "second"
    or "new" after three days without such reports, or when at least five outlets report it in one
    day, twice as many as on any of the three days before.
  * When the clock ends, old-strike headlines cannot hold L4. L3 stays, because no rule for a
    lower level is chosen yet.

WHAT IT DOES NOT COUNT
  A rumor, a plan, a wish, a question, a look back, a claim by one unnamed source ("report says"),
  and a relative of a leader. Social posts and Cuban state media are out before this file.

It reads headlines that the scan already has. No fetch, no AI call. One Redis record: cuba:hold.
"""

import re
from datetime import datetime, timedelta, timezone

import cuba_l4_acts

__version__ = '1.0.0'

KEY = 'cuba:hold'
KEEP_SECONDS = 400 * 24 * 3600
HOLD_DAYS = 30
DEAL_QUIET_DAYS = 7
KEEP_L5_DAYS = 7
BURST = 5                              # outlets in one day that make a new act without the word "again"
DAY = timedelta(days=1)


def _c(p):
    return re.compile(p)


# ── Words. The text is folded: lower case, no accents. ─────────────────
_RAUL = r"(?:raul castro(?: ruz)?)(?!['\u2019]s? )(?! (?:espin|jr))"
_PRES = (r"(?:(?:miguel )?diaz[- ]canel(?: bermudez)?|(?<!former )(?<!ex )(?<!ex-)(?<!late )(?:cuba['\u2019]s president|cuban president(?! (?:raul|fidel))|president of cuba|(?:el )?presidente (?:cubano|de cuba)))(?!['\u2019]s)")
_WHO = (('raul', _RAUL), ('president', _PRES))
_ANY = r"(?:" + _RAUL + r"|" + _PRES + r")"
_CUBA = r"(?:\bcub(?:a|an|ans|ano|anos|ana|anas)\b|\bhavana\b|\bla habana\b|\bsantiago de cuba\b|\bmariel\b|\bcienfuegos\b|\bholguin\b|\bcamaguey\b|\bmatanzas\b)"
_USA = r"(?:\bu\. ?s\.|\bus\b|\busa\b|\bunited states\b|\bamericans?\b|\bee\.? ?uu\b\.?|\beeuu\b|\bestados unidos\b|\bestadounidens\w+|\bnorteamerican\w+)"
_US_FORCE = (r"(?:" + _USA + r"(?: (?!and\b|y\b)[\w'\u2019-]+){0,2} (?:troops|forces|soldiers|marines|commandos|seals|military|raid|strikes?|air ?strikes?|operation|drone|missiles?)|\bdelta force\b|\bnavy seals\b|\bus marines\b|"
             r"\b(?:fuerzas|tropas|soldados|marines|comandos|militares|ataque|operacion|incursion|redada|bombardeo)(?: \w+){0,2} (?:de (?:los )?)?" + _USA + r")")

# Not an event: a plan, a wish, a doubt, a report of a report, a question, a look back.
_NOT = _c(
    r"\?|\u00bf|\b(?:if|si|could|would|might|may|should|podria\w*|habria\w*|reported(?:ly)?|reports? sa(?:ys|id)|says report|unconfirmed|rumou?r\w*|fake|false\w*|falso\w*|falsa\w*|hoax|bulo\w*|debunk\w*|fact[- ]?check\w*|den(?:y|ies|ied)|(?<!se )niega\w*|desmient\w*|descarta\w*|"
    r"ask(?:s|ed)?|told|tells|pid(?:e|io|en)|rather than|antes (?:de|que)|vows?|threat\w*|amenaz\w*|warns?|advierte\w*|plans?|planned|planea\w*|prepar\w*|wants?|quiere\w*|seeks?|busca\w*|urg(?:e|es|ed|ing)|calls? (?:for|on)|demands?|"
    r"weigh\w*|consider\w*|options?|scenarios?|escenarios?|what|how|why|when|que pasaria|como|por que|cuando|who (?:will|would|could|is)|quien|will|to (?:kill|capture|resign|leave|arrest|seize|topple|oust)|plot\w*|attempt\w*|intento\w*|fail\w*|foil\w*|"
    r"surviv\w+|sobreviv\w+|escap\w+|deathbed|ailing|dying|moribund\w*|grave|gravely|health|salud|not|never|no|sin|nunca|won't|anniversar\w*|aniversario|birthday|cumple\w*|years? (?:ago|since|on|later)|hace \w+ anos|decades?|"
    r"indict\w*|acusacion|charge[sd]?|warrant|orden de (?:arresto|captura)|trial|lawsuit|remember\w*|recuerda\w*|histor\w*|archiv\w*|documentary|documental|film|movie|pelicula|novel|novela|book|libro|series|opinion|podcast|satir\w*|analysis|analisis|"
    r"1[5-9]\d\d|20[01]\d|202[0-5]|polymarket|kalshi|bets?|odds|poll|encuesta|drills?|exercis\w*|ejercicios?|simul\w*|war ?games?)\b")
_KIN = _c(r"\b(?:son|sons|daughter|grandson|grandchild\w*|nephew|great-nephew|brother|sister|wife|widow|cousin|hij[oa]s?|niet[oa]s?|sobrin[oa]s?|herman[oa]s?|esposa|viuda|bodyguard|aide|ally|allies|escolta|guardaespaldas)(?: of| de| del)? (?:(?:former |cuban |president |leader |ex |general )*)" + _ANY)

_DIES = r"(?:dies|died|is dead|dead|passes away|passed away|fallece|fallecio|murio|muere|ha muerto|ha fallecido|muerto)"
_TITLE = r"(?:(?:el|al|a|the|longtime|ailing|\d\d-year-old|former|ex|exlider|expresidente|expresident|president|presidente|general|general de ejercito|gen\.|de|ejercito|leader|lider|historico|dictador|dictator|ruler|gobernante|cuban|cubano|cuba['\u2019]s|revolutionary|revolucionario|comandante|a los \d\d anos|at \d\d) ,?)*"
_ASIDE = r"(?:(?:,[^,]{2,90}){1,2},)?"


def _died(who):
    return [_c(who + _ASIDE + r",? (?:has |have |ha |is |, )?(?:(?:peacefully|suddenly|finally|hoy) )?" + _DIES + r"\b(?! (?:man|end|wrong|serious|calm|set|silent|center|heat|inside|politically|air|weight|tired))"),
            _c(r"(?:^|[:,.;\"\u201c-] ?|\b(?:que|that|and|y) )" + _DIES + r",? " + _TITLE + r",? ?" + who),
            _c(r"\b(?:mourn\w*|mourning|luto|duelo|funerals?|exequias|condolenc\w*|tributes?|reacts?|reaction\w*|reaccion\w*|announces?|announced|anuncia\w*|confirms?|confirmed|confirma\w*|hours after|horas despues|tras)\b.*\b(?:death|passing|muerte|fallecimiento)\b (?:of|de|del) " + _TITLE + who),
            _c(r"\b(?:mourns|funeral (?:of|for|de)|state funeral for|despide a|llora a|entierra a|buries|burial of) " + _TITLE + who)]


_KILL = r"(?:kill(?:s|ed)?|assassinat(?:es|ed)|mat(?:a|o|an|aron)|asesin(?:a|o|an|aron)|abat(?:e|io|en|ieron)|elimina\w*)"
_TAKE = r"(?:captur(?:e|es|ed|a|o|an|aron)|seiz(?:e|es|ed)|arrest(?:s|ed|a|o|an|aron)?|detain(?:s|ed)?|detien\w+|detuvo|detuvieron|grabs?|grabbed|snatch(?:es|ed)?|abduct(?:s|ed)?|secuestr(?:a|o|an|aron)|(?:takes?|took)(?= [^,]{0,60}\b(?:into custody|prisoner|captive)\b))"
_BE = r"(?:is |was |were |has been |have been |ha sido |fue |es |son |fueron )?"
_GONE = r"(?:killed|assassinated|captured|seized|arrested|detained|abducted|taken|in us custody|asesinado|abatido|capturado|detenido|arrestado|secuestrado)"


def _us_took(who):
    return [_c(r"(?:" + _USA + r"|\btrump\b)(?: (?!say|report|claim|and\b|y\b)[\w'\u2019-]+){0,4} (?:have |has |han |ha )?(?:" + _KILL + r"|" + _TAKE + r") " + _TITLE + who),
            _c(who + _ASIDE + r",? (?:and [\w-]+ )?" + _BE + r"(?:" + _GONE + r"\b.*?|(?:dead|dies|died|muerto|muere|murio)\b.*?\b(?:in|by|after|en|por|tras|a manos de) (?:an? |the |un |una |las |los )?)(?:" + _US_FORCE + r"|\b(?:by|por|in|into|bajo|en) (?:the |los |la )?(?:custod\w+ (?:of|de) )?" + _USA + r")"),
            _c(_US_FORCE + r"(?: [\w'\u2019,-]+){0,3}? (?:" + _KILL + r"|" + _TAKE + r") " + _TITLE + who),
            _c(r"\b(?:muere|murio|muerto|capturado|detenido|abatido) (?:a )?" + _TITLE + who + r".*?\b(?:en|por|tras|a manos de) (?:un |una |las |los )?" + _US_FORCE),
            _c(_USA + r".*\b(?:of|de) (?:killing|assassinating|murdering|capturing|abducting|kidnapping|matar|asesinar|capturar|secuestrar)(?: a)? " + _TITLE + who),
            _c(r"\b(?:washington|trump)\b.*\b(?:of|de) (?:killing|assassinating|murdering|capturing|abducting|matar|asesinar|capturar|secuestrar)(?: a)? " + _TITLE + who),
            _c(who + _ASIDE + r",? (?:is |now )?in (?:" + _USA + r"|american) custody\b")]


# "Cuban president Diaz-Canel killed in strike on Havana": a death at least, and nobody is named as the striker.
_BARE = r"(?!['\u2019]s)(?! (?:aides?|ally|allies|advis[eo]rs?|bodyguards?|loyalists?|supporters?|critics?|relatives?|regime|government|family|residence|compound|house|statue|hopes|deal|plan))"
_SLAIN = r"(?:(?:killed|assassinated|slain|murdered)(?=\W*$|\s*[,:;\u2013\u2014-]| (?:in|by|after|during|as|when|at|on|near|inside|while|along|with|following|overnight|today|and)\b)|asesinado|abatido)"
_HIT = (r"(?:(?<!hunger )(?<!general )(?<!labor )(?<!lightning )(?:air ?)?strikes?(?! deal)|bombings?|bombardments?|raids?|missiles?|drones?|(?<!heart )(?<!asthma )(?<!panic )attacks?|commandos?|"
        r"ataques?(?! (?:al corazon|cardiaco|de (?:asma|panico)))|bombardeos?|bombas?|misil(?:es)?|incursion|redada)")


_AMONG = r"(?:is |was |are |were |esta |figura )?(?:among (?:the |those )?(?:\w+ )?(?:dead|killed|victims)|entre (?:los |las )?(?:\w+ )?(?:muertos|victimas|fallecidos))\b"


def _owned(who):
    """The same names with 's: "Diaz-Canel's death"."""
    return re.sub(r"\(\?!\['\\u2019\]s\?? ?\)", '', who) + r"['\u2019]s"


def _slain(who):
    return [_c(who + _ASIDE + r",? (?:and [\w-]+ )?" + _BE + r"(?:confirmed |confirmado )?" + _SLAIN),
            _c(r"\b" + _KILL + r" " + _TITLE + who + _BARE),
            _c(r"\b(?:asesinado|abatido) " + _TITLE + who),
            _c(who + _ASIDE + r",? " + _AMONG),
            _c(who + _ASIDE + r",? " + _BE + r"confirmed (?:dead|killed)\b"),
            _c(_owned(who) + r" (?:killing|assassination)\b|" + _owned(who) + r" death in\b.*\b" + _HIT + r"\b")]


def _in_strike(who):
    gone = r"(?:" + _SLAIN + r"|captured|seized|arrested|detained|abducted|capturado|detenido|arrestado|secuestrado|dead\b|dies\b|died\b|muerto\b|muere\b|murio\b|fallece\b|fallecio\b|" + _AMONG + r")"
    return [_c(who + _ASIDE + r",? (?:and [\w-]+ )?" + _BE + r"(?:confirmed |confirmado )?" + gone + r".*?\b(?:in|by|after|en|por|tras|del)(?: [\w'\u2019-]+){0,4}? " + _HIT + r"\b"),
            _c(who + _ASIDE + r",? (?:and [\w-]+ )?" + _BE + r"(?:confirmed )?" + _SLAIN + r".*?\b(?:during|following|as|when|while|durante|mientras)(?: [\w'\u2019-]+){0,4}? " + _HIT + r"\b"),
            _c(_owned(who) + r" (?:death|killing|assassination)\b (?:in|by|after|during)(?: [\w'\u2019-]+){0,4}? " + _HIT + r"\b"),
            _c(r"\b" + _HIT + r"(?: (?!and\b|y\b|as\b|kills?\b|killed\b|mata\b|mato\b)[\w'\u2019-]+){0,5}? (?:" + _KILL + r"|" + _TAKE + r") " + _TITLE + who + _BARE),
            _c(r"\b(?:muere|murio|muerto|fallece|fallecio|matan|asesinan|asesinado|capturan|capturado|detenido|abatido) (?:a )?" + _TITLE + who + r".*?\b(?:en|por|tras|durante)(?: \w+){0,3}? " + _HIT + r"\b")]


_OTHER_HAND = _c(r"\b(?:israel\w*|russia\w*|rusia|rus[oa]s?|iran\w*|chin(?:a|ese)|venezuela\w*|ukrain\w*|haiti\w*|coup|golpe|mutin\w*|rebels?|rebeldes|rival|gunm[ae]n|cuban (?:army|forces|military|troops|soldiers|officers|generals|jets?)|militares cubanos|generales)\b")
# A death that the strike did not cause, or that nobody ties to it.
_OWN_CAUSE = _c(r"\b(?:natural causes|causas naturales|(?:long |short )?illness|enfermedad|cancer|pneumonia|neumonia|stroke|infarto|heart attack|ataque (?:al corazon|cardiaco)|peacefully|"
                r"(?:hours?|days?|weeks?|a day|a week) (?:after|before|since)|(?:horas?|dias?|semanas?) (?:despues|antes|tras))\b")
_VIOLENT = _c(r"\b(?:" + _KILL + r"|" + _GONE + r"|killing|assassinating|murdering|matar|asesinar)\b")


_CUBA_SAYS = _c(r"^\W*(?:cuba|havana|la habana|cuban (?:government|state (?:tv|media|television)|foreign minist\w+|officials?|army|military)|cuba['\u2019]s \w+(?: \w+)?|gobierno cubano|cancilleria cubana|minrex|granma|(?:bruno )?rodriguez|diaz-canel|regimen cubano)(?: \w+)? ?"
                r"(?::|says?|said|accus\w+|claims?|claimed|blames?|announces?|confirms?(?!ed)|denounces?|dice|dijo|acusa\w*|afirma\w*|asegura\w*|anuncia\w*|confirma\w*|denuncia\w*|culpa\w*)|"
                r"\b(?:cuba|havana|la habana|cuban (?:state (?:tv|media|television)|government|officials?|foreign minist\w+)|cuba['\u2019]s government|gobierno cubano|cancilleria cubana|regimen cubano) (?:says?|said|claims?|dice|dijo|afirma|asegura|denuncia|acusa)\W*$|,? (?:segun|according to) (?:cuba|havana|la habana|el gobierno cubano)\b")
_US_SAYS = _c(r"\b(?:trump|pentagon|hegseth|rubio|white house|southcom|us officials?|u\.s\. officials?|washington|casa blanca|pentagono) (?:says?|said|announces?|announced|confirms?|confirmed|dice|dijo|anuncia\w*|confirma\w*)\b")

_UNITS = (r"(?:cuban (?:(?:army|military|navy|air force|armed forces|special forces|interior ministry|security)(?: (?:units?|troops|soldiers|officers|commanders?|garrisons?|brigades?|factions?|regiments?|forces))?|troops|soldiers|garrisons?|units|officers|generals|brigades?|regiments?)|"
          r"(?:army|military) (?:units?|garrisons?|brigades?|factions?|commanders?) in (?:cuba|havana|santiago de cuba|holguin|matanzas|camaguey)|"
          r"(?:unidades?|tropas|soldados|militares|oficiales|guarnicion(?:es)?|brigadas?|generales|regimientos?)(?: \w+){0,2} (?:cuban[oa]s?|de cuba|del ejercito cubano|de las far|en cuba)|ejercito cubano|fuerzas armadas (?:cubanas|revolucionarias))")
_ARMY = [_c(p) for p in (
    _UNITS + r"(?: [\w'\u2019-]+){0,3}? (?:refus(?:e|es|ed) (?:to (?:obey|fire|fight|follow|deploy)|(?:\w+ ){0,2}orders)|disobey\w*|def(?:y|ies|ied) (?:\w+ ){0,2}orders|mutin\w+|rebel(?:s|led)?|revolts?|revolted|defects? en masse|turn(?:s|ed)? (?:their guns )?(?:on|against) (?:the |each )?(?:government|regime|president|diaz-canel|party|other)|"
    r"se niegan? a (?:obedecer|disparar|cumplir)|desobedec\w+|se (?:rebelan?|rebelaron|sublevan?|sublevaron|amotinan?|amotinaron))",
    r"\brival (?:cuban )?(?:army|military|armed forces|security) (?:units?|factions?|forces|commanders)\b.*\b(?:exchange fire|clash\w*|fight\w*|battle\w*|fir(?:e|ed) (?:on|at) each other|gun ?battles?)\b",
    r"\brival cuban (?:units?|troops|soldiers|generals|forces)\b.*\b(?:exchange fire|clash\w*|fight\w*|battle\w*|gun ?battles?)\b",
    _UNITS + r".*\b(?:fight|fighting|battle|clash(?:es)?|(?:open(?:s|ed)?|exchang\w+|trad\w+) fire|fir(?:e|ed)|se enfrentan|combaten|intercambian disparos)(?: \w+){0,2} (?:each other|one another|among themselves|rival (?:units?|troops|forces)|loyalist\w*|interior ministry|entre si|fuerzas leales|minint)\b",
    r"\b(?:mutiny|army revolt|military revolt|motin militar|sublevacion militar|rebelion militar)\b.*" + _CUBA, _CUBA + r".*\b(?:army|military|garrison) (?:mutiny|revolt|splits?|split)\b")]
_NOT_ARMY = _c(r"\b(?:prison\w*|carcel|penal|ukrain\w*|ucrania|russia\w*|venezuela\w*|angola\w*|baseball|beisbol)\b|" + _US_FORCE)

_NOT_FALL = r"(?! (?:short|behind|silent|foul|flat|victim|back|below|apart|out|ill|into|in line|to (?:an? |its )?(?:new|record|low)))"
_FALLEN = [_c(p) for p in (
    r"\b(?:cuban|cuba['\u2019]s|havana['\u2019]s)(?: communist| castro)? (?:government|regime|leadership)(?: has| is| was)? (?:falls?|fell|fallen|collapses?|collapsed|toppled|overthrown|ousted)\b" + _NOT_FALL,
    r"\b(?:government|regime|gobierno|regimen) (?:of|in|de|en) cuba (?:falls?|fell|collapses?|collapsed|toppled|overthrown|cae|cayo|colapsa|colapso)\b" + _NOT_FALL,
    r"\b(?:cae|cayo|colapsa|colapso|derrocan?(?: a)?|derrocado) (?:el |al )?(?:gobierno|regimen)(?: comunista| castrista)? (?:cubano|de cuba|de la habana)\b", r"\b(?:gobierno|regimen) (?:cubano|castrista) (?:cae|cayo|colapsa|colapso|derrocado|fue derrocado)\b",
    r"\b(?:cuban (?:generals|army|military|officers)|(?:generals|army|military|junta|officers) in (?:cuba|havana))(?: \w+){0,2}? (?:tak(?:e|es)|took|seiz(?:e|es|ed)|assum(?:e|es|ed)) (?:power|(?:over|control of) (?:the )?(?:government|country|cuba|havana|presidency)(?!['\u2019]))\b",
    r"\b(?:generals|army|military|junta|officers) (?:takes?|took|seizes?|seized) power in (?:cuba|havana)\b",
    r"\b(?:generales|militares|ejercito|junta militar)(?: \w+){0,2} (?:toman?|tomo|tomaron|asumen?|asumio) (?:el )?(?:poder|control)(?: \w+){0,2} (?:en |de )(?:cuba|la habana)\b", r"\b(?:generales|militares) cubanos (?:toman|tomaron|asumen) (?:el )?(?:poder|control)\b",
    r"\b(?:military |army )?coup (?:in (?:cuba|havana) )?(?:topples|ousts|overthrows|removes) (?:cuba|diaz-canel|the cuban)\w*", r"\bgolpe (?:de estado|militar)\b.*\b(?:derroca\w*|depone\w*|tom\w+ el poder)\b.*(?:cuba|diaz-canel|la habana)",
    _PRES + r" (?:is |was |fue )?(?:ousted|overthrown|toppled|deposed|arrested|detained|derrocado|depuesto|detenido) (?:by|in|por|en) (?:the |a |el |un |los )?(?:cuban )?(?:army|military|generals|coup|officers|ejercito|militares|generales|golpe)\b")]

_RESIGNED = [_c(p) for p in (
    _PRES + _ASIDE + r",? (?:has |ha )?(?:resigns?|resigned|steps? down|stepped down|quits?|removed (?:from office|as president|by the (?:national assembly|party))|flees?|fled|(?:leaves?|left) (?:cuba|the country) (?:for|into) (?:exile|asylum|good)|goes into exile|renuncia|renuncio|dimite|dimitio|renunciado|dimitido|destituido|huye|huyo)\b(?! as (?:party|deputy|head of the party))",
    r"\b(?:renuncia|dimite|renuncio|dimitio|destituyen a|destituido) (?:el presidente )?(?:miguel )?diaz[- ]canel\b", r"\b(?:national assembly|asamblea nacional|party|partido) (?:removes?|removed|ousts?|destituye|destituyo) (?:a )?" + _PRES)]
_SUCCESSOR = [_c(p) for p in (
    r"\b(?:named|elected|chosen|sworn in|appointed|becomes|takes office|nombrado|elegido|designado|juramentado|asume) (?:as )?(?:the |el |la )?(?:new |acting |interim |nuev[oa] )?(?:president of cuba|cuban president|cuba['\u2019]s (?:new |acting |interim )?president|presidente (?:interino )?de cuba|presidencia de cuba)\b",
    r"\b(?:national assembly|asamblea nacional|cuba|parlamento cubano) (?:elects?|elected|names?|named|picks?|elige|eligio|nombra|nombro|designa) .{3,60}\b(?:president|presidente)\b")]

_IN_CUBA = r"(?: [\w'\u2019-]+){0,5}? (?:in|into|inside|across|on|toward|en|hacia|por)(?: [\w'\u2019-]+){0,3}? " + _CUBA
_GROUND = [_c(p) for p in (
    r"(?:" + _USA + r"(?: \w+)? (?:troops|marines|forces|soldiers|paratroopers)|\bmarines\b)(?: (?:still|now|have|are))* (?:remain\w*|stay\w*|hold\w*|control\w*|occup\w+|patrol\w*|advanc\w+|push\w*|battle\w*|fight\w*|fought|clash\w*|dig(?:s)? in|entrench\w*|secure\w*|expand\w*|on the ground|encircl\w+|surround\w*)" + _IN_CUBA,
    r"(?:" + _USA + r"(?: \w+)? (?:troops|marines|forces|soldiers)|\bmarines\b)(?: \w+)? (?:control|hold|occupy|patrol|encircle|surround|secure)s?(?: [\w'\u2019-]+){0,3}? " + _CUBA,
    r"\b(?:fighting|combat|clashes|battles?|firefights?)\b.*\b(?:between|as) .*" + _USA + r".*" + _CUBA, r"\b(?:second|third|fourth|fifth|day (?:two|three|four|2|3|4)) (?:day )?of (?:the )?(?:" + _USA + r" )?(?:ground (?:war|offensive)|invasion|occupation)\b.*" + _CUBA,
    r"\btropas (?:de " + _USA + r"|estadounidenses|norteamericanas)(?: \w+){0,2} (?:permanecen|siguen|controlan|ocupan|combaten|patrullan|avanzan|se enfrentan|luchan)\b.*" + _CUBA)]
_LEFT = _c(r"(?:" + _USA + r".{0,30}(?:troops|marines|forces|soldiers)|\bmarines\b|\btropas\b.{0,30}" + _USA + r").{0,25}\b(?:leaves?|left|withdr\w+|pull(?:s|ed)? out|exit(?:s|ed)?|return(?:s|ed)? home|se retira\w*|abandona\w*|salen)\b.*" + _CUBA)
_OFF_GROUND = _c(r"\b(?:guantanamo|gtmo|off|near|coast|waters|cerca|frente a|costas?|aguas|offshore|caribbean|ukrain\w*|venezuela\w*)\b")

_US_THING = (r"(?:(?:" + _USA + r"|american) (?:(?!on\b|of\b|in\b|over\b|to\b)\w+ ){0,2}(?:navy|warships?|ships?|destroyers?|jets?|fighters?|planes?|aircraft|drones?|helicopters?|bases?|troops|marines|forces|sailors|soldiers|vessels?|coast guard|cutters?|buques?|aviones|avion)|\bguantanamo\b|\bgtmo\b|\bflorida\b|\bkey west\b|\bmiami\b|"
             r"\b(?:buques?|avion(?:es)?|drones?|bases?|helicopteros?|tropas|marines) (?:\w+ )?(?:estadounidenses?|de " + _USA + r"))")
_CUBAN_ARM = r"(?:\bcuba\b|\bcuban (?:forces|troops|soldiers|military|army|navy|jets?|drones?|missiles?|rockets?|artillery|gunboats?|air defen[cs]es?)\b|\b(?:fuerzas|tropas|drones|misiles) cuban[oa]s\b)"
_FIRES = [_c(p) for p in (
    _CUBAN_ARM + r"(?: (?:has|have|also|now))? (?:fires?|fired|launch(?:es|ed)?|dispara\w*|lanza\w*)(?: [\w'\u2019-]+){0,3} (?:at|on|against|toward|towards|into|contra|a|hacia)(?: the| la| el| los)?(?: [\w'\u2019-]+){0,2}? ?" + _US_THING,
    _CUBAN_ARM + r"(?: (?:has|have|also|now))? (?:shoots? down|shot down|downs|downed|attacks?|attacked|hits?|strikes?|struck|sinks?|sank|bombs?|bombed|shells?|shelled|derriba\w*|ataca\w*|hunde\w*)(?: (?!after\b|as\b|amid\b|by\b|in\b|tras\b)[\w'\u2019-]+){0,2}? " + _US_THING,
    r"(?:" + _USA + r" and cuban|cuban and " + _USA + r"|\bus-cuban) (?:forces|troops|ships|soldiers|warships|navies|jets) (?:exchange|exchanged|trade|traded) fire\b", r"\b(?:fuerzas|tropas) (?:cubanas y (?:estadounidenses|de " + _USA + r")|(?:estadounidenses|de " + _USA + r") y cubanas) intercambian (?:disparos|fuego)\b",
    _US_THING + r"(?: (?:is|was|are|were|has been))? (?:hit|struck|attacked|shot down|downed|sunk|damaged)(?: \w+){0,2} (?:by|in|from) (?:an? |the )?" + r"cuban? (?:\w+ )?(?:missiles?|drones?|attacks?|strikes?|fire|forces|rockets?|shelling|jets?|air defen[cs]es?)\b")]
_BOTH = _c(_FIRES[2].pattern + r"|" + _FIRES[3].pattern)
_DEATHS = r"\b(?:kill(?:s|ed|ing)?|dead|dies?|died|deaths|deadly|muert[oa]s?|mata\w*|mueren)\b"
_CUBAN_HIT = r"\b(?:cuban (?:\w+ )?(?:missiles?|drones?|attacks?|strikes?|fire|rockets?|shelling|forces|bombardment)|(?:attack|missiles?|drones?|strike|fire) (?:by|from) cuba|cuba (?:attacks?|strikes|fires|hits)|(?:ataque|misil(?:es)?|drones?|disparos) (?:cuban[oa]s?|de cuba|desde cuba))\b"
_US_PEOPLE = r"(?:" + _USA + r" (?:\w+ )?(?:sailors?|troops|soldiers?|marines?|service members?|servicemembers?|personnel|citizens|civilians)|\bamericans\b|\b(?:sailors|marines|service members)\b|\bguantanamo\b|\bgtmo\b|\bflorida\b|\bkey west\b|\bmiami\b|\b(?:marineros|militares|soldados) (?:estadounidenses|de " + _USA + r")|\bestadounidenses\b|\b(?:navy|coast guard) (?:ship|cutter|destroyer)\b)"

_DEAL = [_c(p) for p in (
    r"\b(?:" + _USA + r"|\bwashington\b)(?: and|,| y|-) ?(?:cuba|havana|la habana) (?:have )?(?:sign|signed|announce|announced|reach|reached|agree|agreed|seal|sealed|confirm|confirmed|firman|firmaron|anuncian|anunciaron|alcanzan|alcanzaron|acuerdan|acordaron)\b.*\b(?:deal|agreement|accord|cease-?fire|truce|acuerdo|alto el fuego|tregua)\b",
    r"\b(?:cuba|havana|la habana)(?: and|,| y|-) ?(?:the )?(?:" + _USA + r"|\bwashington\b) (?:have )?(?:sign|signed|announce|announced|reach|reached|agree|agreed|seal|sealed|confirm|confirmed|firman|firmaron|anuncian|anunciaron|alcanzan|alcanzaron|acuerdan|acordaron)\b.*\b(?:deal|agreement|accord|cease-?fire|truce|acuerdo|alto el fuego|tregua)\b")]
_NOT_DEAL = _c(r"\b(?:migra\w*|deport\w*|flights?|vuelos|prisoners?|presos|coast guard|baseball|beisbol|mail|fish\w*|talks|to (?:talk|discuss)|dialog\w*|framework|principle|near|close to|cerca de|draft|borrador)\b")


def read(text, hedged):
    """The kinds of event in one headline: a set of (kind, who)."""
    t = re.sub(r"[\"\u201c\u201d\u00ab\u00bb]", '', text)
    t = re.sub(r"(?<!\w)['\u2018\u2019]|(?<=\w)['\u2018\u2019](?!\w)", '', t)
    out = set()
    if hedged(t) or _NOT.search(re.sub(r"\bmay (?=\d)", '', t)):
        return out
    kin = _KIN.search(t)
    for who, rx in _WHO if not kin else ():
        own = _OWN_CAUSE.search(t) and not _VIOLENT.search(t)         # "Raul Castro dies at 95, three days after US strike"
        took = not own and any(p.search(t) for p in _us_took(rx))
        if took:
            out.add(('claim' if _CUBA_SAYS.search(t) and not _US_SAYS.search(t) else 'taken', who))
            if re.search(r"\b(?:" + _KILL + r"|dead|dies|died|muert[oe]|muere|murio|asesinado|abatido|killing|assassinating|murdering|matar|asesinar)\b", t):
                out.add(('died', who))
        else:
            if any(p.search(t) for p in _died(rx) + _slain(rx)):
                out.add(('died', who))
            if not own and any(p.search(t) for p in _in_strike(rx)) and not _OTHER_HAND.search(t) and (_US_SAYS.search(t) or not _CUBA_SAYS.search(t)):
                out.add(('struck', who))
    if re.search(_CUBA + r"|diaz-canel", t):
        if any(p.search(t) for p in _ARMY) and not _NOT_ARMY.search(t):
            out.add(('army', ''))
        if any(p.search(t) for p in _FALLEN):
            out.add(('fallen', ''))
        elif any(p.search(t) for p in _RESIGNED):
            out.add(('resigned', 'president'))
        if any(p.search(t) for p in _SUCCESSOR):
            out.add(('successor', ''))
        if any(p.search(t) for p in _GROUND) and not _OFF_GROUND.search(t):
            out.add(('ground', ''))
        if _LEFT.search(t) and not re.search(r"\bguantanamo\b", t):
            out.add(('left', ''))
        if not cuba_l4_acts._CLAIM_ONLY.search(t):
            fires = any(p.search(t) for p in _FIRES)
            if re.search(_DEATHS, t) and re.search(_CUBAN_HIT, t) and re.search(_US_PEOPLE, t) and not re.search(r"\bkill(?:s|ed)? (?!in |by )(?:\w+ ){0,2}cuban", t):
                out.add(('dead', ''))
                fires = True
            if fires:
                out.add(('both' if _BOTH.search(t) else 'fires', ''))
        if any(p.search(t) for p in _DEAL) and not _NOT_DEAL.search(t):
            out.add(('deal', ''))
    return out


# ── What each event means: the ripple test ─────────────────────────────
PERSON = {'raul': 'Ra\u00fal Castro', 'president': 'Cuba\u2019s president'}
ACT = {
    'died': 'death of %s', 'taken': 'US forces kill or capture %s', 'struck': 'a strike or a raid kills or captures %s, in the week of a US strike or landing', 'claim': 'Cuba says that the US killed or captured %s', 'resigned': 'Cuba\u2019s president leaves office',
    'army': 'Cuban army units refuse orders or fight each other', 'ground': 'US troops in Cuba for more than one day', 'fallen': 'fall of Cuba\u2019s government',
    'exchange': 'the US and Cuba both fire, on more than one day', 'dead': 'a Cuban attack kills people on US soil, on a US ship or at Guant\u00e1namo',
    'strike': 'US strike on Cuba', 'landing': 'US landing in Cuba', 'fires': 'Cuban attack on US forces or US soil',
    'both': 'US and Cuban forces exchange fire'}
SAY = {
    'died': 'Two or more outlets report that %s died.',
    'taken': 'Two or more outlets report that US forces killed or captured %s.',
    'struck': 'Two or more outlets report that %s was killed or captured in a strike or a raid. They do not all name who did it. In the same week, two or more outlets report a US strike or landing in Cuba.',
    'claim': 'Two or more outlets report that Cuba says the US killed or captured %s. We have no confirmation from the US or from two outlets of their own.',
    'resigned': 'Two or more outlets report that Cuba\u2019s president left office.',
    'army': 'Two or more outlets report that Cuban army units refuse orders or fight each other.',
    'ground': 'Two or more outlets report that US troops are still in Cuba more than one day after they landed.',
    'fallen': 'Two or more outlets report that Cuba\u2019s government fell or that the army took power.',
    'exchange': 'Two or more outlets report fire from the US and from Cuba, on more than one day.',
    'dead': 'Two or more outlets report that a Cuban attack killed people on US soil, on a US ship or at Guant\u00e1namo.',
}
RIPPLE = {
    'raul_died': {'local': 'In Cuba, he held no office, so the law needs no new leader. We judge that a managed handover is the most likely result.',
                  'region': 'In the region, Florida and Mexico watch for people who leave by sea.',
                  'world': 'In the world, his death alone changes little.'},
    'president_out': {'local': 'In Cuba, the vice president acts, and the National Assembly elects a new president. The Communist Party picks its own leader.',
                      'region': 'In the region, Florida and Mexico watch for people who leave by sea.',
                      'world': 'In the world, Washington, Moscow and Beijing wait to see who speaks for Cuba.'},
    'taken': {'local': 'In Cuba, the army and the party can close ranks or split. The first days show which.',
              'region': 'In the region, people who leave Cuba by sea usually reach Florida, Mexico or the Caribbean islands first.',
              'world': 'In the world, Russia, China and Iran can use the event against Washington at the UN, and each can choose between protest, aid and force.'},
    'claim': {'local': 'In Cuba, the claim can bring people behind the government, true or not.',
              'region': 'In the region, governments choose whom to believe.',
              'world': 'In the world, Russia, China and Iran can repeat the claim before anyone checks it.'},
    'army': {'local': 'In Cuba, the army holds the state together. A split can end the government.',
             'region': 'In the region, fighting in Cuba can start a departure by sea toward Florida.',
             'world': 'In the world, Washington, Moscow and Beijing can each choose a side.'},
    'war': {'local': 'In Cuba, fuel, power and food were already short, so people feel the fighting at once.',
            'region': 'In the region, Florida, Mexico and the Caribbean islands can see people arrive by sea.',
            'world': 'In the world, Russia and China are Cuba\u2019s main partners, and each can choose between protest, aid and force.'},
    'fallen': {'local': 'In Cuba, nobody is sure to control the police, the power plants and the ports.',
               'region': 'In the region, a gap in power can start a departure by sea toward Florida.',
               'world': 'In the world, Washington, Moscow and Beijing each have a stake in who rules next.'},
}
LEVEL = {'died': 3, 'resigned': 3, 'claim': 3, 'taken': 4, 'struck': 4, 'army': 4}
FIVE = ('fallen', 'dead', 'exchange', 'ground')
FORCE = ('strike', 'landing', 'fires', 'both', 'taken', 'struck', 'army') + FIVE           # an act that starts the L4 clock


def _ripple(kind, who):
    return RIPPLE['raul_died' if (kind, who) == ('died', 'raul') else 'president_out' if kind in ('died', 'resigned') else 'taken' if kind == 'struck' else kind if kind in RIPPLE else 'war']


def _fill(s, who):
    return s % PERSON[who] if '%s' in s else s


def _event(kind, who, rows):
    """rows: [(when, outlet, text, item)]. One event in the shape that the tracker uses."""
    first = {}
    for r in sorted(rows, key=lambda r: r[0], reverse=True):
        first.setdefault(r[1], r)
    sure, act = len(first) >= 2, _fill(ACT[kind], who)
    level = 5 if kind in FIVE else LEVEL.get(kind, 0)
    ripple = _ripple(kind, who)
    return {'grade': 'corroborated' if sure else 'single_source', 'level': level if sure else min(level, 2), 'kind': kind, 'who': who, 'act': act, 'outlets': sorted(first)[:8],
            'say': (_fill(SAY[kind], who) + ' ' + cuba_l4_acts.ripple_line(ripple)) if sure else cuba_l4_acts.SAY['one'] % act,
            'ripple': ripple, 'items': [dict(r[3], outlet=r[1], match_kind='act', trigger_phrase=act) for r in first.values()][:6]}


def _time(v):
    try:
        t = v if isinstance(v, datetime) else datetime.fromisoformat(str(v).replace('Z', '+00:00'))
        return t if t.tzinfo else t.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def day(v):
    t = _time(v)
    return '%s %d, %d' % (t.strftime('%B'), t.day, t.year) if t else ''


def _pair(rows, after=None):
    """The date of the first report that a second outlet joins within a day, or None."""
    rows = sorted((r[0], r[1]) for r in rows if after is None or r[0] >= after)
    return next((d for d, o in rows if any(o2 != o and timedelta(0) <= d2 - d <= DAY for d2, o2 in rows)), None)


_AGAIN = _c(r"\b(?:again|second|third|fourth|another|fresh|renewed|new|more|segund[oa]|tercer[oa]?|otr[oa]s?|nuev[oa]s?|de nuevo|otra vez|nuevamente)\b")
_LOOKS_BACK = _c(r"\b(?:after|since|following|days? (?:after|later)|weeks? (?:after|later)|tras|despues|desde|in the wake)\b")


def _new_act(rows, last, now):
    """The date of a new act of a kind that is already on record, or None. See the clock rules at the top."""
    outlets = lambda rs, a, b: len({r[1] for r in rs if a <= r[0] < b})
    rows = [r for r in rows if not _LOOKS_BACK.search(r[2])]          # "Two cruise ships change course after US strikes on Cuba"
    again = [r for r in rows if _AGAIN.search(r[2])]
    for d in sorted({r[0] for r in rows}):
        if d <= last + timedelta(hours=12) or d < now - timedelta(days=4):          # the three days before must be in view
            continue
        if any(r[0] == d for r in again) and outlets(again, d, d + DAY) >= 2 and outlets(again, d - 3 * DAY, d) < 2:
            return d
        n, before = outlets(rows, d, d + DAY), max(outlets(rows, d - k * DAY, d - (k - 1) * DAY) for k in (1, 2, 3))
        if n >= BURST and n >= 2 * before:
            return d
    return None


def update(rows, saved=None, now=None, first_strike=None):
    """(events, state). rows: [(when, outlet, folded headline, item, US act: 'strike'|'landing'|'')] of the last 8 days,
    with 'read' done here. first_strike: the day of the first strike that us_cuba_state.py keeps."""
    now = now or datetime.now(timezone.utc)
    from evidence_gate import is_hedged
    seen = {}
    for when, outlet, text, item, us in rows:
        r = (when, outlet, text, item)
        if us:
            seen.setdefault((us, ''), []).append(r)
        for k in read(text, is_hedged):
            seen.setdefault(k, []).append(r)
    s = dict(saved) if isinstance(saved, dict) else {}
    acts = {k: dict(v) for k, v in (s.get('acts') or {}).items() if isinstance(v, dict) and _time(v.get('last'))}

    def note(kind, who=''):
        """Put a confirmed act on record. True when the record holds it."""
        rs, key = seen.get((kind, who)) or [], kind + (':' + who if who else '')
        old, d = acts.get(key), _pair(rs)
        if old:
            new = _new_act(rs, _time(old['last']), now)
            if new:
                old.update(last=new.isoformat(), dates=(old.get('dates') or [old['last']])[-20:] + [new.isoformat()])
                old.update(_keep(rs, new))
        elif d:
            start = min(d, _time(first_strike) or d) if kind == 'strike' else d
            acts[key] = {'first': start.isoformat(), 'last': start.isoformat(), 'dates': [start.isoformat()], **_keep(rs, d)}
        return key in acts

    def _keep(rs, d):
        near = {}
        for r in sorted(rs, key=lambda r: r[0]):
            if r[0] >= d:
                near.setdefault(r[1], r)
        it = next(iter(near.values()))
        return {'outlets': sorted(near)[:8], 'item': {'title': str(it[3].get('title') or '')[:300], 'url': it[3].get('url') or it[3].get('link') or '', 'outlet': it[3].get('name') or it[1], 'publishedAt': it[0].isoformat()}}

    events = {}
    named_us = {r[1] for k in ('strike', 'landing') for r in seen.get((k, '')) or []}
    # Rules 1 and 2: the leaders. The highest one leads.
    for who in ('raul', 'president'):
        # No striker is named: the death counts for rule 2 only while two or more outlets name a US strike or landing.
        us, bare, taken = named_us, seen.pop(('struck', who), []), seen.get(('taken', who)) or []
        if bare and len(us | {r[1] for r in taken}) >= 2 and len({r[1] for r in taken}) < 2:
            seen[('taken' if 'taken:' + who in acts else 'struck', who)] = taken + bare
            if 'taken:' + who not in acts and len({r[1] for r in taken + bare}) >= 2:
                note('struck', who)
        for kind in ('taken', 'struck', 'claim', 'died', 'resigned'):
            rs = seen.get((kind, who))
            if not rs:
                continue
            ev = _event(kind, who, rs)
            if 'leader' not in events or ev['level'] > events['leader']['level']:
                events['leader'] = ev
        if len({r[1] for r in seen.get(('taken', who)) or []}) >= 2:
            if 'struck:' + who in acts:                                          # the same act, now with the name of the striker
                acts['taken:' + who] = acts.pop('struck:' + who)
            note('taken', who)
    if seen.get(('army', '')):                                                   # rule 3
        events['army'] = _event('army', '', seen[('army', '')])
        note('army')
    for kind in ('strike', 'landing', 'fires', 'both', 'fallen', 'dead'):
        note(kind)

    # Rule 4: L5.
    def pick(kind, rs):
        ev = _event(kind, '', rs)
        return ev if ev['grade'] == 'corroborated' else None
    five = [pick(k, seen.get((k, '')) or []) for k in ('fallen', 'dead')]
    landed = _time((acts.get('landing') or {}).get('last'))
    if landed and now - landed <= timedelta(days=HOLD_DAYS):
        on = [r for r in seen.get(('ground', '')) or [] if r[0] >= landed + DAY]
        gone = _pair(seen.get(('left', '')) or [], landed)
        five.append(pick('ground', [r for r in on if not gone or r[0] > gone + DAY]))
    dates = lambda *kinds: sorted(_time(d) for k in kinds for d in (acts.get(k) or {}).get('dates') or [])
    days_apart = lambda ds: len(ds) >= 2 and ds[-1] - ds[0] >= timedelta(hours=20)
    ours, theirs = dates('strike', 'landing', 'both'), dates('fires', 'dead', 'both')
    end = max(ours + theirs, default=now)
    ours, theirs = ([d for d in ds if end - d <= timedelta(days=7)] for ds in (ours, theirs))
    shots = (seen.get(('fires', '')) or []) + (seen.get(('both', '')) or [])
    if days_apart(ours) and days_apart(theirs) and shots:
        five.append(pick('exchange', shots))
    for ev in five:
        if ev:
            newest = max(r[0] for r in (shots if ev['kind'] == 'exchange' else seen.get((ev['kind'], '')) or []))
            old5 = s.get('five') or {}
            if not old5 or FIVE.index(ev['kind']) <= FIVE.index(old5.get('kind') if old5.get('kind') in FIVE else 'ground') or now - (_time(old5.get('last')) or now) > timedelta(days=KEEP_L5_DAYS):
                s['five'] = {'kind': ev['kind'], 'last': newest.isoformat(), 'since': old5.get('since') if old5.get('kind') == ev['kind'] else now.isoformat(),
                             'say': ev['say'], 'act': ev['act'], 'outlets': ev['outlets'], 'ripple': ev['ripple'], 'item': {'title': ev['items'][0].get('title') or '', 'url': ev['items'][0].get('url') or '', 'outlet': ev['items'][0].get('name') or ev['items'][0]['outlet']}}
            key = ev['kind']
            if key in ('ground', 'exchange'):
                at = max(ours + theirs) if key == 'exchange' else newest         # fighting on the ground goes on while outlets report it
                acts[key] = {'first': (acts.get(key) or {}).get('first') or at.isoformat(), 'last': at.isoformat(), 'outlets': ev['outlets'], 'item': s['five']['item']}
    f = s.get('five') or {}
    if f and now - (_time(f.get('last')) or now) > timedelta(days=KEEP_L5_DAYS):
        s.pop('five', None)
        f = {}
    if f:
        events['five'] = {'grade': 'corroborated', 'level': 5, 'kind': f['kind'], 'who': '', 'act': f['act'], 'outlets': f['outlets'], 'say': f['say'], 'ripple': f['ripple'],
                          'items': [dict(f['item'], match_kind='act', trigger_phrase=f['act'])]}

    # Rule 5: the clock.
    live = {k: v for k, v in acts.items() if k.split(':')[0] in FORCE}
    s.update(version=__version__, acts=acts, ts=now.isoformat())
    deal = _pair(seen.get(('deal', '')) or [])
    if deal:
        had = _time(s.get('deal'))
        s['deal'] = (had if had and deal - had < 14 * DAY else deal).isoformat()          # later stories do not move the day of the deal
    s['floor'], s['until'], s['line'], s['reason'], s['act'] = 0, None, '', '', None
    if live:
        key = max(live, key=lambda k: live[k]['last'])
        a, kind, who = live[key], key.split(':')[0], (key.split(':') + [''])[1]
        last, until = _time(a['last']), _time(a['last']) + timedelta(days=HOLD_DAYS)
        calm = _time(s.get('deal'))
        if calm and calm >= last:
            until = min(until, calm + timedelta(days=DEAL_QUIET_DAYS))
        act = _fill(ACT[kind], who)
        what = act[0].lower() + act[1:] if not act.startswith(('US', 'Cuba')) else act
        s['until'] = until.isoformat()
        s['act'] = {'kind': kind, 'who': who, 'act': act, 'last': a['last'], 'item': a.get('item') or {}, 'outlets': a.get('outlets') or []}
        if now < until:
            s['floor'] = 4
            s['line'] = 'L4 stays until %s if no new act follows.' % day(until)
            s['reason'] = 'the last act was on %s (%s), and %s' % (day(last), what, 'the deal between the two governments is less than %d quiet days old' % DEAL_QUIET_DAYS if calm and calm >= last
                                                                       else '30 days without a new act have not passed')
        else:
            s['floor'] = 3
            s['line'] = 'The last act was on %s (%s). No new act followed, so L4 ended on %s.' % (day(last), what, day(until))
            s['reason'] = 'the last act was on %s (%s), and the conflict between the two governments is not settled' % (day(last), what)
    return events, s


def ended(state):
    """True when the clock of the last act ran out: old headlines about it cannot hold L4."""
    return (state or {}).get('floor') == 3


def say(state):
    """The clock in one or two sentences, for a week without a fresh report of the act."""
    a = (state or {}).get('act')
    if not a:
        return ''
    return state['line'] if ended(state) else 'The last act was on %s (%s). %s' % (day(a['last']), a['act'], state['line'])


def public(state):
    """The part of the record that the page and the API show."""
    s = state or {}
    return {k: s.get(k) for k in ('version', 'floor', 'until', 'line', 'reason', 'act', 'deal')}
