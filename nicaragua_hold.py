"""
nicaragua_hold.py -- Asifah Analytics -- WHA backend
v1.0.0 -- 1 January 2027

NICARAGUA'S LEVEL RULES (agreed on December 31, 2026)

  RESTS AT L2 while the US emergency measures and tariffs stand and the succession is open.
  Each event below needs two or more outlets in the last 7 days. A claim by one side is shown
  as a claim, and it sets no level. Words stop at L3.

  L5  fallen    the government is forced out: a coup that succeeds, or foreign forces take the leaders
      ground    US troops land and stay, or strikes go on for days
      civil     army and police, or two parts of the army, fight in several places
      dead      violence kills 100 or more people
  L4  strike    any US strike, raid or seizure on Nicaraguan soil or in its ports
      shooting  armed units shoot at each other over power, or a coup fails
      crackdown a crackdown kills 10 or more people
      border    a deadly clash with Costa Rican, Honduran or Colombian forces
      flight    10,000 or more people flee across a border in days
      unlisted  an event that this list does not name, when another country acts on it
  L3  force     a US official threatens force there by name
      contested the army refuses, or two people claim power
      bases     Russia or China sends combat aircraft, missiles or warships
      street    protests in several towns
      arrests   army commanders are arrested
      exile     a court or a police force ties an attack on exiles abroad to Managua
      trade     the US ends the trade agreement for Nicaragua
  L1  the US lifts the tariffs or the emergency, the prisoners are free, and 30 quiet days follow

ORTEGA DIES OR STEPS DOWN
  A quiet handover to Rosario Murillo is L2 by itself. The ripple decides: L3 when it is contested,
  L4 when there is shooting. The handover counts only on an official word or on two major news
  agencies. Death rumors spread in December 2026 and nobody confirmed them. A rumor is shown as
  unconfirmed, and it moves nothing.

THE CLOCKS
  * L3, L4 and L5 stay for 7 days after the newest report.
  * A US strike is counted from the day of the strike, not from the newest look back at it:
    L4 for 7 days, then L3 until 30 quiet days pass. Two outlets that say "again", "second" or
    "new" start the clock again. So do five outlets in one day after three quiet days.

WHAT DOES NOT COUNT
  A plan, a wish, a question, a doubt, a denial, a look back (2018 above all), a film, an opinion.
  "Nicaragua condemns the US strike on Cuba" is not a strike on Nicaragua.
  A retired general who is arrested. A senator who calls for force: a senator does not set policy.
  The state's own claim that it stopped a coup.

  The headline decides, never the article text and never a social post. On any error the resting
  level holds. No fetch, no AI call. One Redis record: nicaragua:hold_state.

COPYRIGHT (c) 2025-2027 Asifah Analytics. All rights reserved.
"""

import re
from datetime import datetime, timedelta, timezone

import armed_groups as G
from haiti_hold import _day, _headline, _ts, fold

__version__ = '1.1.0'   # Jan 1 2027 (b): reads a headline clause by clause, so a reaction ("Ortega vows retaliation") does not hide the act; what Managua alone claims sets no level

KEY = 'nicaragua:hold_state'
RESTING_LEVEL = 2
WINDOW_HOURS = 7 * 24
KEEP_DAYS = 7
QUIET_DAYS = 30
AFTER_STRIKE_DAYS = 30
BURST = 5                          # outlets in one day that make a new strike without the word "again"
RECORD_TTL_HOURS = 24 * 400
MASS_CRACKDOWN, MASS_VIOLENCE, MASS_FLIGHT = 10, 100, 10000

REST = 'the US emergency measures and tariffs still stand, and it is not settled who rules after Daniel Ortega'


def _c(p):
    return re.compile(p, re.I)


# ── who and where (the text is folded: lower case, no accents) ─────────
_NI = (r"(?:\bnicaragu\w*|\bmanagua\b|\bdaniel ortega\b|\brosario murillo\b|\bortega(?:[ -]| y | and )murillo\b|\bsandinist\w*|\bregimen (?:de )?ortega\b|\bortega(?:'s)? (?:regime|government)\b"
       r"|\bortega\b(?=.*\bmurillo\b)|\bmurillo\b(?=.*\bortega\b))")      # both names in one headline mean Nicaragua
_HERE = _c(_NI)
_SOIL = (r"(?:\bnicaragua\b(?!'s (?:exports?|gold|coffee|goods|trade|economy|leaders?))|\bnicaraguan (?:soil|territory|ports?|waters|bases?|air ?base|airports?|capital|army|military|coast|city|town|government buildings?)\b|"
         r"\b(?:suelo|territorio|puertos?|aguas|bases?|ejercito) (?:de )?nicaragu\w+|\bmanagua\b|\bcorinto\b|\bpunta huete\b|\bbluefields\b|\bpuerto cabezas\b|\bbilwi\b|\bpuerto sandino\b)")
_USA = (r"(?:\bus\b|\bu\. ?s\.|\busa\b|\bunited states\b|\bamerican\b|\bwashington\b|\bpentagon\w*|\bwhite house\b|\bsouthcom\b|\btrump\b|\bhegseth\b|\brubio\b|"
        r"\bee\.? ?uu\b\.?|\beeuu\b|\bestados unidos\b|\bestadounidens\w+|\bcasa blanca\b|\bcomando sur\b)")
# Other countries. One of these between the act and Nicaragua takes the headline out.
_ELSE = (r"(?:\bcub(?:a|an|ans|ano|anos|ana|anas)\b|\bhavana\b|\bhabana\b|\bvenez\w+|\bcaracas\b|\biran\w*|\bteheran\b|\btehran\b|\bmexic\w+|\bcolombia\w*|\becuador\w*|\bhaiti\w*|\bpanam\w+|"
         r"\bukrain\w*|\bucrania\w*|\bisrael\w*|\bgaza\b|\bsyria\w*|\bsiria\b|\byemen\w*|\bnigeria\w*|\bbolivia\w*|\bcaribbean\b|\bcaribe\b|\bpacific\w*|\bboats?\b|\blanchas?\b|\bvessels?\b)")

# Not an event: a plan, a doubt, a question, a wish, a look back.
_HEDGE = _c(
    r"\?|(?:^|: )(?:how|why|como|cuando|when)\b|\b(?:could|may(?! \d)|might|would|if|unless|plans?|planned|planning|propos\w*|consider\w*|weigh\w*|mull\w*|threat\w*|warn\w*|fear\w*|risk\w*|seek\w*|wants?|urg(?:e|es|ed|ing)|calls? (?:for|on)|demands?|"
    r"ready to|set to|prepar\w*|poised|avoid\w*|prevent\w*|postpon\w*|rumou?r\w*|reported(?:ly)?|unconfirmed|alleged(?:ly)?|scenarios?|what(?! we know)|when will|vow(?:s|ed|ing)?|promis\w*|promet\w*|to (?:end|lift|strike|attack|invade)|(?:will|shall|going to|about to)(?! not)|talk of|prospect\w*|possib\w*|likely|imminent|loom\w*|expected|hints?|debates?|suggests?|war games?|"
    r"podria\w*|puede\w*|habria\w*|si|propone\w*|propuesta\w*|evalua\w*|estudia\w*|amenaz\w*|advierte\w*|alerta\w*|riesgo\w*|teme\w*|temor\w*|quiere\w*|busca\w*|pide\w*|piden|exige\w*|exigen|llama a|planea\w*|"
    r"evita\w*|rumor\w*|supuest\w*|presunt\w*|escenarios?|que pasaria|por que|sin confirmar|posible\w*|inminente\w*|probable\w*|sera[n]?|va a|van a|"
    r"anniversar\w*|aniversario|years? (?:ago|after|since|on|later)|hace \w+ anos|a \w+ anos de|\w+ anos despues|remember\w*|recuerd\w*|conmemor\w*|histor\w*|"
    r"film\w*|pelicula|documental|documentary|book|libro|opinion|analysis|analisis|podcast|encuesta|poll|1[89]\d\d|20[01]\d|202[0-5])\b")
_DENY = _c(r"\b(?:den(?:y|ies|ied)|(?<!se )nieg\w+|(?<!se )nego|(?<!se )negaron|desmient\w+|desmintio|descart\w+|rules? out|ruled out|fake|hoax|bulo|false|falsa|falso|no (?:hay|hubo|us|u\.s\.|american|strikes?|attacks?|troops|ataco|bombardeo|es cierto)|not|never|nunca|without evidence|sin evidencia)\b")

# ── a US strike, raid or seizure on Nicaraguan soil ─────────────────────
_GAP = r"(?:[\s,:'\"-]+(?!" + _ELSE[3:-1] + r")[\w'.-]+){0,%d}?[\s,:'\"-]+"
_FAR = r"(?:[\s,:'\"-]+(?!" + _ELSE[3:-1] + r"|(?:and|y|as|while|mientras|after|tras|amid|but|pero)\b)[\w'.-]+){0,%d}?[\s,:'\"-]+"     # the same, and the sentence does not turn
_HITS = (r"(?:(?:air ?|drone |missile |military )?(?:strikes?|struck)(?! (?:a |an |the |new |trade |mineral ){0,3}(?:deals?|accords?|agreements?|pacts?|balance|tone|chord)\b)(?! down)|airstrikes?|bomb(?:s|ed|ing|ings|ards?|arded)?|raid(?:s|ed)?|attack(?:s|ed)?|invade[sd]?|"
         r"ataca(?:n|ron|do)?|ataco|ataques?|bombardea(?:n|ron|do)?|bombardeo[s]?|bombardeo|invade[n]?|invadio|invadieron|bombardear[ao]n?|atacar[ao]n?|invadier[ao]n?|incursion(?:es)?|redada)")
_SEIZE = r"(?:seiz(?:e|es|ed)|board(?:s|ed)|impound(?:s|ed)|storm(?:s|ed)|incauta(?:n|ron|do)?|incauto|confisca(?:n|ron)?|aborda(?:n|ron)?|toma(?:n|ron)?|tomo)"
_ON = r"(?:on|in|at|against|near|inside|into|en|contra|a|al|sobre|de)"
_US_HIT = [
    _c(_USA + _GAP % 4 + _HITS + _FAR % 6 + _SOIL),                                     # US warplanes bomb Managua airport / EE.UU. ataca base en Nicaragua
    _c(_USA + r"[ -](?:\w+ )?(?:war ?planes?|planes?|aircraft|jets?|bombers?|drones?|missiles?|helicopters?|gunships?|warships?|navy|marines|troops|forces|air ?strikes?|aviones|cazas|misiles?|helicopteros|buques|tropas|fuerzas)"
       r" (?:hits?|pounds?|pounded|targets?|targeted|destroys?|destroyed|strafes?|strafed|golpe\w+|alcanz\w+|impact\w+|destruy\w+)\b" + _FAR % 3 + _SOIL),          # US warplanes hit Nicaraguan base
    _c(r"\b(?:aviones|cazas|bombarderos|drones|misiles|helicopteros|buques|tropas|fuerzas|marines) (?:\w+ )?(?:de )?(?:los )?" + _USA
       + r" (?:golpean?|golpearon|alcanzan?|alcanzaron|impactan?|impactaron|destruyen|destruyeron)\b" + _FAR % 3 + _SOIL),      # Aviones de EE.UU. golpean base en Nicaragua
    _c(r"\b" + _HITS + r"\b" + _GAP % 2 + _USA + _GAP % 4 + r"\b" + _ON + r"\b" + _GAP % 3 + _SOIL),      # ataque de EE.UU. en Nicaragua
    _c(_SOIL + _GAP % 3 + r"(?:hit|struck|bombed|attacked|raided|shaken|bombardead[oa]|atacad[oa]|golpead[oa])" + _GAP % 3 + r"(?:by|in|as|por|tras|en)\b" + _GAP % 2 + _USA),
    _c(_USA + _GAP % 4 + _SEIZE + _GAP % 6 + r"\b(?:in|at|en)\b" + _GAP % 3 + r"(?:nicaraguan (?:ports?|waters|soil|territory)|nicaragua|corinto|puerto cabezas|puerto sandino|bluefields|managua|(?:puertos?|aguas) (?:de )?nicaragu\w+)\b")]
_NOT_HIT = _c(
    r"\b(?:sanction\w*|sancion\w*|tariffs?|arancel\w*|visas?|treasury|tesoro|lawsuit\w*|courts?|corte|embass\w*|embajad\w*|church\w*|iglesia\w*|press|prensa|journalist\w*|periodist\w*|democracy|democracia|human rights|derechos humanos|"
    r"verbal\w*|cyber\w*|ciber\w*|workers?|huelga|hunger|baseball|beisbol|boxe\w*|futbol|soccer|contra war|contras|marines in 19|iran-contra|drills?|exercises?|ejercicios?|joint|conjunt\w*|drug (?:lab|bust)|"
    r"exile\w*|exiliad\w*|in costa rica|en costa rica|lightning|earthquake|terremoto|sismo|storm\b|hurricane|huracan|tormenta|speech|discurso|rhetoric|tweet\w*|post)\b|\b(?:trump|rubio|hegseth|white house|washington|casa blanca) (?:attack(?:s|ed)|ataca|ataco)\b")
_OTHER_SPEAKS = _c(  # "Nicaragua condemns the US strike on ..." is a comment
    r"\b(?:nicaragua|managua|ortega|murillo|regimen|dictadura|gobierno de nicaragua|sandinist\w*)\b[^,;]{0,40}\b(?:condemn\w*|reject\w*|denounc\w*|slam\w*|silen\w+|reacts?|react(?:ion|ed)\w*|respond\w*|condena\w*|rechaza\w*|repudia\w*|denuncia\w*|calla\w*|reaccion\w*|responde\w*|guarda silencio|solidari\w*)\b")
_MANAGUA = r"(?:\bnicaragua\b|\bmanagua\b|\b(?:daniel )?ortega\b|\b(?:rosario )?murillo\b|\bnicaraguan (?:government|army|officials?|police|regime)\b|\b(?:gobierno|ejercito|regimen) de nicaragua\b)"
_ITS_CLAIM = _c(  # "Nicaragua says the US bombed a base": one side's claim, and a claim sets no level
    r"^" + _MANAGUA + r" (?:says?|said|claims?|alleges?|accuses?|dice|dijo|asegura|afirma|acusa a|denuncia)\b(?: that| que)?(?: the| a| un| una| los| las)?" + _GAP % 2 + r"?(?:" + _USA + r"|" + _HITS + r")")
_ITS_TOLL = _c(   # "Nicaragua says US strikes killed five": the strikes are stated, and the count is its claim
    r"^" + _MANAGUA + r" (?:says?|said|dice|dijo|asegura|afirma|informa)\b(?: that| que)?(?: the| los| las)? ?(?:" + _USA + r"(?: (?:air|drone|military|missile))? ?(?:air ?)?(?:strikes?|raids?|attacks?|bombing)|(?:ataques?|bombardeos?) (?:de )?(?:los )?" + _USA + r")"
    r" (?:have |has |han |ha )?(?:kill\w*|wound\w*|left|leaves?|destroy\w*|mat\w+|dej\w+|destruy\w+|hir\w+)\b")
_ITS_ANSWER = _c(  # "Ortega condemns US strikes on Managua": the strikes are stated
    r"\b(?:condemn\w*|slam\w*|respond\w* to|reacts? to|condena\w*|repudia\w*|responde\w* a|reacciona\w* a|rechaza\w*)\b(?: the| los| las| el)?" + _GAP % 1 + r"?(?:" + _USA + _GAP % 2 + _HITS + r"|" + _HITS + _GAP % 2 + _USA + r")" + _GAP % 2 + r"\b" + _ON + r"\b" + _GAP % 2 + _SOIL)
_AGAIN = _c(r"\b(?:again|second|third|another|more|new|fresh|further|continu\w*|renew\w*|otra vez|de nuevo|nuev[oa]s?|segund[oa]|tercer[oa]?|otr[oa]s?|continua\w*|mas ataques)\b")

# ── a US threat of force, by name ───────────────────────────────────────
_OFFICIAL = (r"(?:\bus\b|\bu\. ?s\.|\bunited states\b|\bwashington\b|\bpentagon\w*|\bwhite house\b|\bsouthcom\b|\btrump\b|\bhegseth\b|\brubio\b|\bvance\b|\blandau\b|\bsegura\b|\bstate department\b|"
             r"\bee\.? ?uu\b\.?|\beeuu\b|\bestados unidos\b|\bcasa blanca\b|\bcomando sur\b|\bpentagono\b|\bdepartamento de estado\b|\bsubsecretario de estado\b)")
_FORCE = (r"(?:(?:air|military|drone|missile)?[ -]?strikes?|air ?strikes?|military (?:action|force|operations?|intervention|options?)|bomb(?:s|ing)?|invad\w+|invasion|raids?|attack(?:s|ing)?|use of force|force|ground operations?|capture|"
          r"ataques?|atacar|bombarde\w+|accion(?:es)? militar\w*|fuerza(?: militar)?|uso de la fuerza|intervencion(?: militar)?|operacion(?:es)? militar\w*|opcion(?:es)? militar\w*|invasion|invadir)")
_THREAT = (r"(?:threaten\w*|vows?|vowed|weighs?|weighing|considers?|considering|plans?|planning|prepares?|preparing|ready|may|might|could|will|orders?|warns? of|"
           r"amenaza\w*|evalua\w*|considera\w*|contempla\w*|planea\w*|prepara\w*|promete\w*|podria\w*|puede\w*|ordena\w*|lista para|listo para|advierte\w* (?:de|con))")
_US_THREAT = [
    _c(_OFFICIAL + r".{0,70}?\b" + _THREAT + r"\b.{0,70}?\b" + _FORCE + r"\b" + _GAP % 4 + _NI),
    _c(_OFFICIAL + r".{0,70}?\b" + _THREAT + r"\b" + _GAP % 3 + _NI + r".{0,40}?\b(?:with|con)\b.{0,30}?\b" + _FORCE + r"\b"),
    _c(r"\b(?:(?:all|every) (?:of )?(?:the |our )?(?:military )?|military )options?\b.{0,30}\b(?:on (?:the )?table|open)\b|\b(?:todas las opciones(?: militares)?|opciones militares|opcion militar)\b.{0,30}\b(?:sobre la mesa|en la mesa|abiertas?)\b"),
    _c(r"(?:\btrump\b|\bhegseth\b|\brubio\b|\bwhite house\b|\bcasa blanca\b)[^;]{0,60}?" + _NI + r"[^;,]{0,20}?\b(?:is |could be |may be |will be |es |sera |podria ser )?(?:next|el siguiente|la siguiente|el proximo|la proxima)\b"),
    _c(_OFFICIAL + r".{0,60}?\b" + _FORCE + r"\b" + _GAP % 4 + _NI + r".{0,40}\b(?:on the table|an option|possible|sobre la mesa|una opcion|posible)\b"),
    _c(_OFFICIAL + r".{0,60}?\b(?:not|no|refuses? to|se niega a|sin) (?:rul(?:e|es|ing) out|descarta\w*)\b.{0,50}?\b" + _FORCE + r"\b" + _GAP % 4 + _NI)]
_YOU_NEXT = _c(_OFFICIAL + r"[^;]{0,40}?\b(?:warns?|warned|tells?|told|says? to|threatens?|advierte|advirtio|dice|dijo|amenaza)\b(?: a)? (?:\w+ ){0,2}?(?:ortega|murillo|nicaragua|managua)\b[^;]{0,12}?\b(?:you're|you are|you will be|you'll be|he's|he is|eres|sos|seras|es|sera)\b(?: the| el| la)? (?:next|siguiente|proxim[oa])\b")
_NO_THREAT = _c(
    r"\b(?:senator\w*|senador\w*|sen\.|rep\.|lawmakers?|congress\w*|congresist\w*|legislador\w*|republican\w*|scott|salazar|gimenez|cruz|graham|former|ex ?-?(?:embajador|ambassador|funcionario|presidente)|expert\w*|analyst\w*|analista\w*|expertos?|"
    r"opposition|oposicion|opositor\w*|exile\w*|exiliad\w*|no plans?|no military|no (?:air ?|drone |more )?(?:strikes?|attacks?|invasion|force|ataques?)|sin planes|rul(?:es|ed|ing) out|off the table|tariffs?|arancel\w*|sanctions?|sanciones|visas?|trade|"
    r"task force|air force one|police force|fuerza laboral|workforce|seen as|viewed as|vist[oa]s? como|pressure (?:target|campaign)|blanco de presion|what|how|why|could trump|que pasaria|por que|como)\b|\?|\b(?:anniversar\w*|1[89]\d\d|20[01]\d|202[0-5])\b")
_ALL_OPTIONS = _US_THREAT[2]

# ── power at home ───────────────────────────────────────────────────────
_ARMY = (r"(?:\barmy\b|\bmilitary\b|\barmed forces\b|\btroops\b|\bsoldiers\b|\bgenerals?\b|\bofficers\b|\bcommanders?\b|\btanks?\b|\bejercito\b|\bmilitares\b|\bfuerzas armadas\b|\btropas\b|\bsoldados\b|\bgenerales\b|\baltos mandos\b|\bmandos militares\b|\bcupula militar\b|\btanques\b)")
_POLICE = r"(?:\bpolice\b|\bpolicia\w*|\bparamilitar\w*|\bantimotines\b|\bescoltas?\b|\bpresidential guard\b|\bguardia presidencial\b)"
_TOP = r"(?:\b(?:daniel |rosario )?(?:ortega|murillo)\b|\bcopresident\w*|\bco-president\w*|\bregimen\b|\bregime\b|\bgovernment\b|\bgobierno\b|\bsucesion\b|\bsuccession\b|\bsuccessor\b|\bsucesora?\b)"
_REFUSES = [
    _c(_ARMY + r".{0,40}?\b(?:refuse[sd]? (?:to )?(?:recogni[sz]e|obey|back|accept|support|swear)|reject(?:s|ed)?|do(?:es)? not recogni[sz]e|disobey\w*|turn(?:s|ed)? (?:on|against)|break(?:s)? with|broke with|withdraw(?:s)? support)\b.{0,40}?" + _TOP),
    _c(_ARMY + r".{0,40}?\b(?:se nieg\w+ a (?:reconocer|obedecer|respaldar|aceptar)|no reconoce\w*|desconoce\w*|rechaza\w* a|desobedece\w*|rompe\w* con|retira\w* (?:su |el )?(?:apoyo|respaldo))\b.{0,40}?" + _TOP),
    _c(r"\b(?:two|rival|dos)\b.{0,20}\b(?:claim|claims|claimants?|presidents?|se disputan|reclaman|presidentes)\b.{0,30}\b(?:power|presidency|president|poder|presidencia)\b"),
    _c(r"(?<!murillo )\b(?:declares? (?:himself|herself)|proclaims? (?:himself|herself)|se (?:auto)?proclama|se declara|se autoproclama)\b.{0,20}\b(?:president\w*|jef[ea] de estado|leader)\b")]
_NOT_CONTEST = _c(r"\b(?:exile\w*|exiliad\w*|exilio|opposition|oposicion|opositor\w*|murillo se (?:auto)?proclama|historian|reject(?:s|ed)? (?:claims?|reports?|un report)|rechaza\w* a? ?(?:ee|estados|sancion\w*|acusacion\w*|informe))\b")
_HELD = r"(?:arrest(?:s|ed)?|detain(?:s|ed)?|jail(?:s|ed)?|imprison(?:s|ed)?|arresta(?:n|ron|do|dos)?|detien\w+|detuv\w+|detenid\w+|captura(?:n|ron|do|dos)?|encarcela(?:n|ron|do|dos)?|apresa(?:n|ron|do|dos)?)"
_RANK = r"(?:army (?:chief|commander|general|officers?)|(?:top|senior) (?:generals?|officers?|commanders?)|generals?|military commanders?|colonels?|general(?:es)?(?: de brigada| del ejercito| de brigada)?|jefe del ejercito|comandantes? (?:del ejercito|militar\w*|regional\w*)|coronel(?:es)?|altos? mandos?(?: militar\w*)?|mandos militares)"
_ARRESTS = [_c(r"\b" + _HELD + r"\b.{0,40}?\b" + _RANK + r"\b"), _c(r"\b" + _RANK + r"\b.{0,40}?\b" + _HELD + r"\b")]
_NOT_COMMANDER = _c(r"'s (?:son|daughter|wife|brother|aide)\b|\b(?:hij[oa] de|son of|esposa de|retir\w+|ex-? ?(?:general\w*|militar\w*|jefe|comandante|coronel)|former|police|policia\w*|comandantes? de la revolucion|narco\w*|drug\w*|attorney general|general (?:strike|election|assembly|secretary)|secretario general|fiscal general|procurador\w* general|director general|en general|asamblea general|costa ric\w*|hondur\w*|costarric\w*)\b")

_SHOTS = r"(?:exchang\w+ (?:of )?(?:gun)?fire|exchang\w+ shots|open(?:s|ed)? fire|shoot-?outs?|gun ?(?:battles?|fights?|fire)|firefights?|clash(?:es|ed)?|fight(?:s|ing)?|fought|mutin\w+|tiroteos?|balacera|enfrentamientos?|se enfrentan|combates?|intercambi\w+ (?:de )?(?:disparos|fuego)|disparos|se sublev\w+|sublevacion|motin militar|se amotin\w+|rebelion militar)"
_UNITS = [
    _c(_ARMY + r".{0,50}?\b" + _SHOTS + r"\b.{0,40}?(?:" + _POLICE + r"|\bpresidential compound\b|\bel carmen\b|\brival\b|\beach other\b|\bentre si\b|\bloyal\w*|\bleales\b)"),
    _c(_POLICE + r".{0,50}?\b" + _SHOTS + r"\b.{0,40}?" + _ARMY), _c(r"\b" + _SHOTS + r"\b.{0,40}?\b(?:between|entre)\b.{0,30}?(?:" + _ARMY + r".{0,30}?" + _POLICE + r"|" + _POLICE + r".{0,30}?" + _ARMY + r"|\brival\b|\bfacciones\b|\bunidades\b)"),
    _c(r"(?:" + _ARMY + r".{0,20}?" + _POLICE + r"|" + _POLICE + r".{0,20}?" + _ARMY + r").{0,25}?\b" + _SHOTS + r"\b"),
    _c(_ARMY + r"(?: units?| unidades)?.{0,15}?\b(?:mutin(?:y|ies|ied)|rebels?|rebelled|revolts?|se sublev\w+|se amotin\w+|se rebel\w+)\b"),
    _c(r"\b(?:failed|attempted|bloody) (?:military )?coup\b|\bcoup (?:attempt )?(?:fails|failed|collapses|under ?way)\b|\b(?:golpe|intento de golpe)(?: de estado| militar)?\b.{0,20}\b(?:fracasa\w*|fallido|en marcha|en curso)\b|\b(?:fracasa|fallido) (?:el |un )?(?:intento de )?golpe\b")]
_NOT_UNITS = _c(r"\b(?:says?|said|claims?|accus\w*|acusa\w*|denuncia\w*|asegura\w*|dice\w*|golpistas?|fuerza naval|gang\w*|pandill\w*|narco\w*|drug\w*|settlers?|colonos?|miners?|mineros?|guiriser\w*|costa ric\w*|costarric\w*|hondur\w*|hondure\w*|colombia\w*|prison\w*|carcel\w*|fans?|hinchas|verbal\w*)\b")
_MANY = _c(r"\b(?:several|multiple|many|various|across|nationwide|civil war|(?:two|three|four|five|six) cities|cities|varias|varios|distintas|diferentes|todo el pais|guerra civil|(?:dos|tres|cuatro|cinco|seis) (?:ciudades|departamentos)|ciudades|departamentos)\b")

_LEADER = r"(?:\b(?:daniel |president |dictator |presidente |dictador |leader |lider )*ortega\b|\b(?:rosario |co-?president\w* )*murillo\b)"
_FALLEN = [
    _c(_LEADER + r"[^,;]{0,30}?\b(?:ousted|overthrown|toppled|deposed|removed (?:in|by) (?:a |the )?(?:coup|army|military)|flee(?:s)? (?:the country|nicaragua|managua)|fled (?:the country|nicaragua|managua)|captured|derrocad\w+|depuest\w+|destituid\w+ por (?:el ejercito|los militares)|huy\w+ (?:del pais|de nicaragua|de managua|a )|capturad\w+)\b"),
    _c(r"\b(?:army|military|generals|troops|coup|ejercito|militares|golpe)\b.{0,30}?\b(?:ousts?|ousted|overthrows?|overthrew|topples?|toppled|deposes?|deposed|derroca\w*|derroco|depone\w*|depuso|toma(?:n|ron)? el poder|tomo el poder|takes? power|took power|seizes? power|seized power|takes? over)\b"),
    _c(r"\b(?:nicaragu\w*|ortega(?:'s)?|sandinista|murillo)\b.{0,15}?\b(?:government|regime|dictatorship)\b (?:falls|fell|collapses|collapsed|toppled|overthrown)\b"),
    _c(r"\b(?:cae|cayo|se derrumba|colapsa|colapso) (?:el |la )?(?:regimen|gobierno|dictadura)\b.{0,30}?\b(?:ortega|murillo|nicaragua|sandinista|managua)\b"),
    _c(_USA + _GAP % 4 + r"(?:captur\w+|seiz\w+|arrest\w*|detain\w*|kill(?:s|ed)|takes?|took|detien\w+|detuv\w+|mata\w*|mato|abate\w*)\b(?: a)?" + _GAP % 2 + _LEADER)]
_NOT_FALLEN = _c(r"\b(?:takes? over (?:as|the (?:ministry|post))|somoza|contras|zelaya|maduro|diaz-canel|castro|1979|revolucion sandinista|brother|hermano|ally|aliado|aide|hijo|son|nephew|sobrino|ex ?-?(?:ministr\w*|funcionari\w*)|former)\b")
_GROUND = [
    _c(_USA + r"(?: \w+)? ?\b(?:troops|marines|forces|soldiers|tropas|marines|fuerzas|soldados)\b.{0,40}?\b(?:remain\w*|stay\w*|hold\w*|control\w*|occup\w+|patrol\w*|advanc\w+|permanec\w+|controlan|ocupan|patrullan|avanzan|siguen en)\b.{0,30}?" + _SOIL),
    _c(r"\b(?:tropas|fuerzas|soldados|marines) (?:de (?:los )?)?" + _USA + r".{0,40}?\b(?:permanec\w+|controlan|ocupan|patrullan|avanzan|siguen)\b.{0,30}?" + _SOIL),
    _c(r"\b(?:second|third|fourth|fifth|segundo|tercer|cuarto|quinto) (?:straight |consecutive |consecutivo )?(?:day|night|dia|noche)\b.{0,30}?\b(?:strikes|bombing|raids|ataques|bombardeos)\b.{0,50}?" + _SOIL),
    _c(r"\b(?:strikes|bombing|ataques|bombardeos)\b.{0,50}?" + _SOIL + r".{0,40}?\b(?:for a|enter|entran en su|por) (?:second|third|fourth|fifth|segundo|tercer|cuarto|quinto) (?:straight |consecutive )?(?:day|night|dia|noche)\b")]

# ── people ──────────────────────────────────────────────────────────────
_CRUSH = _c(r"\b(?:police|paramilitar\w*|security forces|troops|army|soldiers|crackdown|repression|protest\w*|demonstrat\w*|policia\w*|antimotines|ejercito|soldados|represion|manifesta\w*|masacre|massacre|matanza)\b")
_VIOLENCE = _c(r"\b(?:violence|crackdown|massacre|clash\w*|fighting|shooting|attack\w*|protest\w*|unrest|violencia|represion|masacre|matanza|combates|enfrentamientos?|protestas?|ataques?|disturbios)\b")
_NOT_TOLL = _c(r"\b(?:accident\w*|crash\w*|bus\b|road|transito|viales?|earthquake|sismo|terremoto|hurricane|huracan|storm|tormenta|flood\w*|inundacion\w*|volcan\w*|epidemi\w*|dengue|covid\w*|since|desde|total|en lo que va|so far this year|each year|al ano|anual\w*|femicid\w*|mine\b|mina\b)\b")
_LONG = _c(r"\b(?:since|desde|en lo que va|so far this year|each year|al ano|anual\w*|reports? (?:finds?|says?|details?)|informes?|truth commission|comision de la verdad|(?:investigation|inquiry|study) (?:finds|shows|says)|(?:investigacion|estudio) (?:revela|documenta|halla|dice))\b")
_MUERTOS = re.compile(r"\b(?:al menos |unos |mas de )?(\d{1,3}(?:[.,]\d{3})?|\d+) (?:personas? |civiles |manifestantes |estudiantes )?(?:muert[oa]s|fallecid[oa]s|asesinad[oa]s)\b|\b(?:mata\w*|matan|mato|mataron|asesina\w*|deja\w*|dejo)\b(?: a)?(?: al menos| unos| mas de)? (\d{1,4}) (?:muert[oa]s|personas|civiles|manifestantes|estudiantes)\b")
_NEIGHBOR = r"(?:\bcosta ric\w*|\bcostarric\w*|\btic[oa]s?\b|\bhondur\w*|\bhondure\w*|\bcolombia\w*)"
_NI_FORCE = r"(?:\bnicaragu\w*(?:'s)? (?:army|troops|soldiers?|navy|patrol\w*|military|police|forces|coast guard|gunboat)\b|\b(?:ejercito|militares|soldados?|fuerza naval|patrulla\w*|tropas|policias?|fuerzas) (?:de nicaragua|nicaraguens\w*|sandinista\w*)\b)"
_CLASH = _c(r"\b(?:clash\w*|exchang\w+ (?:gun)?fire|shoot-?out|gun ?(?:battle|fire)|open(?:s|ed)? fire|fire[sd]? (?:on|at)|shot|kill(?:s|ed)?|enfrentamientos?|tiroteo|intercambi\w+ (?:de )?disparos|dispar\w+|mat(?:a|an|o|aron)|ataca\w*|muer\w+)\b")
_DEADLY = _c(r"\b(?:kill(?:s|ed|ing)?|dead|deadly|die[sd]?|deaths?|mat(?:a|an|o|aron|ar)|muert[oe]s?|muere[n]?|murio|murieron|fallec\w+|mortal)\b")
_NUMBER = re.compile(r"(?<![\d.,])(\d{1,3}(?:[.,]\d{3})+|\d{4,6})(?![\d.,]*%)|(\d{1,3}) (?:mil|thousand)\b|\b(tens of thousands|decenas de miles)\b")
_FLEE = _c(r"\b(?:flee(?:s|ing)?|fled|cross(?:es|ed|ing)?|pour(?:s|ed|ing)?|stream(?:s|ed|ing)?|escape[sd]?|huy\w+|cruza\w*|cruzaron|escapa\w*|exodo|exodus|refugees? (?:arrive|reach|enter)|entran|entraron|llegan|llegaron)\b")
_FAST = _c(r"\b(?:(?:in|en|within|over) (?:(?:the )?(?:past|last) |los ultimos |las ultimas |la ultima |el ultimo |una |un |a |one |two |three |four |five |dos |tres |cuatro |cinco )?(?:\d+ )?(?:days?|week|hours|dias?|semana|horas)|this week|esta semana|overnight|since (?:the )?(?:coup|fighting|strike\w*|monday|tuesday|wednesday|thursday|friday|saturday|sunday)|desde (?:el )?(?:golpe|lunes|martes|miercoles|jueves|viernes|sabado|domingo)|tras (?:el golpe|los combates|el ataque))\b")
_ACROSS = _c(_NEIGHBOR + r"|\b(?:flee(?:s|ing)?|fled|escaped?|huy\w+ de|escapan? de) nicaragua\b|\bborder\b|\bfrontera\b|\bneighbou?r\w*|\bpais(?:es)? vecinos?\b")
_NOT_FLIGHT = _c(r"\b(?:tourist\w*|turist\w*|a year|per year|al ano|annual\w*|anual\w*|this year|en 20\d\d|in 20\d\d|since 20\d\d|desde 20\d\d|months?|mes(?:es)?|holiday\w*|vacacion\w*|navidad|christmas|fin de ano|year-end|workers|trabajadores|coffee|cafe|binational|dollars?|dolares|visitantes|visitors|viajeros)\b")

# ── street, exiles, trade, bases ────────────────────────────────────────
_STREET = _c(r"\b(?:protests?|demonstrations?|uprising|roadblocks?|barricades?|marches|protestas?|manifestaciones|levantamiento|tranques|barricadas|marchas)\b")
_NOT_STREET = _c(r"\bnicaragua protests (?:the |a |against )?(?:us|u\.s\.|american|colombia\w*|costa|strikes?|sanctions?|tariffs?)\b|\b(?:exile\w*|exiliad\w*|exilio|abroad|diaspora|miami|costa rica|madrid|washington|san jose|sandinista march|marchas? sandinistas?|oficialistas?|caminatas?|procesion\w*|dies|muere|abril|april|accused of|acusad\w+ de|por participar|for joining|for taking part)\b")
_COURT = r"(?:\bcourts?\b|\bjudges?\b|\bprosecutors?\b|\bpolice\b|\bindict\w*|\bconvict\w*|\boij\b|\bjuez\w*|\bjueces\b|\bjuicio\b|\bfiscal\w*|\btribunal\w*|\bpolicia\w*|\bjusticia\b|\bcondena\w*|\bsentencia\w*)"
_TIES = r"(?:\blinks?\b|\blinked\b|\bties\b|\btied\b|\bblames?\b|\bcharges?\b|\bcharged\b|\bordered\b|\bordeno\b|\bfinds?\b|\bimplicat\w+|\bvincul\w+|\batribuy\w+|\bacusa\w*|\bculpa\w*|\bsenala\w*|\bordenad\w+ (?:por|desde)\b|\bresponsabiliza\w*|\bimplica\w*)"
_HARM = r"(?:\battacks?\b|\bmurders?\b|\bkilling\b|\bshooting\b|\bassassination\w*|\bhit ?m[ae]n\b|\basesinat\w*|\bataques?\b|\batentados?\b|\bcrimen\b|\bsicari\w*)"
_EXILED = r"(?:\bexile[sd]?\b|\bdissidents?\b|\bopponents?\b|\bcritics?\b|\bexiliad\w*|\brefugiad\w*|\bopositor\w*|\bdisident\w*|\bsamcam\b|\broberto samcam\b)"
_STATE = r"(?:\bmanagua\b|\bortega\b|\bmurillo\b|\bregimen\b|\bregime\b|\bnicaraguan (?:government|army|intelligence|state|agents?)\b|\b(?:gobierno|ejercito|inteligencia|estado|agentes?) (?:de nicaragua|nicaraguens\w*|sandinista)\b)"
_TRADE = r"(?:\bdr-?cafta\b|\bcafta(?:-dr)?\b|\btrade (?:agreement|deal|pact|benefits|preferences|status)\b|\bfree trade\b|\btratado de libre comercio\b|\btlc\b|\bacuerdo comercial\b|\bbeneficios comerciales\b|\blibre comercio\b)"
_ENDS = r"(?:\bends?\b|\bended\b|\bsuspends?\b|\bsuspended\b|\brevokes?\b|\brevoked\b|\bexpels?\b|\bexpelled\b|\bremoves?\b|\bremoved\b|\bkicks?\b|\bstrips?\b|\bterminates?\b|\bwithdraws?\b|\bsuspend\w+|\bexpuls\w+|\bexcluy\w+|\bsaca\w*|\bsaco\b|\btermina\w*|\brevoca\w*|\bretira\w*|\belimina\w*|\bpone fin\b|\bcancela\w*)"
_POWERS = r"(?:\brussia\w*|\bmoscow\b|\bkremlin\b|\bputin\b|\bchina\b|\bchinese\b|\bbeijing\b|\brusia\b|\brus[oa]s?\b|\bmoscu\b|\bchin[oa]s?\b|\bpekin\b)"
_SENDS = r"(?:\bsends?\b|\bsent\b|\bdeploy\w*|\bstations?\b|\bstationed\b|\barriv\w+|\blands?\b|\blanded\b|\bbases?\b|\bbased\b|\binstall\w*|\benvi(?:a|an|o|aron)\b|\bdesplieg\w+|\bdesplego\b|\bdesplegaron\b|\binstala\w*|\bllega\w*|\bllego\b|\baterriza\w*|\bestaciona\w*)"
_WARGEAR = r"(?:\bbombers?\b|\bfighter ?(?:jets?|planes?)?\b|\bcombat aircraft\b|\bwarplanes?\b|\bwarships?\b|\bmissiles?\b|\bsubmarines?\b|\bdestroyers?\b|\bfrigates?\b|\bair defen[cs]e\b|\bbombarderos?\b|\bcazas?\b|\baviones de (?:combate|guerra)\b|\bbuques? (?:de guerra|militar\w*)\b|\bmisil(?:es)?\b|\bsubmarinos?\b|\bfragatas?\b|\bdestructor(?:es)?\b)"
_NOT_BASE = _c(r"\b(?:visit\w*|port call|escala|humanitari\w*|donat\w*|dona\w*|buses|cooperation|cooperacion|exhibit\w*|parade|desfile|training|drills?|exercis\w*|ejercicios?|entrenamiento|satell\w*|satelit\w*|ukrain\w*|ucrania\w*|taiwan\w*)\b")

# ── an event that no rule names ─────────────────────────────────────────
_BIG = _c(r"\b(?:explosion|explosions|blast|assassinated|assassination|asesinado|asesinan|magnicidio|epidemic|outbreak|epidemia|brote|eruption|erupcion|earthquake|terremoto|collapses?|colapsa|colapso|massacre|masacre|hostages?|rehenes|blackout|apagon|plane crash|shot down|derriba\w*|famine|hambruna|state of emergency|estado de (?:emergencia|sitio)|martial law|ley marcial)\b")
_ACTS = _c(r"(?:" + _NEIGHBOR + r"|" + _USA + r"|\bpanam\w+|\bel salvador\b|\bguatemala\b|\bu\.?n\.?\b|\bonu\b|\boea\b|\boas\b|\bred cross\b|\bcruz roja\b|\bneighbou?rs\b|\bvecinos\b|\bembassies\b)[^;]{0,50}?\b(?:closes?|closed|seals?|sealed|evacuat\w+|sends? (?:troops|rescue\w*|teams?|ships?|planes?|aid)|deploys?|deployed|airlift\w*|declares? (?:a |an )?emergency|mobili[sz]es?|cierra\w*|cerro|evacua\w*|envia\w* (?:tropas|rescat\w*|equipos?|ayuda|aviones|buques)|desplieg\w+|moviliza\w*|declara\w* (?:la |una )?emergencia|activa\w*)\b")

# ── relief ──────────────────────────────────────────────────────────────
_LIFT = r"(?:\blifts?\b|\blifted\b|\bends?\b|\bended\b|\bremoves?\b|\bremoved\b|\bscraps?\b|\bcancels?\b|\bterminates?\b|\blevanta\w*|\blevanto\b|\belimina\w*|\belimino\b|\bretira\w*|\bretiro\b|\brevoca\w*|\bpone fin\b|\btermina\w*)"
_BURDEN = r"(?:\btariffs?\b|\bnational emergency\b|\bemergency declaration\b|\baranceles?\b|\bemergencia nacional\b|\bdeclaracion de emergencia\b)"
_FREE = [_c(r"\b(?:all|last|remaining|todos|todas|ultimos|ultimas)\b.{0,25}?\b(?:political prisoners|prisoners of conscience|pres[oa]s politic[oa]s|presos de conciencia)\b"),
         _c(r"\b(?:political prisoners|pres[oa]s politic[oa]s|presos de conciencia)\b.{0,30}?\b(?:all|todos|todas)\b.{0,15}?\b(?:free|freed|released|liberad\w+|excarcelad\w+)\b")]
_FREED = _c(r"\b(?:free[sd]?|releas(?:es|ed)|out of (?:jail|prison)|libera(?:n|ron|dos|das)?|libero|excarcela(?:n|ron|dos|das)?|excarcelo|salen)\b")

# ── a handover ──────────────────────────────────────────────────────────
_DIES = r"(?:dies|died|dead|is dead|has died|passes away|passed away|fallece|fallecio|murio|muere|ha muerto|ha fallecido)"
_OUT = r"(?:resigns?|resigned|steps? down|stepped down|renuncia|renuncio|dimite|dimitio|deja el poder|cede el poder|hands? over power|handed over power)"
_ORT = r"(?:\b(?:nicaragua(?:n)?(?:'s)? )?(?:co-?)?(?:president|presidente|leader|lider|dictator|dictador|copresidente|strongman|ruler|comandante)?,? ?(?:daniel )?ortega\b|\bnicaragua(?:n|'s) (?:co-?)?(?:president|leader|dictator)\b)"
_DIED = [_c(_ORT + r"(?:,[^,]{2,60},)? (?:" + _DIES + r")\b(?! (?:man|end|heat|calm))"), _c(r"\b(?:muere|murio|fallece|fallecio|dies|died)\b,? (?:el |the )?" + _ORT),
         _c(r"\b(?:death|passing|muerte|fallecimiento) (?:of|de|del) (?:the |el )?" + _ORT)]
_LEFT = [_c(_ORT + r"(?:,[^,]{2,60},)? (?:" + _OUT + r")\b"), _c(r"\b(?:renuncia|dimite|renuncio) (?:el )?(?:presidente |dictador )?(?:daniel )?ortega\b"),
         _c(r"\bmurillo\b.{0,25}?\b(?:takes? over as (?:sole )?president|sworn in as (?:sole )?president|becomes sole president|asume (?:sola )?(?:la presidencia|el poder|como (?:unica )?presidenta)|queda sola en el poder|es juramentada)\b")]
_NOT_ORTEGA = _c(r"\b(?:humberto|amancio|jose|jesus|juan|luis|carlos|maria|camilo|laureano|rafael|general) ortega\b|\bortega (?:smith|y gasset|cano|lara)\b|\b(?:brother|hermano|hijo|son|daughter|hija|aide|ally|asesor|guard|escolta|nephew|sobrino) (?:of|de|del)\b")
# A plan for the day that he dies is not a report that he died.
_WHEN_HE_DIES = _c(r"\b(?:eventual|futur[oa]|future|possible|posible|hypothetical|hipotetic[oa]) (?:muerte|fallecimiento|death|passing)\b|"
                   r"\b(?:en caso de|in case of|in the event of|prepar\w+ (?:for|para)|protocol\w* (?:for|para|ante|por)|plans? for|planes para) (?:que |la |el |the |a |su |his |ortega's )?(?:\w+ ){0,1}(?:muerte|fallecimiento|death|passing|muera|fallezca)\b")
_RUMOR = _c(r"\?|\b(?:rumou?r\w*|unconfirmed|sin confirmar|reported(?:ly)?|speculat\w*|especula\w*|if|si|when|cuando|after ortega|tras ortega|post-?ortega|would|could|may|might|podria\w*|habria\w*|supuest\w*|claims?|circulat\w*|circulan?|what|que pasaria|sucesion|succession|near death|al borde|scenario\w*|escenario\w*)\b")
_OFFICIAL_WORD = _c(r"\b(?:murillo|government|gobierno|official(?:ly)?|oficial(?:mente)?|state (?:media|tv|television)|el 19|vice ?president|army|ejercito)\b.{0,40}\b(?:confirm\w*|announc\w*|anunci\w*|informa\w*|comunica\w*|says?|dice)\b|\b(?:confirm\w*|announc\w*|anunci\w*) (?:by |por |el |la |de )?(?:murillo|gobierno|government)\b")
AGENCIES = {'reuters': r"\breuters\b", 'ap': r"\bassociated press\b|\bap\b|\bap news\b|apnews", 'afp': r"\bafp\b|agence france", 'efe': r"\befe\b|agencia efe|swissinfo"}


def _clean(title):
    t = fold(title)
    return re.sub(r"[\"\u201c\u201d\u00ab\u00bb]", '', t)


# "Trump strikes two of Nicaragua's allies" is a strike on another country.
_FRIENDS = r"(?:all(?:y|ies)|friends?|partners?|patrons?|backers?|neighbou?rs?)"
_ITS_FRIENDS = _c(r"\b(?:nicaragua|managua|ortega|murillo)(?:['\u2019]s|s['\u2019])? (?:(?:two|three|other|last|closest|close|old|key|main|top|only|remaining|biggest|former|regional|leftist|communist|best|northern|southern) ){0,3}" + _FRIENDS + r"\b|"
                  r"\b" + _FRIENDS + r" of (?:nicaragua|managua|ortega|murillo)\b|"
                  r"\b(?:aliad[oa]s?|soci[oa]s?|amig[oa]s?|vecin[oa]s?) (?:\w+ )?de (?:nicaragua|managua|ortega|murillo)\b")


def _not_friends(t):
    return _ITS_FRIENDS.sub(' cuba ', t)


def _social(a):
    """Social media, also when Google News lists the post."""
    import banner_gate
    return banner_gate.is_social(a) or bool(re.search(r"\b(?:instagram|facebook|tiktok|youtube|threads|x\.com|twitter)\b", fold('%s %s' % (a.get('source') or '', a.get('outlet') or ''))))


# ── an act and its reaction in one headline ─────────────────────────────
# "US strikes Nicaragua; Ortega vows retaliation". The hedge belongs to the reaction, not to the act. So a headline
# is read as a whole first, and then clause by clause. These words still count for the whole headline: they say
# that it is a question, a look back, an opinion, a rumor or a game.
_WHOLE = _c(
    r"\?|^(?:how|why|what|when|como|por que|que|cuando|cuanto)\b|\b(?:what if|que pasaria|rumou?r\w*|unconfirmed|sin confirmar|alleged(?:ly)?|reported(?:ly)?|supuest\w*|presunt\w*|fake|hoax|bulo|scenarios?|escenarios?|war games?|simulat\w*|simulacro\w*|"
    r"anniversar\w*|aniversario|(?:years?|decades?) (?:ago|after|since|on|later)|hace \w+ anos|a \w+ anos de|\w+ anos despues|remember\w*|recuerd\w*|conmemor\w*|histori(?:a|as|an|ans|cal|co|ca)|history|"
    r"film\w*|movie|novel\w*|pelicula|documental|documentary|book|libro|opinion|editorial|analysis|analisis|podcast|encuesta|poll|1[89]\d\d|20[01]\d|202[0-5]|contra war|iran-contra|somoza|"
    r"baseball|beisbol|softball|boxe[or]\w*|boxing|futbol|football|soccer|volleyball|voleibol|basketball|world cup|mundial|innings?|goals?|goles)\b")
_CUT = re.compile(r";|\s[-\u2013\u2014|]\s")
_RECORD = re.compile(r"\b(?:deadliest|worst|bloodiest|first|largest|biggest|heaviest)\b[^;,]{0,40}?\b(?:since|in) (?:\d{4}|\w+ (?:years|decades))\b|\b(?:peor|primer[oa]?|mayor|mas (?:mortal|sangrient[oa]|grave|violent[oa]))\b[^;,]{0,40}?\b(?:desde|en) (?:\d{4}|\w+ (?:anos|decadas))\b")
_TURN = re.compile(
    r"(?P<hard>\s*;\s*|\s+[-\u2013\u2014|]\s+|\s*[\u2013\u2014]\s*|(?<!uu)(?<!u\.s)(?<!ee)(?<!gen)(?<!sen)(?<!rep)\.\s+(?=\w{2})|!\s+|,\s+)|(?P<colon>:\s+)|"
    r"(?P<sub>\s+(?:(?:just |only )?(?:(?:an?|one|two|three|four|five|six|several|\d+) (?:hours?|days?|minutes?)|hours|days|minutes) after|(?:horas|dias) despues de(?: que)?|(?<!day )after|following|tras|despues de(?: que)?|luego de(?: que)?|in response to|en respuesta a|over(?= (?:us|u\.s\.|american)\b)|"
    r"(?<!seen )(?<!viewed )(?<!sworn in )as(?= (?!an? |the )\S+ \S)|while|amid|mientras(?: que)?|en medio de|but|pero|even as|despite|pese a)\s+)|"
    r"(?P<react>\s+(?=(?:raises?|raising|raised|sparks?|sparking|sparked|stok(?:es?|ing|ed)|fuel(?:s|ing|ed)?|trigger(?:s|ing|ed)?|prompt(?:s|ing|ed)?|draws?|drew|risks?|risking|desata\w*|provoca\w*|genera[n]?|eleva[n]?|aumenta[n]?)\b)|"
    r"\s+(?:and|y|e)\s+(?=(?:[^\s;,:]+ ){0,3}?(?:warn|vow|threat|urg|fear|demand|call|adviert|amenaz|pid|tem|exig|llam|promet)\w*))")
# "..., exiles say": the speaker owns what stands before it, so the two stay together.
_SAYS = _c(r"^(?:(?:according to|per|segun|de acuerdo con)\b|(?:[\w.'-]+ ){0,6}?(?:says?|said|claims?|claimed|argues?|dicen?|dijo|dijeron|afirman?|aseguran?|sostienen?|denuncian?)\b(?!.{14}))")
_GUESSES = _c(r"^(?:[\w.'-]+ ){1,3}(?:warns?|predicts?|fears?|believes?|thinks?|suggests?|advierten?|predicen?|temen?|creen?)$")     # "US could strike next, analysts warn"
_OPENS = re.compile(r"^(?:(?:just |only )?(?:\w+ )?(?:hours?|days?) after|(?:horas|dias) despues de(?: que)?|after|following|tras|despues de(?: que)?|luego de(?: que)?|amid|as|while|mientras)\s+")
_IMAGINED = _c(r"\b(?:would|if|unless|in case|habria\w*|si|en caso)\b")
_MAYBE = lambda x: bool(_HEDGE.search(x) or _DENY.search(x))


def _clauses(t):
    """[(clause, governed)] of a folded headline. governed: what stands before it makes it a wish, a threat or a condition."""
    t, parts, at, kind = t.strip(' .'), [], 0, ''
    for m in _TURN.finditer(t):
        if m.start() <= at:
            continue
        parts.append([kind, t[at:m.start()]])
        at, kind = m.end(), m.lastgroup
    parts.append([kind, t[at:]])
    out = []
    for kind, text in parts:
        text = text.strip(' ,;:')
        if out and text and kind == 'hard' and (_SAYS.search(text) or _GUESSES.search(text) and _MAYBE(out[-1][1])):
            out[-1][1] += ', ' + text
            continue
        if text:
            out.append([kind, text])
    rows, owner = [], ''
    for i, (kind, text) in enumerate(out):
        before = out[i - 1][1] if i else ''
        if kind == 'colon' and _MAYBE(before):
            owner = before                                       # "Trump warns: US strikes ..." owns all that follows
        opened = _OPENS.match(text)
        after = out[i + 1][1] if opened and i + 1 < len(out) else ''
        if kind == 'colon' and not owner:
            text = before + ': ' + text                          # "Coup in Nicaragua: the army takes power" is one act
        rows.append((_OPENS.sub('', text), bool(owner) or kind == 'sub' and bool(_IMAGINED.search(before)) or bool(_IMAGINED.search(after))))
    return rows


def _by_clause(fn, joined=False):
    """Read the whole headline first, then each clause that holds the act. joined: the act and its effect may stand
    in two clauses, so the clauses without a hedge are read together too."""
    def read_it(title):
        t = _RECORD.sub(' ', _clean(title))
        cut = bool(_CUT.search(t))                     # "...; ..." is two stories: one clause must hold the act and the place
        if (joined or not cut) and fn(t):
            return True
        if _WHOLE.search(t):
            return False
        rows = [c for c, governed in _clauses(t) if not governed]
        if (len(rows) > 1 or cut) and any(fn(c) for c in rows):
            return True
        return joined and fn('; '.join(c for c in rows if not _MAYBE(c)))
    read_it.__doc__, read_it.__name__, read_it.raw = fn.__doc__, fn.__name__, fn
    return read_it


def _joined(fn):
    return _by_clause(fn, joined=True)


def _toll(fn):
    """A count over months or years is not an event, wherever the headline says so."""
    def read_it(title):
        return not _LONG.search(_RECORD.sub(' ', _clean(title))) and fn(title)
    read_it.__doc__, read_it.__name__ = fn.__doc__, fn.__name__
    return read_it


def _elsewhere():
    import confirmed_act
    names = [n for k, v in confirmed_act._P.items() if k not in ('nicaragua', 'us') for n in (v[0], v[2])]
    return _c(r"\b(?:in|en|of|de|across|inside) (?:the |el |la )?(?:" + '|'.join(fold(n) for n in names) + r"|miami|madrid|washington)\b")


def _at_home(t):
    """An event inside Nicaragua: no other country stands as its place."""
    global _AWAY
    _AWAY = _AWAY or _elsewhere()
    return not _AWAY.search(t)


_AWAY = None


def _event(t):
    """True when the headline reports something in Nicaragua as a fact."""
    return bool(_HERE.search(t)) and not (_HEDGE.search(t) or _DENY.search(t))


@_by_clause
def us_strike(title):
    """A US strike, raid or seizure on Nicaraguan soil or in its ports."""
    t = _not_friends(_clean(title))
    if not re.search(_SOIL, t) or _HEDGE.search(t) or _DENY.search(t) or _NOT_HIT.search(t):
        return False
    if _ITS_TOLL.search(t) or _ITS_ANSWER.search(t):
        return True
    if _OTHER_SPEAKS.search(t) or _ITS_CLAIM.search(t):
        return False
    return any(rx.search(t) for rx in _US_HIT)


@_by_clause
def force(title):
    """A US official threatens force in Nicaragua, by name."""
    t = _not_friends(_clean(title)).replace('\u2019', "'")
    if _YOU_NEXT.search(t) and not _NO_THREAT.search(t):
        return True
    if not _HERE.search(t) or _OTHER_SPEAKS.search(t):
        return False
    asked = _NO_THREAT.search(t)
    if _ALL_OPTIONS.search(t) and re.search(_OFFICIAL, t) and not re.search(r"\b(?:no|not|never|den(?:y|ies|ied)|nieg\w+|nego|desmient\w+|ningun\w*)\b(?! (?:rul|descart))", t) and not re.search(r"\?|\b(?:senat\w*|senador\w*|scott|salazar|expert\w*|analist\w*|opposition|oposicion|exile\w*|exiliad\w*|202[0-5])\b", t):
        return not re.search(_ELSE, t) or bool(re.search(_ALL_OPTIONS.pattern + r".{0,60}?" + _NI + r"|" + _NI + r".{0,40}?(?:" + _ALL_OPTIONS.pattern + r")", t))
    if asked and not (asked.group(0).startswith('rul') and _US_THREAT[5].search(t)):
        return False
    return any(rx.search(t) for i, rx in enumerate(_US_THREAT) if i != 2)


@_by_clause
def contested(title):
    t = _clean(title)
    return _at_home(t) and _event(t) and any(rx.search(t) for rx in _REFUSES) and not _NOT_CONTEST.search(t)


@_by_clause
def arrests(title):
    t = _clean(title)
    return _at_home(t) and _event(t) and any(rx.search(t) for rx in _ARRESTS) and not _NOT_COMMANDER.search(t)


@_by_clause
def shooting(title):
    """Armed units shoot at each other over power, or a coup fails."""
    t = _clean(title)
    return _at_home(t) and _event(t) and any(rx.search(t) for rx in _UNITS) and not _NOT_UNITS.search(t)


@_by_clause
def civil(title):
    """The same fight in several places."""
    t = _clean(title)
    return shooting.raw(t) and bool(_MANY.search(t))


@_by_clause
def fallen(title):
    t = _clean(title)
    here = _event(t) or bool(re.search(r"(?<!\w )\b(?:rosario )?murillo\b.{0,40}\b(?:coup|golpe|army|military|ejercito|militares|power|poder|regime|regimen)\b|\bortega\b.{0,40}\b(?:coup|golpe|army|ejercito)\b", t)) and not (_HEDGE.search(t) or _DENY.search(t))
    return here and _at_home(t) and any(rx.search(t) for rx in _FALLEN) and not (_NOT_FALLEN.search(t) or _NOT_ORTEGA.search(t))


@_by_clause
def ground(title):
    t = _not_friends(_clean(title))
    return _event(t) and any(rx.search(t) for rx in _GROUND) and not (_NOT_HIT.search(t) or re.search(r"\bcosta rica\b|\bhonduras\b", t))


def killed(title):
    """The highest count of killed people in the headline, in English or Spanish."""
    t = fold(title)
    nums = [int(re.sub(r"\D", '', m.group(1) or m.group(2))) for m in _MUERTOS.finditer(t)]
    return max(nums + [G.people(title, 'killed')])


@_toll
@_by_clause
def crackdown(title):
    t = _clean(title)
    return _at_home(t) and _event(t) and bool(_CRUSH.search(t)) and not _NOT_TOLL.search(t) and killed(title) >= MASS_CRACKDOWN


@_toll
@_by_clause
def dead(title):
    t = _clean(title)
    return _at_home(t) and _event(t) and bool(_VIOLENCE.search(t) or _CRUSH.search(t)) and not _NOT_TOLL.search(t) and killed(title) >= MASS_VIOLENCE


@_joined
def border(title):
    """A deadly clash between Nicaraguan forces and a neighbor's."""
    t = _clean(title)
    return _event(t) and bool(re.search(_NI_FORCE, t) and re.search(_NEIGHBOR, t) and _CLASH.search(t) and _DEADLY.search(t)) and not re.search(r"\b(?:joint|conjunt\w*|narco\w*|drug\w*)\b", t)


def _big_number(t):
    best = 0
    for m in _NUMBER.finditer(t):
        n = 20000 if m.group(3) else int(m.group(2)) * 1000 if m.group(2) else int(re.sub(r"\D", '', m.group(1)))
        if not (m.group(1) and re.fullmatch(r"20[23]\d", m.group(1))):
            best = max(best, n)
    return best


@_by_clause
def flight(title):
    t = _clean(title)
    return _event(t) and bool(_FLEE.search(t) and _ACROSS.search(t) and _FAST.search(t)) and not _NOT_FLIGHT.search(t) and _big_number(t) >= MASS_FLIGHT


@_by_clause
def street(title):
    t = _clean(title)
    return _event(t) and bool(_STREET.search(t) and _MANY.search(t)) and not _NOT_STREET.search(t)


@_joined
def exile(title):
    """A court or a police force ties an attack on exiles to Managua."""
    t = _clean(title)
    if _HEDGE.search(re.sub(r"\balleged(?:ly)?\b|\bsupuest\w*\b|\bpresunt\w*\b", ' ', t)) or _DENY.search(t):
        return False
    return all(re.search(rx, t) for rx in (_COURT, _TIES, _HARM, _EXILED, _STATE)) and not re.search(r"\b(?:human rights watch|hrw|ngo|ong|report says|informe de)\b", t)


@_by_clause
def trade(title):
    t = _clean(title)
    return _event(t) and bool(re.search(_USA, t) and re.search(_ENDS + r"[^;]{0,60}?" + _TRADE + r"|" + _TRADE + r"[^;]{0,40}?" + _ENDS, t)) and not re.search(r"\b(?:tariff|arancel)\w*\b.{0,20}\bends?\b", t)


@_by_clause
def bases(title):
    t = _not_friends(_clean(title))
    return _event(t) and all(re.search(rx, t) for rx in (_POWERS, _SENDS, _WARGEAR)) and not _NOT_BASE.search(t)


@_joined
def unlisted(title):
    """A large event that no rule names, when the headline says that another country acts on it."""
    t = _clean(title)
    return _event(t) and bool(_BIG.search(t) and _ACTS.search(t)) and not re.search(r"\b(?:drills?|simulacro|exercise|condolences?|condolencias)\b", t)


def relief(title):
    t = _clean(title)
    return _event(t) and bool(re.search(_USA, t) and re.search(_LIFT + r".{0,50}?" + _BURDEN, t)) and not re.search(r"\b(?:some|part|partial\w*|coffee|gold|algun\w*|parcial\w*|cafe|oro|suspen\w*)\b", t)


def freed(title):
    t = _clean(title)
    return _event(t) and any(rx.search(t) for rx in _FREE) and bool(_FREED.search(t))


def _act_of_exit(title):
    """The clause that says he died or left, or the whole headline."""
    t = _clean(title)
    if _WHOLE.search(t):
        return t
    for c, governed in _clauses(t):
        if not governed and _HERE.search(c) and any(rx.search(c) for rx in _DIED + _LEFT):
            return c
    return t


def handover(title):
    """'died', 'out' or None. What the headline says, before any check of who says it."""
    t = _clean(title)
    if not _HERE.search(t) or _NOT_ORTEGA.search(t) or _WHEN_HE_DIES.search(t) or _DENY.search(_act_of_exit(title)) or re.search(r"\b(?:202[0-5]|20[01]\d|19\d\d|anniversar\w*|aniversario)\b", t):
        return None
    return 'died' if any(rx.search(t) for rx in _DIED) else 'out' if any(rx.search(t) for rx in _LEFT) else None


def sure_handover(items, now):
    """(kind, row) when an official word stands in two outlets, or two major agencies report the handover.
    Everything else is a rumor: it comes back as unconfirmed."""
    import banner_gate
    found, official, rooms, rumor = {}, [], {}, []
    for a in items or []:
        if not isinstance(a, dict) or _social(a) or not banner_gate.is_fresh(a, WINDOW_HOURS, now):
            continue
        t = _headline(a)
        kind = handover(t)
        if not kind:
            continue
        who = fold('%s %s %s' % (a.get('source') or '', a.get('outlet') or '', str(a.get('title') or '')))
        if _RUMOR.search(_act_of_exit(t)):
            rumor.append(a)
            continue
        found.setdefault(kind, []).append(a)
        if _OFFICIAL_WORD.search(_clean(t)):
            official.append(a)
        for k, rx in AGENCIES.items():
            if re.search(rx, who):
                rooms.setdefault(k, a)
    kind = 'died' if 'died' in found else 'out' if 'out' in found else None
    hit = (_backed(official, now) or (_backed(list(rooms.values()), now, by_agency=True) if len(rooms) >= 2 else None)) if kind else None
    talk = [] if hit else (found.get(kind) or []) + rumor if kind or rumor else []
    return (kind if hit else None), hit, talk


SAYS = {
    'fallen': 'the government was forced out', 'ground': 'US troops stay in Nicaragua, or US strikes go on for days',
    'civil': 'armed units fight each other in several places', 'dead': 'violence killed 100 or more people',
    'strike': 'the US struck, raided or seized a target on Nicaraguan soil', 'shooting': 'armed units shot at each other over power, or a coup failed',
    'crackdown': 'a crackdown killed 10 or more people', 'border': 'Nicaraguan forces had a deadly clash with a neighbor',
    'flight': '10,000 or more people fled across a border in days', 'unlisted': 'a large event has effects outside Nicaragua',
    'contested': 'it is contested who holds power', 'arrests': 'army commanders were arrested', 'force': 'a US official threatened force in Nicaragua',
    'bases': 'Russia or China sent combat forces to Nicaragua', 'street': 'people protest in several towns',
    'exile': 'a court or a police force tied an attack on exiles to Managua', 'trade': 'the US ended the trade agreement for Nicaragua',
    'after_strike': 'a US strike hit Nicaragua, and 30 quiet days have not passed yet',
}
SAYS_LEAD = {
    'fallen': 'Two or more outlets report that Nicaragua\'s government was forced out.',
    'ground': 'Two or more outlets report that US troops stay in Nicaragua, or that US strikes go on for days.',
    'civil': 'Two or more outlets report that armed units fight each other in several places in Nicaragua.',
    'dead': 'Two or more outlets report violence in Nicaragua that killed 100 or more people.',
    'strike': 'Two or more outlets report a US strike, raid or seizure on Nicaraguan soil.',
    'shooting': 'Two or more outlets report that armed units shot at each other over power in Nicaragua, or that a coup failed.',
    'crackdown': 'Two or more outlets report a crackdown in Nicaragua that killed 10 or more people.',
    'border': 'Two or more outlets report a deadly clash between Nicaraguan forces and a neighbor.',
    'flight': 'Two or more outlets report that 10,000 or more people fled Nicaragua in days.',
    'unlisted': 'Two or more outlets report a large event in Nicaragua, and another country acts on it.',
    'contested': 'Two or more outlets report that it is contested who holds power in Nicaragua.',
    'arrests': 'Two or more outlets report the arrest of army commanders in Nicaragua.',
    'force': 'Two or more outlets report that a US official threatened force in Nicaragua.',
    'bases': 'Two or more outlets report that Russia or China sent combat forces to Nicaragua.',
    'street': 'Two or more outlets report protests in several towns in Nicaragua.',
    'exile': 'Two or more outlets report that a court or a police force ties an attack on exiles to Managua.',
    'trade': 'Two or more outlets report that the US ended the trade agreement for Nicaragua.',
}
# The ripple test. Judgment, written before any event (January 1, 2027): in Nicaragua, in the region, in the hemisphere, in the world.
RIPPLE = {
    'power': {'local': 'In Nicaragua, the army must choose a side, and banks and fuel stations can close.',
              'region': 'In the region, people would flee to Costa Rica and Honduras first. Exports of clothing and beef would stop.',
              'hemisphere': 'In the hemisphere, Washington may pick a side.',
              'world': 'In the world, China and Russia would protect their people and projects.'},
    'strike': {'local': 'In Nicaragua, the army must choose between the leaders and a deal.',
               'region': 'In the region, Honduras and Costa Rica would face US requests for bases and airspace.',
               'hemisphere': 'In the hemisphere, Cuba would be alone, and Mexico, Brazil and Colombia would split.',
               'world': 'In the world, Russia and China would take a lesson for Ukraine and Taiwan.'},
    'people': {'local': 'In Nicaragua, families lose workers, and the police rule the street.',
               'region': 'In the region, Costa Rica and Honduras receive the people who flee.',
               'hemisphere': 'In the hemisphere, the OAS gets a legal case to act.',
               'world': 'In the world, the effect is small, unless Washington uses it as a reason to act.'},
    'trade': {'local': 'In Nicaragua, about half of exports and a third of income depend on the United States.',
              'region': 'In the region, factories would move to Guatemala and Honduras.',
              'hemisphere': 'In the hemisphere, a new wave of people would go north.',
              'world': 'In the world, little changes.'},
    'bases': {'local': 'In Nicaragua, a foreign force can make the country a target.',
              'region': 'In the region, a listening post or a base would stand close to Panama and its canal.',
              'hemisphere': 'In the hemisphere, Washington would have its main argument for force.',
              'world': 'In the world, Moscow or Beijing could answer pressure at home close to the United States.'},
}
RIPPLE_OF = {'fallen': 'power', 'civil': 'power', 'shooting': 'power', 'contested': 'power', 'arrests': 'power', 'ground': 'strike', 'strike': 'strike', 'force': 'strike', 'after_strike': 'strike',
             'dead': 'people', 'crackdown': 'people', 'border': 'people', 'flight': 'people', 'street': 'people', 'exile': 'people', 'unlisted': 'people', 'trade': 'trade', 'bases': 'bases'}
L5_KINDS = ('fallen', 'ground', 'civil', 'dead')
L4_KINDS = ('strike', 'shooting', 'crackdown', 'border', 'flight', 'unlisted')
L3_KINDS = ('contested', 'arrests', 'force', 'bases', 'street', 'exile', 'trade')
LEVEL_OF = dict([(k, 5) for k in L5_KINDS] + [(k, 4) for k in L4_KINDS] + [(k, 3) for k in L3_KINDS])
_READERS = {'fallen': fallen, 'ground': ground, 'civil': civil, 'dead': dead, 'strike': us_strike, 'shooting': shooting, 'crackdown': crackdown, 'border': border, 'flight': flight,
            'unlisted': unlisted, 'contested': contested, 'arrests': arrests, 'force': force, 'bases': bases, 'street': street, 'exile': exile, 'trade': trade,
            'relief': relief, 'freed': freed}


def read(articles):
    """What the headlines say, by rule. Pure: no Redis."""
    import banner_gate
    out = {k: [] for k in _READERS}
    for a in articles or []:
        if not isinstance(a, dict) or _social(a):
            continue
        t = _headline(a)
        for k, fn in _READERS.items():
            if fn(t):
                out[k].append(a)
    return out


# The state's own outlets repeat one voice. They never count as an outlet here.
STATE_MEDIA = ('el 19', 'el19', 'canal 4', 'tn8', 'canal 2 nicaragua', 'radio ya', 'nueva radio ya', 'radio sandino', 'la voz del sandinismo', 'barricada', 'redvolucion', 'viva nicaragua 13', 'prensa latina', 'telesur', 'granma', 'cubadebate', 'rt en espanol', 'sputnik')


def is_state_media(a):
    who = fold('%s %s %s' % (a.get('source') or '', a.get('outlet') or '', a.get('url') or ''))
    return any(re.search(r"(?<![a-z0-9])" + re.escape(s), who) for s in STATE_MEDIA)


def _backed(items, now, by_agency=False):
    """(newest report date, lead item, outlets) when two or more outlets carry it in the window."""
    import banner_gate
    items = [a for a in items or [] if not is_state_media(a)]
    if not items:
        return None
    sup = banner_gate.support(items, hours=WINDOW_HOURS, min_outlets=2, now=now)
    outlets = [o for o in sup.get('outlets') or [] if o and o != 'unknown']
    if len(outlets) < 2 and not by_agency:
        return None
    fresh = [a for a in items if banner_gate.is_fresh(a, WINDOW_HOURS, now)]
    if not fresh:
        return None
    newest = max(min(banner_gate._item_time(a), now) for a in fresh)
    lead = max(fresh, key=lambda a: (str(a.get('language') or 'en')[:2] == 'en', banner_gate._item_time(a)))
    return newest, lead, outlets


def _item(lead, when):
    return {'title': str(lead.get('title') or '')[:240], 'url': str(lead.get('url') or ''), 'source': str(lead.get('source') or lead.get('outlet') or ''),
            'outlet': str(lead.get('outlet') or lead.get('source') or ''), 'language': str(lead.get('language') or 'en')[:2], 'published': when.isoformat()}


def _keep(record, kind, hit, now):
    """Write a new report of one event, or drop the event after 7 days with no report."""
    rows = record.setdefault('events', {})
    row = rows.get(kind) if isinstance(rows.get(kind), dict) else None
    if hit and (row is None or _ts(row, 'last') is None or hit[0] > _ts(row, 'last')):
        newest, lead, outlets = hit
        rows[kind] = {'last': newest.isoformat(), 'since': (row or {}).get('since') or newest.isoformat(), 'outlets': outlets[:5], 'item': _item(lead, newest)}
    row = rows.get(kind)
    if row and (_ts(row, 'last') is None or now - _ts(row, 'last') > timedelta(days=KEEP_DAYS)):
        rows.pop(kind, None)
    return rows.get(kind)


def _strike_clock(record, items, now):
    """The US strike counts from its own day. A look back at it does not start the clock again."""
    import banner_gate
    row = record.get('strike') if isinstance(record.get('strike'), dict) else None
    act = _ts(row, 'act') if row else None
    fresh = [a for a in items or [] if not is_state_media(a) and banner_gate.is_fresh(a, WINDOW_HOURS, now)]
    if act is None:
        hit = _backed(fresh, now)
        if hit:
            first = min(min(banner_gate._item_time(a), now) for a in fresh)
            record['strike'] = {'act': first.isoformat(), 'first': first.isoformat(), 'outlets': hit[2][:5], 'item': _item(hit[1], hit[0])}
        return record.get('strike')
    later = [a for a in fresh if banner_gate._item_time(a) > act + timedelta(days=1)]
    hit = _backed([a for a in later if _AGAIN.search(_headline(a))], now)
    if not hit:                                         # five outlets in one day, after three days with no such report
        days = {}
        for a in later:
            days.setdefault(min(banner_gate._item_time(a), now).date(), set()).add(banner_gate.outlet_of(a) or str(a.get('source') or '').lower())
        for d in sorted(days, reverse=True):
            if len(days[d] - {'', 'unknown'}) >= BURST and not any(d - timedelta(days=i) in days for i in (1, 2, 3)) and d > (act + timedelta(days=3)).date():
                hit = _backed([a for a in later if min(banner_gate._item_time(a), now).date() == d], now)
                break
    if hit and hit[0] > act:
        record['strike'] = {'act': hit[0].isoformat(), 'first': row.get('first') or row['act'], 'outlets': hit[2][:5], 'item': _item(hit[1], hit[0])}
    elif now - act > timedelta(days=AFTER_STRIKE_DAYS):
        record.pop('strike', None)
    return record.get('strike')


def state(articles, redis_get, redis_set, now=None):
    """{'floor', 'cap', 'reason', 'info', 'act'} for the engine's hold step. L3 and above come only from here,
    or from a pattern of threats against Nicaragua (threat_pairs.py, L3 at most)."""
    now = now or datetime.now(timezone.utc)
    info = {'version': __version__, 'floor': RESTING_LEVEL, 'resting_level': RESTING_LEVEL, 'trigger': '', 'since': None, 'until': None, 'relief': None, 'freed': None,
            'quiet_days': 0, 'quiet_days_needed': QUIET_DAYS, 'events': [], 'handover': None, 'unconfirmed': [], 'line': ''}
    out = {'floor': RESTING_LEVEL, 'cap': RESTING_LEVEL, 'reason': REST, 'say_rest': True, 'info': info, 'act': None}
    try:
        record = redis_get(KEY)
        record = dict(record) if isinstance(record, dict) else {}
        r = read(articles)
        live = {}
        for k in L5_KINDS + L4_KINDS + L3_KINDS:
            if k == 'strike':
                continue
            row = _keep(record, k, _backed(r[k], now), now)
            if row:
                live[k] = dict(row, level=LEVEL_OF[k], until=(_ts(row, 'last') + timedelta(days=KEEP_DAYS)).isoformat())
        s = _strike_clock(record, r['strike'], now)
        if s:
            act = _ts(s, 'act')
            hot = now - act <= timedelta(days=KEEP_DAYS)
            live['strike' if hot else 'after_strike'] = dict(s, last=s['act'], since=s.get('first') or s['act'], level=4 if hot else 3,
                                                            until=(act + timedelta(days=KEEP_DAYS if hot else AFTER_STRIKE_DAYS)).isoformat())

        kind, hit, talk = sure_handover(articles, now)
        if kind:
            record['handover'] = {'kind': kind, 'since': hit[0].isoformat(), 'outlets': hit[2][:5], 'item': _item(hit[1], hit[0])}
        if isinstance(record.get('handover'), dict):
            info['handover'] = dict(record['handover'], say='Daniel Ortega died. Rosario Murillo rules alone.' if record['handover'].get('kind') == 'died' else 'Daniel Ortega left power. Rosario Murillo rules alone.')
        info['unconfirmed'] = [{'title': str(a.get('title') or '')[:200], 'url': str(a.get('url') or ''), 'source': str(a.get('source') or '')} for a in talk[:3]]

        relief_since, freed_since, last_event, last_scan, gap = (_ts(record, k) for k in ('relief', 'freed', 'last_event', 'last_scan', 'gap_until'))
        hit = _backed(r['relief'], now)
        relief_since = relief_since or (hit[0] if hit else None)
        hit = _backed(r['freed'], now)
        freed_since = freed_since or (hit[0] if hit else None)
        for k, row in live.items():
            info['events'].append({'id': k, 'level': row['level'], 'says': SAYS[k], 'title': row['item']['title'], 'source': row['item']['source'], 'url': row['item']['url'],
                                   'published': row['last'], 'outlets': row['outlets'], 'until': row['until']})
        if live:
            last_event = max([x for x in [last_event] + [_ts(v, 'last') for v in live.values()] if x])
        if last_scan and now - last_scan > timedelta(hours=72):
            gap = now                                   # no reading is not quiet
        for k, v in (('relief', relief_since), ('freed', freed_since), ('last_event', last_event), ('gap_until', gap), ('last_scan', now)):
            if v:
                record[k] = v.isoformat()
            else:
                record.pop(k, None)
        saved = redis_set(KEY, record, RECORD_TTL_HOURS)

        order = L5_KINDS + L4_KINDS + L3_KINDS + ('after_strike',)
        lead = next((k for k in order if k in live), None)
        if lead:
            row, level = live[lead], live[lead]['level']
            info.update(floor=level, trigger=lead, since=row['since'], until=row['until'], outlets=row['outlets'], item=row['item'], ripple=RIPPLE[RIPPLE_OF[lead]])
            if lead == 'after_strike':
                info['line'] = 'The last US strike was on %s. L3 stays until 30 days pass with no new one.' % _day(_ts(row, 'last'))
                out.update(floor=level, cap=level, reason=SAYS[lead])
                return out
            say = SAYS_LEAD[lead]
            info['say'] = say
            info['line'] = ('L4 stays for 7 days after the strike of %s. Then the level is L3 until 30 quiet days pass.' if lead == 'strike' else
                            'L' + str(level) + ' stays until 7 days pass with no new report of this. The newest report is from %s.') % _day(_ts(row, 'last'))
            out.update(floor=level, cap=level, reason=SAYS[lead], act={'at': level, 'say': say + ' ' + ' '.join(info['ripple'][k] for k in ('local', 'region', 'hemisphere', 'world')), 'item': row['item']})
            return out
        if relief_since and freed_since:
            since = max(t for t in (relief_since, freed_since, last_event, gap) if t)
            days = max(0, int((now - since).total_seconds() // 86400))
            info.update(relief=relief_since.isoformat(), freed=freed_since.isoformat(), quiet_since=since.isoformat(), quiet_days=days)
            if days >= QUIET_DAYS and saved is not False:
                info['floor'], out['floor'], out['cap'] = 1, 1, 2
                out['reason'] = 'the US measures ended, the prisoners are free, and %d quiet days passed' % days
                info['line'] = 'The US measures ended, the prisoners are free, and %d quiet days passed.' % days
            else:
                out['reason'] = 'the US measures ended and the prisoners are free, but %d quiet days have not passed yet' % QUIET_DAYS
                info['line'] = 'The US measures ended and the prisoners are free. The level can go to L1 after %d quiet days. So far: %d.' % (QUIET_DAYS, days)
        else:
            if info['handover']:
                out['reason'] = 'Daniel Ortega no longer rules, Rosario Murillo does, and the US measures still stand'
            info.update(relief=relief_since.isoformat() if relief_since else None, freed=freed_since.isoformat() if freed_since else None)
            # The regional page and the landing card say this first: the week's news does not explain a resting level.
            info['rest_line'] = 'The level rests at L2, because %s.' % out['reason']
            info['line'] = 'The level rests at L2. It can fall to L1 when the US lifts its tariffs or its emergency, the political prisoners are free, and 30 quiet days pass.'
        return out
    except Exception as e:
        print('[Nicaragua Hold] failed closed at L%d: %s' % (RESTING_LEVEL, str(e)[:100]))
        info['line'] = 'The level rests at L%d.' % RESTING_LEVEL
        return out
