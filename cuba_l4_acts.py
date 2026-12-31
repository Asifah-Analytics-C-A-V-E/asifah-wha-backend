"""
cuba_l4_acts.py -- Asifah Analytics -- the other events that put Cuba at L4, from this week's headlines
v1.0.0 -- 27 December 2026
v1.1.0 -- 31 December 2026 -- an attack by Cuba needs a foreign target; a security chief and a state of war are read

THE RULE (two or more outlets, this week, for each)
  1. The US strikes Cuba, or US troops land there. cuba_us_acts.py reads this one.
  2. A humanitarian disaster that spreads past Cuba:
       * a mass departure by sea, or
       * a collapse, an epidemic, a famine or a natural disaster that brings a rescue from outside.
     Blackouts, shortages, hunger warnings, case counts and small groups on boats stop at L3.
  3. Russia or Iran makes a military move in Cuba: forces, missiles, a base, or a weapons
     delivery that the sender, Cuba, or a picture confirms.
     Visits, port calls, talks, pacts, offers and one side's claims stop at L3.
  4. Room for the unexpected: a large event in Cuba that this list does not name, when two
     outlets report the event and two outlets report that other countries act on it.
     Aid, sympathy, criticism, threats, plans and drills do not count as acting on it.
  The same move by China is read, and stops at L3.
  One outlet alone reads L2.

THE RIPPLE TEST
  Each event must say what it does in Cuba, in the region and in the world (RIPPLE below).

TWO KNOWN TRAPS
  * Old stories under a new date: 1962, 1980 and 1994, and stories from earlier years. A year, an
    anniversary or a look back in the headline takes the headline out.
  * A claim that is repeated as fact. In December 2026 several sites wrote that Russian and Iranian
    drones "arrive" in Cuba. The source was one US intelligence claim, which Cuba denies. So a
    weapons delivery needs a headline that names who confirms it.

It reads headlines that the scan already has. No fetch, no AI call. Text arrives in lower case
with accents off (the tracker's _fold).
"""

import re

__version__ = '1.1.0'

_CUBA = r"(?:\bcub(?:a|an|ans|ano|anos|ana|anas)\b|\bhavana\b|\bla habana\b|\blourdes\b|\bmariel\b|\bcienfuegos\b|\bsantiago de cuba\b)"

# A plan, a threat, a doubt, a denial, a question or a look back: not an event.
_NOT_NOW = re.compile(
    r"\b(?:plans?|planning|planned|planea\w*|planes|prepar\w*|read(?:y|ies)|brac(?:e|es|ing)|weigh\w*|consider\w*|options?|threat\w*|vows?|amenaz\w*|"
    r"fears?|feared|temor\w*|imminent|looming|inminente|wants?|quiere\w*|urg(?:e|es|ed|ing)|calls? (?:for|on)|asks?|requests?|seeks?|pide\w*|solicita\w*|"
    r"rules? out|den(?:y|ies|ied)|rejects?|dismiss\w*|niega\w*|desmiente\w*|descarta\w*|rechaz\w*|not|never|no|won't|sin|nunca|without|"
    r"prevent\w*|avert\w*|avoid\w*|head off|stop|evitar|prevenir|impedir|simulat\w*|simula\w*|drills?|exercis\w*|ejercicios?|training|"
    r"if|si|until|unless|would|will|to (?:send|deploy|deliver|build|open|station)|enviar[a-z]+|desplegar[a-z]+|"
    r"histor\w*|anniversar\w*|aniversario|years? (?:ago|after|later|since|on)|anos (?:de|despues|atras)|hace \w+ anos|decades?|decadas?|"
    r"remember\w*|recall\w*|recuerda\w*|look(?:ing)? back|timeline|cronologia|archiv\w*|cold war|guerra fria|soviet\w*|sovietic\w*|urss|ussr|"
    r"missile crisis|crisis de los misiles|crisis de octubre|fidel|kennedy|khrushchev|reagan|carter|clinton|obama|biden|elian|"
    r"1[5-9]\d\d|20[01]\d|202[0-5]|last year|el ano pasado|ano pasado|earlier this year|"
    r"what|how|why|who|que pasaria|como|por que|explain\w*|explicador|analysis|analisis|opinion|podcast|documentary|documental|film|movie|pelicula|novel|novela|book|libro|"
    r"talks?|negotiat\w*|conversaciones|offers?|ofrece\w*|propos\w*|propone\w*|agree\w*|acuerdos?|pacts?|pacto|treaty|tratado|deal|"
    r"visits?|visita\w*|port calls?|escala|like|como si)\b|\?|\u00bf", re.I)

# One side's claim, or a report of a report.
_CLAIM = re.compile(
    r"\b(?:intelligence|inteligencia|reported(?:ly)?|reports?|report(?:edly)? says?|reportes?|segun|according to|sources?|fuentes?|officials?|funcionarios?|"
    r"claims?|claimed|alleg\w*|accus\w*|acusa\w*|believed|believes|thought|suspect\w*|sospech\w*|supuest\w*|presunt\w*|habria\w*|asegura\w*|afirma\w*|"
    r"rumou?r\w*|washington post|\bwapo\b|axios|cbs|cnn|reuters|bloomberg|wsj|pentagon|pentagono|cia|southcom|rubio|hegseth|ratcliffe|trump|lawmakers?|senators?|congress\w*|exile\w*|"
    r"(?:us|u\. ?s\.|eeuu|ee\.? ?uu\.?|washington|white house|casa blanca|estados unidos) (?:says?|said|warns?|tells?|dice|dijo|advierte|denuncia)|may have|might|spotlight|allegations?)\b")
_CLAIM_ONLY = re.compile(
    r"\b(?:intelligence (?:says?|claims?|report)|reportedly|unconfirmed|sources? (?:says?|claims?)|segun fuentes|fuentes (?:dicen|aseguran)|claims?|claimed|alleg\w*|accus\w*|acusa\w*|believed|suspect\w*|sospech\w*|supuest\w*|presunt\w*|habria\w*)\b")
# The sender, Cuba itself, or a picture confirms it.
_OWN = r"(?:russian?s?|moscow|kremlin|putin|shoigu|belousov|iran(?:ian)?|tehran|cuba(?:n)?|havana|diaz-canel|rusia|moscu|teheran|la habana|minfar)"
_CONFIRMED = re.compile(
    r"\b" + _OWN + r"(?:'s|\u2019s)?(?: [\w-]+){0,3} (?:confirms?|confirmed|announces?|announced|admits?|admitted|acknowledges?|says?|said|shows? off|unveils?|unveiled|parades?|displays?|"
    r"confirma\w*|anuncia\w*|admite\w*|reconoce\w*|dice|dijo|exhibe\w*|muestra\w*)\b|"
    r"\b(?:satellite (?:images?|imagery|photos?)|photos?|video|footage|pictures?|images?) (?:confirms?|shows?|captures?|reveals?)\b|"
    r"\b(?:seen|filmed|photographed|spotted) (?:being )?(?:unload\w*|deliver\w*|arriving|at|in)\b|"
    r"\b(?:imagenes (?:satelitales|de satelite)|fotos|videos?|imagenes) (?:confirman?|muestran?|revelan?)\b")

# ── 2. Humanitarian disaster ───────────────────────────────────────────
_THOUSANDS = r"(?:(?:tens of |hundreds of )?thousands|\d{1,3}[,.]\d{3}|\d{4,}|(?:decenas de |cientos de )?miles|mass|massive|masiv[oa]s?|record (?:number|numbers|wave)|waves?|oleadas?|flotillas?|flotas?)"
_HUNDREDS = r"(?:hundreds|cientos|centenares|[2-9]\d\d)"
_QUICK = r"\b(?:in (?:a|one|a single) (?:day|night|weekend)|in (?:24|48|72) hours|overnight|this weekend|in hours|a day|per day|every day|daily|en (?:un|una|un solo|una sola|24|48|72) (?:dia|noche|horas|fin de semana)|al dia|por dia|cada dia|en horas)\b"
_PEOPLE = (r"(?:\bcubans\b|\bcuban (?:\w+ )?(?:migrants?|refugees?|rafters?|boat people|families|exodus|arrivals)\b|\brafters\b|\bbalser[oa]s\b|\bcubanos\b|\bmigrantes cubanos\b|"
           r"\b(?:flee|fled|fleeing|leave|leaving|left|exodus from|departures? from|huyen? de|huyeron de|salen de|abandonan|exodo (?:masivo )?(?:de|desde)) cuba\b)")
_SEA = (r"(?:\b(?:rafts?|boats?|boatlift|by sea|at sea|flotillas?|vessels|rafters?|florida straits?|straits? of florida|coast guard|florida keys|key west|shores?|coast|coasts|beaches)\b|"
        r"\b(?:balsas?|balser[oa]s|botes|lanchas|embarcaciones|por mar|en el mar|al mar|estrecho de (?:la )?florida|guardia costera|guardacostas|cayos de (?:la )?florida|costas?)\b)")
_LEAVE = (r"\b(?:flee\w*|fled|leav\w+|left|set (?:off|out|sail)|sail\w*|tak(?:e|es|ing) to|took to|launch\w*|head\w*|cross\w*|arriv\w*|land\w*|board\w*|reach\w*|pour\w*|stream\w*|intercept\w*|rescu\w*|overwhelm\w*|"
          r"exodus|departures?|depart\w*|boatlift|surge\w*|"
          r"huy\w*|sal(?:e|en|ieron|en)|salida|se lanzan?|lanzan|llegan?|llegaron|llegada|cruzan?|zarpan?|intercepta\w*|rescata\w*|desborda\w*|exodo|abandonan?|parten|navegan)\b")
# A total over a long time is not one wave.
_TOTAL = (r"\b(?:this year|fiscal year|so far|since|in (?:january|february|march|april|may|june|july|august|september|october|november|2026)|this month|en lo que va|este ano|ano fiscal|desde|en 2026|este mes|total|"
          r"border|frontera|parole|visas?|deport\w*|airport|flights?|vuelos?|mexico|nicaragua|darien|spain|espana|population|poblacion)\b")
_DEPARTURE = [re.compile(p) for p in (
    r"\bcoast guard (?:is |has been )?overwhelmed\b.*" + _CUBA, r"\boverwhelm\w*\b.*\b(?:cuban (?:boat )?(?:migrants|rafters|boats|arrivals|people)|cubans)\b",
    r"\bguardia costera (?:de \w+ |estadounidense )?(?:desbordada|se ve desbordada)\b.*" + _CUBA,
    r"\bflorida (?:governor |gov\. )?(?:\w+ )?declares? (?:a )?(?:state of )?emergency\b.*\b(?:cubans?|migrants?|boats|rafters)\b.*",
    r"\b(?:gobernador de )?florida declara (?:el )?(?:estado de )?emergencia\b.*\b(?:cuban\w*|balser\w*|migrantes)\b",
    r"\b(?:cuba|havana|la habana|diaz-canel) (?:opens?|abre|abrio)\b.*\b(?:ports?|puertos?|coast|coasts|costas?|mariel)\b.*\b(?:leave|departures?|emigrat\w*|salir|salida|emigrar|exodo)\b")]

_CRISIS = (r"\b(?:collaps\w*|epidemic\w*|outbreak\w*|cholera|famine|starv\w*|humanitarian|disaster|catastroph\w*|hurricane|earthquake|quake|"
           r"colaps\w*|epidemia\w*|brote\w*|colera|hambruna|humanitari[oa]\w*|desastre|catastrof\w*|huracan|terremoto|sismo)\b")
_RESCUE = (r"\b(?:airlift\w*|air bridge|(?:rescue|relief|emergency|medical) (?:teams?|mission|operation|effort|force|crews|flights)|(?:emergency )?medical teams?|field hospitals?|hospital ships?|mass evacuation|peacekeepers|"
           r"puente aereo|(?:equipos?|mision|operacion|brigadas?|vuelos) (?:\w+ )?(?:de (?:rescate|emergencia|socorro)|medic[oa]s?|humanitari[oa]s?)|equipos de rescate|hospital(?:es)? de campana|buques? hospital|evacuacion masiva|cascos azules)\b")
_OUTSIDE = (r"\b(?:international|foreign|un|u\. ?n\.|united nations|who|red cross|unicef|world food program\w*|wfp|doctors without borders|msf|european union|eu|us|u\. ?s\.|usa|american|mexic\w*|canad\w*|spain|spanish|brazil\w*|russian?|chinese|china|venezuela\w*|caricom|world|"
            r"internacional\w*|extranjer\w*|onu|naciones unidas|oms|ops|cruz roja|pma|medicos sin fronteras|union europea|ue|eeuu|ee\.? ?uu\.?|estados unidos|espana|brasil|rusia|mundo)\b")
_RESCUE_GOES = r"\b(?:launch\w*|begin\w*|began|start\w*|arriv\w*|land\w*|reach\w*|send\w*|sent|fl(?:y|ies|ew|own)|deploy\w*|rush\w*|pour\w*|open\w*|under ?way|join\w*|lanza\w*|inicia\w*|comienza\w*|llega\w*|envia\w*|aterriza\w*|despliega\w*|abre\w*|en marcha)\b"
_FAMINE = re.compile(r"\b(?:un|u\. ?n\.|united nations|ipc|wfp|onu|pma|naciones unidas)\b.*\b(?:declares?|declared|confirms?|confirmed|declara|confirma)\b.*\b(?:famine|hambruna)\b.*" + _CUBA + r"|\b(?:famine|hambruna) (?:is |officially )?(?:declared|confirmed|declarada|confirmada)\b.*" + _CUBA)
_NOT_RESCUE = re.compile(
    r"\b(?:embass\w*|embajada\w*|diplomats?|diplomatic\w*|tourists?|turistas?|citizens|ciudadanos|rafters|migrants?|migrantes|balser\w*|coast guard|guardia costera|fishermen|pescadores|"
    r"cuban (?:doctors|medical|medics|brigade|teams?|rescue\w*)|medicos cubanos|brigadas? (?:medicas? )?cuban\w*|cuba (?:sends?|sent|deploys?|envia|envio|manda|ofrece|flies)|from cuba|desde cuba|"
    r"economic rescue|bailout|rescate (?:economico|financiero)|baseball|beisbol|power grid|sistema electrico|grid)\b")


def disaster(text, hedged):
    """'departure', 'rescue' or '' for one headline: a humanitarian disaster in Cuba that has
    already spread past the island."""
    text = re.sub(r"\bwho\b(?= (?:sends?|launch\w*|declares?|teams?|deploys?|flies))", 'oms', text)        # the health agency
    text = re.sub(r"\b(?:anyone |those |all )?(?:who )?(?:wants?|wish\w*|wishing) to leave\b", 'leave', text)
    text = re.sub(r"\bdoctors without borders\b|\bmedicos sin fronteras\b", 'msf', text)
    if hedged(text) or _NOT_NOW.search(text) or not re.search(_CUBA, text):
        return ''
    if any(rx.search(text) for rx in _DEPARTURE):
        return 'departure'
    if re.search(_PEOPLE, text) and re.search(_SEA, text) and re.search(_LEAVE, text) and not re.search(_TOTAL, text):
        if re.search(r"(?:^|[^\w$])" + _THOUSANDS + r"\b", text) or (re.search(r"(?:^|[^\w$])" + _HUNDREDS + r"\b", text) and re.search(_QUICK, text)):
            return 'departure'
    if _FAMINE.search(text):
        return 'rescue'
    if (re.search(_RESCUE, text) and re.search(_CRISIS, text) and re.search(_OUTSIDE, text) and re.search(_RESCUE_GOES, text)
            and not _NOT_RESCUE.search(text)):
        return 'rescue'
    return ''


# ── 3. A military move by an outside power ─────────────────────────────
_WHO = {
    'russia': r"\b(?:russian?s?|moscow|kremlin|putin|rusia|rus[oa]s?|moscu)\b",
    'iran':   r"\b(?:iran(?:ian|ians)?|tehran|irgc|quds force|revolutionary guards?|irani(?:es)?|teheran|guardia revolucionaria)\b",
    'china':  r"\b(?:china|chinese|beijing|pla|chin[oa]s?|pekin)\b",
}
_DOES = (r"\b(?:deploy\w*|station(?:s|ed)|sends?|sent|lands?|landed|arriv\w*|mov(?:es|ed)|plac(?:es|ed)|install\w*|position(?:s|ed)|deliver\w*|hands? over|ship(?:s|ped)|unload\w*|receiv\w*|gets?|got|enter\w*|set up|sets up|"
         r"opens?|opened|reopen\w*|establish\w*|build(?:s|ing)?|built|begins?|began|starts?|started|takes? over|activat\w*|reactivat\w*|operational|"
         r"despliega\w*|desplego|desplegad\w*|envia|envian|envio|enviaron|desembarca\w*|llega|llegan|llego|llegaron|instala\w*|coloca\w*|entrega\w*|recibe\w*|recibio|descarga\w*|abre|abrio|reabre\w*|establece\w*|construye\w*|activa\w*|reactiva\w*|inicia\w*)\b")
_FORCES = (r"\b(?:troops|soldiers|paratroopers|marines|military advis[eo]rs|advis[eo]rs|special forces|(?:military |air |ground )forces|forces|brigade|battalion|fighter jets|warplanes|bombers|combat aircraft|"
           r"tropas|soldados|paracaidistas|asesores militares|fuerzas (?:especiales|militares|armadas)|brigada|batallon|cazas|bombarderos|aviones de combate)\b")
_MISSILES = r"\b(?:(?!anti)missiles?|misiles?|iskander|oreshnik|hypersonic|hipersonic\w*|s-?[34]00|air defen[cs]e (?:systems?|batter\w*)|defensa aerea|sistemas? antiaere\w*)\b"
_BASE = r"\b(?:(?:military|naval|air|spy|intelligence|submarine|drone|signals|listening)[ -](?:\w+ )?(?:base|station|post|facility)|lourdes|bases? (?:\w+ )?(?:militar\w*|naval\w*|aere\w*|de drones|de espionaje|de submarinos)|(?:estacion|centro) (?:de )?(?:espionaje|inteligencia|escucha))\b"
_ARMS = r"\b(?:weapons?|arms|drones?|shaheds?|munitions|ammunition|tanks|armou?red vehicles|armas|armamento|municiones|tanques|blindados)\b"
_THERE = r"\b(?:cuban?|havana|la habana|cuba's|cienfuegos|mariel|lourdes|santiago de cuba|cuban soil|cuban[oa]s?)\b"
_NOT_A_MOVE = re.compile(
    r"\b(?:warships?|frigates?|flotilla|navy ships?|buques?|fragatas?|submarin(?:e|o)s? (?:docks?|arriv\w*|visits?|llega\w*|atraca\w*)|tankers?|petrolero\w*|tanquero\w*|oil|crude|fuel|petroleo|combustible|aid|ayuda|rice|arroz|"
    r"solar|tourists?|turistas?|recruit\w*|recluta\w*|mercenar\w*|cubans (?:in|fighting)|ukraine|ucrania|cuban (?:troops|soldiers|fighters|mercenaries|drones)|soldados cubanos|tropas cubanas|"
    r"withdr\w+|retira\w*|leav\w+|condemn\w*|condena\w*|critici\w*|solidarity|solidaridad|support\w*|respald\w*|apoy\w*|messages?|mensajes?|near venezuela|"
    r"(?:us|u\. ?s\.|american|eeuu|ee\.? ?uu\.?|estadounidens\w+) (?:\w+ ){0,2}(?:troops|marines|soldiers|forces|base|missiles?|drones?|tropas|soldados)|guantanamo|gtmo)\b")


def foreign_moves(text, hedged):
    """[(country, kind)] for one headline. Kinds: 'forces', 'missiles', 'base', 'weapons'. A
    headline that carries one side's claim gives nothing. A weapons delivery also needs a
    headline that names who confirms it."""
    if hedged(text) or not re.search(_THERE, text) or _CLAIM.search(text) or _NOT_NOW.search(text) or _NOT_A_MOVE.search(text):
        return []
    who = [k for k, rx in _WHO.items() if re.search(rx, text)]
    if not who or not re.search(_DOES, text):
        return []
    kind = ('base' if re.search(_BASE, text) else 'missiles' if re.search(_MISSILES, text) else
            'forces' if re.search(_FORCES, text) else 'weapons' if re.search(_ARMS, text) else '')
    if not kind or (kind == 'weapons' and not _CONFIRMED.search(text)):
        return []
    return [(k, kind) for k in who]


# ── 4. Room for the unexpected ──────────────────────────────────────────
# Dec 31 2026: "Airlines suspend flights to Cuba after strike" and "Security Council meets on Cuba strike" read as
# an attack by Cuba, because "strike" is also a noun. Now Cuba must do it, and to a foreign ship, plane, base or coast.
_FOREIGN_THING = (r"(?:(?:warships?|ships?|destroyers?|frigates?|cutters?|vessels?|boats?|tankers?|freighters?|jets?|fighters?|warplanes?|planes?|aircraft|airliners?|drones?|helicopters?|bases?|embass(?:y|ies)|sailors|marines|troops|soldiers|forces|"
                  r"guantanamo|gtmo|florida|key west|miami|buques?|barcos?|lanchas?|petroleros?|avion(?:es)?|cazas?|helicopteros?|embajada|tropas|soldados))")
_CUBA_ATTACKS = (r"(?<!in )(?<!en )(?<!on )(?<!to )(?<!for )(?<!over )(?<!off )(?<!near )(?<!of )(?<!us )(?<!u\.s\. )(?:cuba|cuban (?:forces|jets?|navy|military|drones?|missiles?|troops)|fuerzas cubanas|drones cubanos)(?: (?:has|have|also|now|ha|han))? "
                 r"(?:shoots? down|shot down|downs|downed|attacks?|attacked|hits?|strikes?|struck|sinks?|sank|fires? (?:on|at)|fired (?:on|at)|seizes?|seized|captures?|captured|derrib\w+|atac\w+|hund\w+|dispar\w+|captur\w+)"
                 r"(?: (?!(?:after|as|amid|by|in|on|with|over|tras|por|en|con|from|near|off|(?:rattle|jolt|alarm|worry|spark|draw|raise|unsettle|push|send|shake|scare)s?)\b)[\w'\u2019.-]+){0,5}? " + _FOREIGN_THING + r"|(?:shot down|downed|derribado) (?:\w+ ){0,2}(?:by|por|over|sobre) cuba")

# What happened. The words are wide on purpose, because the test is the second half: other
# countries already act on it. The label is what the page says.
_HAPPENED = [(k, label, re.compile(r"\b(?:" + rx + r")\b")) for k, label, rx in (
    ('power', 'a sudden change of power in Cuba',
     r"coup|golpe de estado|(?:diaz-canel|(?:cuba's|cuban) (?:president|leader|government|regime)|raul castro|presidente cubano|gobierno cubano|regimen cubano|gobierno de cuba) (?:\w+ ){0,2}"
     r"(?:resigns?|resigned|ousted|toppled|overthrown|falls?(?! short| behind)|fell(?! short| behind)|collapses?|collapsed|killed|assassinated|dies|dead|flees|fled|removed|detained|renuncia|renuncio|cae|cayo|derrocado|asesinado|muere|murio|huye|huyo|detenido|colapsa)|"
     r"(?:cae|cayo|renuncia|muere|asesinan a|derrocan a|derrocado) (?:el )?(?:diaz-canel|raul castro|gobierno cubano|regimen cubano|gobierno de cuba|presidente cubano)|asesinato del? (?:presidente cubano|diaz-canel)|(?:fall|collapse|ouster|death|assassination) of (?:the )?(?:cuban (?:government|regime|president)|diaz-canel)"),
    ('chief', 'the death or the capture of a Cuban security chief or minister',
     r"(?:lopez miera|alvarez casas|legra sotolongo|marrero|valdes mesa|perez-oliva|(?:cuban|cuba's) (?:defen[cs]e|interior|prime|foreign) minister|ministro (?:de defensa|del interior|de las far) (?:cubano|de cuba))(?: [\w'\u2019-]+){0,3}? "
     r"(?:killed|dies|dead|captured|assassinated|muere|murio|asesinado|abatido|capturado)|(?:muere|murio|matan a|capturan a) (?:\w+ ){0,8}(?:lopez miera|alvarez casas|legra sotolongo|marrero|valdes mesa|perez-oliva)"),
    ('war', 'a declaration of war or martial law by Cuba',
     r"(?:cuba|havana|diaz-canel|cuban government) (?:declares?|declared|proclaims?) (?:a )?(?:state of )?(?:war|martial law)|(?:cuba|la habana|diaz-canel) (?:declara|declaro|decreta|decreto) (?:el |la )?(?:estado de guerra|guerra|ley marcial)"),
    ('uprising', 'an armed uprising in Cuba',
     r"uprising|mutin\w*|rebels?|rebellion|insurrection|gunmen|massacre|sublevacion|motin|rebelion|rebeldes|insurreccion|masacre|alzamiento|civil war|guerra civil"),
    ('attack', 'a Cuban attack on a foreign ship, plane or base', _CUBA_ATTACKS),
    ('accident', 'a major accident or explosion in Cuba',
     r"explosions?|explodes?|exploded|blasts?|(?:toxic|chemical|radioactive|gas) (?:cloud|leak|spill)|oil spill|radiation|radiactiv\w*|spill|derrame|fuga|nube toxica|explosion(?:es)?|estall\w*|crash\w*|sinking|sinks(?! deeper| into| further)|sank(?! deeper| into| further)|hundimiento|inferno|incendio|fire"),
    ('nature', 'a natural disaster in Cuba', r"hurricane|earthquake|quake|tsunami|flood\w*|huracan|terremoto|sismo|maremoto|inundacion\w*"),
    ('disease', 'an outbreak of disease in Cuba', r"outbreak|epidemic|virus|cholera|plague|brote|epidemia|colera|peste"),
    ('hostage', 'a seizure of people, a ship or a plane in Cuba', r"hostages?|hijack\w*|rehenes|secuestr\w*"),
    ('network', 'a cyberattack or a cut cable that starts in Cuba', r"cyber ?attacks?|undersea cables?|ciberataques?|cables? submarinos?"),
)]
# Other countries or world bodies ...
_OTHERS = (r"(?:\b(?:u\. ?s\.|us|usa|united states|washington|pentagon|white house|florida|miami|mexic\w*|bahamas|jamaica\w*|haiti|dominican\w*|cayman\w*|canada|canadian|spain|spanish|colombia\w*|venezuela\w*|brazil\w*|"
           r"russia\w*|china|chinese|eu|european|nato|un|u\. ?n\.|security council|oas|caricom|caribbean|neighbou?rs|neighbou?ring|region|airlines|world|markets?|"
           r"eeuu|ee\.? ?uu\.?|estados unidos|espana|brasil|rusia|onu|consejo de seguridad|oea|caribe|vecinos|aerolineas|mercados?)\b)")
# ... that already act on it, or feel it.
_ACTS_ON_IT = (r"\b(?:clos(?:es|ed) (?:\w+ ){0,3}(?:airspace|borders?|ports?|embass\w+|beaches|waters|straits?|coast)|shuts? (?:\w+ ){0,3}(?:airspace|borders?|ports?|beaches|embassy|refiner\w+)|(?:airspace|ports?|borders?|beaches) clos(?:es|ed)|"
               r"evacuat(?:es|ed|ing)|suspends? (?:\w+ ){0,3}(?:flights|travel|trade|shipping)|(?:flights|shipping|trade) (?:suspended|halted|grounded)|halts? (?:\w+ ){0,3}(?:flights|shipping|trade)|"
               r"declares? (?:\w+ ){0,2}emergency|(?:puts?|placed?|goes|go|on) (?:\w+ ){0,3}(?:high|full|maximum) alert|scrambles?|mobili[sz]es|sends? (?:warships?|troops|forces|jets|marines)|retaliat\w+|strikes back|"
               r"(?:holds?|calls?|convenes?|called|convened) (?:an? )?emergency (?:\w+ ){0,2}(?:meeting|session|summit)|emergency (?:\w+ ){0,2}(?:meeting|session|summit)|recogni[sz]es (?:\w+ ){0,2}(?:government|president|leader)|"
               r"reach(?:es|ed)|spreads? (?:from cuba )?(?:to|across)|spreading (?:to|across)|hits|washes ashore|(?:oil|sugar|nickel|insurance) prices (?:jump|surge|soar|spike)|"
               r"cierra\w* (?:\w+ ){0,3}(?:espacio aereo|fronteras?|puertos?|embajada|playas)|evacua\w*|suspende\w* (?:\w+ ){0,3}(?:vuelos|viajes|comercio)|vuelos suspendidos|declara\w* (?:\w+ ){0,3}emergencia|"
               r"en (?:maxima )?alerta(?: maxima)?|alerta maxima|moviliza|envian? (?:buques|tropas|fuerzas|marines)|(?:reunion|sesion|cumbre) (?:de emergencia|urgente)|convoca\w*|reconoce\w* (?:\w+ ){0,2}(?:gobierno|presidente)|llega a (?:florida|mexico|bahamas|jamaica|haiti)|se extiende (?:a|por))\b")
_US_ASSET = r"\b(?:us|u\. ?s\.|american|estadounidense|de (?:eeuu|ee\.? ?uu\.?)) (?:\w+ )?(?:navy|warship|destroyer|jet|fighter|plane|aircraft|drone|helicopter|ship|base|troops|marines|embassy|buque|avion|dron|base|helicoptero)\b|\b(?:buque|avion|dron|base|helicoptero|caza) (?:\w+ )?(?:estadounidense|de (?:eeuu|ee\.? ?uu\.?))\b"
# Known causes and small events that must not pass as the unexpected.
_KNOWN = re.compile(
    r"\b(?:blackouts?|apagon\w*|power (?:grid|cuts?|outages?)|grid|sistema electrico|sanctions?|sanciones|blockade|bloqueo|tariffs?|fuel (?:shortage|blockade|crisis)|escasez|jet fuel|"
    r"drug|narco\w*|baseball|beisbol|tourism|turismo|tourists?|turistas?|bus|car|truck|tren|autobus|cartel|smuggl\w*|immigration raid|"
    r"aid|ayuda|condolences?|condolencias|solidarity|solidaridad|firefighters?|bomberos|investigators|"
    r"rumou?r\w*|fake|bulo|falso|false|hoax|havana syndrome|sindrome de la habana|recession|inflation|music|reggaeton|viral|"
    r"near cuba|off cuba|cerca de cuba|frente a cuba|passes|bypass\w*|misses|forecast|pronostic\w*|season|temporada|"
    r"war powers|embargo|migrants?|migrantes)\b")


def unlisted(text, hedged):
    """(kind, page words, reaches past Cuba) for one headline, or None. The event is a fact in the
    headline. 'Reaches' means that another country or a world body already acts on it."""
    text = re.sub(r"\bthe who\b", 'oms', text)
    if hedged(text) or not re.search(_CUBA + r"|diaz-canel", text) or _NOT_NOW.search(text) or _CLAIM_ONLY.search(text) or _KNOWN.search(text):
        return None
    for kind, label, rx in _HAPPENED:
        if rx.search(text):
            far = bool(re.search(_OTHERS, text) and re.search(_ACTS_ON_IT, text)) or (kind == 'attack' and bool(re.search(_US_ASSET, text)))
            return kind, label, far
    return None


# ── What each event means (the ripple test) ────────────────────────────
NAME = {'russia': ('Russia', 'Russian'), 'iran': ('Iran', 'Iranian'), 'china': ('China', 'Chinese')}
SAY = {
    'departure': 'Two or more outlets report a mass departure of Cubans by sea.',
    'rescue':    'Two or more outlets report a disaster in Cuba that brings a rescue from other countries.',
    'forces':    'Two or more outlets report %(adj)s forces in Cuba.',
    'missiles':  'Two or more outlets report %(adj)s missiles or air defenses in Cuba.',
    'base':      'Two or more outlets report a %(adj)s military or intelligence base in Cuba.',
    'weapons':   'Two or more outlets report a confirmed delivery of %(adj)s weapons to Cuba.',
    'move':      'Two or more outlets report a %(adj)s military move in Cuba.',
    'unlisted':  'Two or more outlets report %(label)s, and other countries act on it.',
    'one':       'One outlet reports this: %s. No second outlet confirms it.',
}
ACT = {'departure': 'mass departure by sea', 'rescue': 'disaster with a rescue from outside', 'forces': '%(adj)s forces in Cuba',
       'missiles': '%(adj)s missiles or air defenses in Cuba', 'base': '%(adj)s military or intelligence base in Cuba',
       'weapons': 'confirmed %(adj)s weapons delivery to Cuba', 'move': '%(adj)s military move in Cuba', 'unlisted': '%(label)s'}
# Standing facts and open choices, true before the event and after it. Never this week's news, never what a
# government must do: the regional text shows these sentences too.
RIPPLE = {
    'strike': {'local': 'In Cuba, fuel and electricity were already short, so damage is hard to repair.',
               'region': 'In the region, people who leave Cuba by sea usually reach Florida, Mexico or the Caribbean islands first.',
               'world': 'In the world, Russia and China are Cuba\u2019s main partners, and each can choose between protest, aid and force.'},
    'departure': {'local': 'In Cuba, a departure by sea costs lives, and towns lose workers.',
                  'region': 'In the region, people who leave Cuba by sea usually reach Florida, the Bahamas or Mexico first.',
                  'world': 'In the world, a mass departure tests the US fuel blockade on Cuba.'},
    'rescue': {'local': 'In Cuba, the state has little fuel and money for a disaster.',
               'region': 'In the region, disease and departures can spread to Florida and the Caribbean.',
               'world': 'In the world, aid to Cuba can become a contest between the United States and its rivals.'},
    'unlisted': {'local': 'In Cuba, an event of this size can put public order at risk.',
                 'region': 'In the region, other countries already act on it.',
                 'world': 'In the world, Washington, Moscow and Beijing each have a stake in Cuba. This event is not on our list, so read the reports first.'},
    'move': {'local': 'In Cuba, a foreign force can make the island a military target.',
             'region': 'In the region, the United States has forces in Florida and at Guant\u00e1namo Bay, on the island itself.',
             'world': 'In the world, Washington and %(name)s would face each other 90 miles from Florida.'},
}


def words(kind, who='', label=''):
    """(act, sentence, ripple) for one event, in plain words."""
    name, adj = NAME.get(who, ('', ''))
    f = {'name': name, 'adj': adj, 'label': label}
    ripple = {k: v % f for k, v in RIPPLE['move' if who else kind].items()}
    act = ACT[kind] % f
    say = SAY[kind] % f
    if adj[:1] in 'I':
        say = say.replace(' a Iranian', ' an Iranian')
    return act, say, ripple


def ripple_line(ripple):
    return ' '.join(ripple.get(k, '') for k in ('local', 'region', 'world')).strip()
