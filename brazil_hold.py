"""
brazil_hold.py -- Asifah Analytics -- WHA backend
v1.0.0 -- 26 December 2026

BRAZIL'S LEVEL RULES (proposed Dec 26 2026, for the site owner to confirm)

  RESTS AT L2 while the extra US tariffs of July 2026 are in force. A quiet news
  week does not lift a tariff, so it does not lower the level.
  UP TO L3, when 2 or more outlets report one of these in the last 7 days:
    measure   a new tariff or export limit by the US, China or Brazil takes
              effect, or gets a start date
    force     a US official threatens to use force in Brazil
    plot      police stop an armed plot against the government, or a mob or an
              attacker hits a federal building or a national leader
              (PLOT_COUNTS = False takes a stopped plot out of this rule)
    gangs     gangs attack the state in several places at once, or one raid or
              attack kills 20 or more people
  UP TO L4, when 2 or more outlets report one of these in the last 7 days:
    us        the US strikes inside Brazil without the government's approval
    army      the army, or part of it, moves against the elected government
  L3 and L4 stay for 7 days after the newest such report.
  DOWN TO L1, when both of these are true:
    relief    2 or more outlets report that the US ends the extra tariffs, or that
              the two sides sign a trade deal
    quiet     then 30 days pass with none of the events above

WHAT DOES NOT COUNT
  * One gang that kills another. Brazil had 40,775 violent deaths in 2025 (Brazilian
    Forum on Public Safety). A shooting is not a change in Brazil's posture.
  * A proposal, a hearing, a study or a threat of a tariff. Those are L2.
  * A US strike that the Brazilian government approved. That is support.
  * A Brazilian official who warns that the US could strike. The threat must be
    Washington's own.
  * The old coup case of 2022 and 2023, and its trials.

  The headline decides, never the article text and never a social post. On any error
  the resting level holds. colombia_hold.py is the pattern. No fetch, no AI call.
  One Redis record: brazil:hold_state.

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

import re
from datetime import datetime, timedelta, timezone

import armed_groups as G
from haiti_hold import _day, _headline, _ts, fold

__version__ = '1.0.0'

KEY = 'brazil:hold_state'
RESTING_LEVEL = 2
PLOT_COUNTS = True
WINDOW_HOURS = 7 * 24
KEEP_DAYS = 7
QUIET_DAYS = 30
MASS_RAID = 20
RECORD_TTL_HOURS = 24 * 400

REST = 'the extra US tariffs of up to 37.5% on some Brazilian goods are still in force'


def _c(p):
    return re.compile(p, re.I)


_BR = (r"(?:brazil\w*|brasil\w*|lula|planalto|itamaraty|embraer|pcc|comando vermelho|red command|first capital command|rio de janeiro|sao paulo|amazonia)")
_HERE = _c(r"\b" + _BR + r"\b")
_USA = (r"(?:\bus\b|\bu\.s\.|\busa\b|\bunited states\b|\bamericans?\b|\bwashington\b|\bwhite house\b|\bpentagon\b|\bsouthcom\b|\btrump\b|\brubio\b|\bhegseth\b|\bgreer\b|\bustr\b|"
        r"\beua\b|\bestados unidos\b|\bnorte-?american[oa]s?\b|\bamerican[oa]s?\b|\bcasa branca\b|\bpentagono\b)")
_CHN = r"(?:\bchina\b|\bchinese\b|\bbeijing\b|\bpequim\b|\bchines(?:a|as|es)?\b)"
# Not an event: a plan, a proposal, a doubt, a question or history.
_HEDGE = _c(
    r"\?|\bcould\b|\bmay\b|\bmight\b|\bwould\b|\bif\b|\bunless\b|\bplans? to\b|\bpropos\w*|\bconsider\w*|\bweigh\w*|\bmull\w*|\bstud(?:y|ies|ying)\b|\bhearing\b|\bcomment period\b|\breport\w* analy\w*|"
    r"\bthreat\w*|\bwarn\w*|\bfear\w*|\brisk\w*|\bseek\w*|\bwants?\b|\burg\w+|\bcalls? (?:for|on)\b|\bready to\b|\bset to\b|\bprepar\w*|\bpoised\b|\bavoid\w*|\bpostpon\w*|\bdelay\w*|\bsuspend\w* (?:the )?tariffs?\b|"
    r"\bpode(?:m|ra|rao|ria|riam)?\b|\bse\b(?= [a-z]+(?:r|rem|sse)\b)|\bpropoe\w*|\bproposta\b|\bavalia\w*|\bestuda\w*|\bameac\w*|\balerta\w*|\brisco\b|\btem(?:e|em|or)\b|\bquer(?:em)?\b|\bpretende\w*|\baudiencia\b|\badia\w*|\bevita\w*|"
    r"\banniversar\w*|\baniversario\b|\byears? (?:ago|after|since|on)\b|\bha \w+ anos\b|\b(?:19\d\d|20[01]\d|202[0-5])\b|\bone year\b|\bum ano\b|\bdesde (?:julho|agosto)\b|\bsince (?:july|august)\b")
_DENY = _c(r"\bden(?:y|ies|ied)\b|\bneg(?:a|am|ou|aram)\b|\bdesmente\w*|\bdescarta\w*|\brules? out\b|\babsurd\w*|\bfake\b|\bfals[oa]s?\b|\bfalse\b")

# ── a new tariff or export limit ──
_TARIFF = r"(?:tariffs?|dut(?:y|ies)|surcharges?|levy|levies|export (?:ban|curbs?|limits?|controls?|tax|taxes|restrictions?)|import ban|embargo|tarifas?|tarifaco|sobretaxas?|taxas?|sobretarifas?|restricoes|restricao|embargo|imposto de exportacao|cotas?)"
_ACT = (r"(?:impose[sd]?|imposing|slap(?:s|ped)?|hit[s]? .{0,30} with|order(?:s|ed)|sign(?:s|ed)|rais(?:es|ed)|hike[sd]?|appl(?:ies|ied)|announce[sd]?|takes? effect|took effect|(?:comes?|came|enters?|entered) into (?:force|effect)|start(?:s|ed)?(?: on| today)?|"
        r"retaliate[sd]?|restrict(?:s|ed)|limit(?:s|ed)|ban(?:s|ned)|block(?:s|ed)|halt(?:s|ed)|suspend(?:s|ed) (?:imports|exports|licen[cs]es)|"
        r"impoe[m]?|impos|impuseram|aplica[m]?|aplicou|decreta|decretou|determina|determinou|anuncia[m]?|anunciou|assina|assinou|eleva|elevou|aumenta|aumentou|taxa|sobretaxa|entra[m]? em vigor|entrou em vigor|entraram em vigor|comeca[m]? a valer|passa[m]? a valer|retalia|retaliou|restringe|restringiu|limita|limitou|proibe|proibiu|bloqueia|bloqueou|suspende|suspendeu)")
_MEASURE = [_c(r"\b" + _ACT + r"\b.{0,70}\b" + _TARIFF + r"\b"), _c(r"\b" + _TARIFF + r"\b.{0,60}\b" + _ACT + r"\b"),
            _c(r"\b(?:brazil|brasil|lula|china|us|eua|trump)\b.{0,25}\b(?:restrict(?:s|ed)|limit(?:s|ed)|ban(?:s|ned)|block(?:s|ed)|halt(?:s|ed)|suspend(?:s|ed)|tax(?:es|ed)|restringe|restringiu|limita|limitou|proibe|proibiu|bloqueia|bloqueou|suspende|suspendeu|taxa|taxou)\b.{0,40}\b(?:exports?|imports?|minerals?|rare earths?|beef|soy\w*|exportac\w+|importac\w+|minerais|terras raras|carne|soja)\b")]
_NOT_MEASURE = _c(r"\bresponse\b|\brespon[sd]\w*|\bresposta\b|\baneel\b|\bconta de luz\b|\bluz\b|\bagua\b|\bpassagem\b|\bpedagio\b|\blift\w*|\bremov\w*|\bexempt\w*|\bcuts?\b|\bcut(?:ting)?\b|\breduc\w*|\blower\w*|\bscrap\w*|\brelief\b|\bends?\b|\brefund\w*|\bunder (?:a )?(?:us )?tariff|\bdespite\b|\btruce\b|\btregua\b|\bisen\w*|\bretira\w*|\breduz\w*|\bderruba\w*|\bexclu\w*|\bzera\w*|\btarifa zero\b|\bfare\b|\bsob tarifa\b|\bapesar\b"
                  r"|\bgroup\b|\bgrupo\b|\bsupreme court (?:strikes|rules)\b|\bselic\b|\bjuros\b|\binterest rate\b|\benergia\b|\bonibus\b|\bmetro\b|\bbusiness\b.{0,10}\brates?\b|\bprevious\w*|\bnext year\b|\bbig techs?\b|\bcota[s]? (?:raciais|de tela)\b|\bracial\b|\bmexic\w*|\bcanad\w*|\bindia\b|\bargentin\w*|\beuropean union\b|\buniao europeia\b")
_ON_BRAZIL = _c(r"\b(?:on|against|from|to|sobre|contra|do|da|dos|das|ao|aos|de|a)\b.{0,40}\bbra[sz]il\w*|\bbra[sz]il(?:ian|eir\w+)?\b.{0,40}\b(?:goods|exports?|sugar|aircraft|planes?|jets?|beef|coffee|steel|products?|produtos|avioes|aeronaves|acucar|carne|cafe|aco|minerals?|rare earths?|soy\w*)\b|\bbra[sz]il\b.{0,30}\b(?:retaliat\w*|retalia\w*|restrict\w*|restringe\w*|limit\w*|ban(?:s|ned)|taxa|taxou|imposes?|impoe|bloqueia\w*|suspende\w*)\b|\bembraer\b")

# ── a US threat of force ──
_FORCE = r"(?:strikes?|airstrikes?|air strikes?|military (?:action|force|operation|intervention|strikes?)|bomb\w*|raids?|troops|ground operations?|legitimate targets?|ataques?|atacar|bombarde\w+|acao militar|intervencao militar|operac(?:ao|oes) (?:militar|terrestre)\w*|alvos? legitimos?|tropas)"
_THREAT = r"(?:threaten\w*|warns?|warned|vows?|vowed|says?|said|could|may|will|ready|weighs?|weighing|considers?|considering|plans?|planning|prepares?|preparing|does not rule out|won'?t rule out|refuses to rule out|not ruling out|calls?|called|ameaca\w*|alerta\w*|diz|disse|afirma\w*|avalia\w*|considera\w*|planeja\w*|prepara\w*|nao descarta|chama|classifica\w*)"
_US_THREAT = [_c(r"^[^,:;]{0,40}" + _USA + r"(?:'s)?(?:[\s,'-]+[\w'.-]+){0,5}?[\s,]+" + _THREAT + r"\b.{0,90}\b" + _FORCE + r"\b")]
_BR_SPEAKS = _c(r"^(?:brazil(?:ian)?|brasil|lula|itamaraty|governo lula|governo brasileiro|mauro vieira|vieira|amorim|celso amorim|foreign minister|chanceler)\b")
_BR_PLACE = _c(r"\b(?:brazil\w*|brasil\w*|pcc|comando vermelho|rio de janeiro|sao paulo)\b")

# ── a plot or an attack against the state ──
_FED = (r"(?:capital|brasilia|congress|congresso|senate|senado|supreme court|supremo|stf|planalto|presidential palace|inauguration|posse|president lula|presidente lula|lula|alckmin|alexandre de moraes|moraes|ministros do stf|justices?|federal buildings?|esplanada|tres poderes)")
_STOPS = r"(?:police|authorities|agents|policia|pf|pcdf|operac(?:ao|oes)|operation|arrest\w*|raid(?:s|ed)?|foil\w*|thwart\w*|stop(?:s|ped)?|target(?:s|ed)?|dismantl\w*|detain\w*|pres[oa]s?|prende\w*|mira|desarticula\w*|impede\w*|investiga\w*|frustra\w*|apreende\w*)"
_PLOT = r"(?:plot(?:s|ted|ting)?|plan(?:s|ned|ning)?|plan[eo]s?|planej\w+|tram\w+|conspir\w+|network suspected)"
_VIOLENT = r"(?:attack\w*|bomb\w*|explosive\w*|kill\w*|assassinat\w*|violent|violence|ataques?|atentados?|explosiv\w*|matar|assassin\w*|morte de|armas)"
_NOT_PLOT = _c(r"\bbolsonaro\b|\bcoup plot\b|\btrama golpista\b|\bgolpistas?\b|\b8 de janeiro\b|\b8/1\b|\bjan(?:uary)?\.? 8\b|\bconvict\w*|\bconden\w*|\bsentenc\w*|\btrial\b|\bjulgament\w*|\bpunhal\b|\bbraga netto\b|\b(?:19\d\d|20[01]\d|202[0-5])\b|\bfilm\w*|\bserie\b|\bnovela\b|\bpcc planej\w*|\bmoro\b|\bfour years ago\b|\bquatro anos\b")
_STORM = [_c(r"\b(?:storm(?:s|ed)?|invade[ds]?|break(?:s)? into|broke into|ransack\w*|attack(?:s|ed)?|bomb\w*|explosions?|fires? (?:at|on)|shots? fired at|invad\w+|depred\w+|atac(?:a|am|ou|aram)|explosao|explosoes|atentado|tiros)\b.{0,50}\b(?:brazil\w* (?:congress|supreme court|presidential palace|president)|congresso(?: nacional)?|stf|supremo|palacio do planalto|planalto|esplanada|tres poderes|brasilia'?s? government buildings?|president lula|presidente lula)\b")]
_NOT_STORM = _c(r"\bverbal\w*|\bcritic\w*|\btweet\w*|\bdiscurso\b|\bspeech\b|\bsays?\b|\bdiz\b|\bgastos?\b|\beconomia\b|\bcyber\w*|\bhacker\w*|\bsimulad\w*|\btreinament\w*|\bdrill\b|\bflavio\b|\bdeputad\w*|\bsenador\w*|\boposicao\b|\bopposition\b|\bnas redes\b")

# ── gangs against the state ──
_GANG = r"(?:gangs?|pcc|comando vermelho|red command|first capital command|factions?|faccao|faccoes|criminosos|crime organizado|organi[sz]ed crime|traficantes?|terceiro comando|bonde do maluco|milicias?)"
_WAVE = [_c(r"\b(?:wave|string|series|spate) of (?:\w+ ){0,2}(?:attacks?|violence|bus burnings?|arson)\b"), _c(r"\b(?:onda|serie|sequencia) de (?:ataques?|atentados?|violencia|incendios?)\b"),
         _c(r"\b(?:burn(?:s|ed)?|torch(?:es|ed)?|set fire to)\b.{0,25}\b(?:buses|vehicles)\b"), _c(r"\bbuses (?:burned|torched|set on fire)\b"),
         _c(r"\b(?:queimam|incendeiam|incendiaram|queimaram)\b.{0,25}\b(?:onibus|veiculos)\b"), _c(r"\bonibus (?:queimados|incendiados)\b"),
         _c(r"\bataques? (?:simultaneos?|coordenados?|em (?:varias|diversas) cidades)\b"), _c(r"\b(?:coordinated|simultaneous) (?:gang )?attacks?\b")]
_RAID = _c(r"\b(?:raid|police operation|operation|shootout|gun ?battle|gang attack|prison (?:riot|massacre)|megaoperac\w+|operac(?:ao|oes)|confronto|tiroteio|chacina|massacre|rebeliao)\b")

# ── a US strike inside Brazil ──
_HIT = r"(?:(?:air|drone|missile|military)[ -]?strikes?|airstrikes?|strikes?|struck|bomb(?:s|ed|ings?)?|raid(?:s|ed)?|bombarde\w+|bombardeios?|ataque (?:aereo|militar|com drones?)|ataca(?:m)?|atacaram|atacou)"
_US_HIT = [_c(_USA + r"(?:'s)?(?:[\s,'-]+(?!backed\b|help|support|intelligence|aid\b|apoio|with\b|com\b)[\w'.-]+){0,6}?[\s,-]+" + _HIT + r"\b"), _c(_HIT + r"(?:[\s,]+[\w'.-]+){0,3}?[\s,]+(?:by|from|dos?|das?|de|pelos?)(?: the| os| los)?[\s,]+" + _USA)]
_SOIL = _c(r"\b(?:in|inside|on|within|no|em|dentro do|sobre o|contra o)(?: the| territorio| soil| solo| interior do)?[\s,]+(?:northern |western |southern )?(?:brazil\w*|brasil\w*|rio de janeiro|sao paulo|amazon\w*|amazonas|roraima|acre|foz do iguacu)\b|\bbrazilian (?:soil|territory)\b|\b(?:solo|territorio) brasileiro\b|\b(?:pcc|comando vermelho)\b.{0,30}\b(?:camps?|bases?|leaders?|targets?|lideres?|alvos?)\b")
_ELSEWHERE = _c(r"\bboats?\b|\bvessels?\b|\bships?\b|\bembarca\w+|\bbarcos?\b|\blanchas?\b|\bnavios?\b|\bat sea\b|\bcaribbean\b|\bcaribe\b|\bpacific\w*|\bvenez\w+|\bcolombia\w*|\becuador\w*|\bequador\w*|\bmexic\w+|\biran\w*|\bcuba\w*|\bparagua\w+|\bbolivia\w*|\btariff\w*|\btarifa\w*|\bstrikes? (?:a |down |back|trade )|\bworkers?\b|\bunion\b|\bgreve\b|\bverbal\w*|\bcritic\w*|\bnas redes\b|\bpix\b")
_YES = _c(r"\bwith (?:brazil(?:'s|ian)?|lula(?:'s)?|brasilia(?:'s)?)(?: government(?:'s)?)? (?:approval|consent|permission|blessing|help)\b|\bjoint(?:ly)?\b|\bat brazil(?:'s|ian)? request\b|\bconjunt\w+|\bcom (?:a )?(?:autorizacao|aprovacao|permissao|aval)\b|\ba pedido do (?:governo|brasil)\b|\b(?:brazil|brasil|lula|governo) (?:approve[sd]|authori[sz]e[sd]|autoriz\w+|aprov\w+)\b")

# ── the army against the government ──
_ARMY = r"(?:army|military|armed forces|troops|soldiers|generals?|tanks?|exercito|militares|forcas armadas|tropas|generais|tanques|quartel\w*)"
_COUP = [_c(r"\b" + _ARMY + r"\b(?:[\s,]+[\w'.-]+){0,3}?[\s,]+(?:seiz(?:e|es|ed)|tak(?:e|es) (?:over|control|power)|took (?:over|control|power)|oust(?:s|ed)?|topple[sd]?|depos(?:e|es|ed)|overthr(?:ow|ows|ew)|surround(?:s|ed)?|mutin(?:y|ies|ied)|rebel(?:s|led)?|refuse[sd]? (?:to obey|orders)|tomam|tomaram|depoem|depuseram|derrubam|derrubaram|cercam|cercaram|se rebelam|se rebelaram|se amotinam|desobedecem)\b"),
         _c(r"\b(?:military coup|coup d'?etat|coup attempt|golpe (?:militar|de estado)|tentativa de golpe|army mutiny|motim (?:militar|no exercito))\b.{0,30}\b(?:in|no|em|under ?way|em curso|derruba|topples?|ousts?)\b")]
_NOT_COUP = _c(r"\bbolsonaro\b|\btrama\b|\bplot\b|\btrial\b|\bjulgament\w*|\bconden\w*|\bconvict\w*|\bsentenc\w*|\bstf\b|\bsupreme court\b|\b8 de janeiro\b|\bjan(?:uary)?\.? 8\b|\bpen(?:a|as)\b|\bdosimetria\b|\bamnesty\b|\banistia\b|\bdictatorship\b|\bditadura\b|\bregime\b|\bfavelas?\b|\bgangs?\b|\bfaccao\b|\bfaccoes\b|\btraficant\w*|\bcocaine\b|\bdrugs?\b|\bgarimp\w*|\bmin(?:ers|ing)\b"
               r"|\bbolivia\w*|\bvenezuela\w*|\bmali\b|\bniger\b|\bguinea\b|\bguine\b|\bperu\w*|\bcolombia\w*|\bmyanmar\b|\bincendio\w*|\bflood\w*|\benchente\w*")

# ── the tariffs end ──
_RELIEF = [_c(r"\b(?:lift|remove|end|scrap|drop|cancel)(?:s|ed|ped)?\b.{0,30}\b(?:all |the |extra |additional |punitive )*tariffs\b.{0,30}\bbrazil\w*"), _c(r"\b(?:retira|retiram|derruba|derrubam|suspende|encerra|elimina|revoga)\w*\b.{0,30}\b(?:tarifaco|tarifas|sobretaxas?)\b.{0,40}\b(?:brasil\w*)"),
           _c(r"\b(?:brazil and (?:the )?(?:us|united states)|(?:us|united states) and brazil|brasil e (?:eua|estados unidos)|(?:eua|estados unidos) e brasil)\b.{0,30}\b(?:sign(?:s|ed)?|assinam|assinaram|fecham|fecharam)\b.{0,30}\b(?:trade (?:deal|agreement|pact)|acordo (?:comercial|de comercio|tarifario))\b")]
_PART = _c(r"\bsome\b|\bpartial\w*|\bcoffee\b|\bbeef\b|\bsugar\b|\baircraft\b|\balguns\b|\bparte\b|\bparcial\w*|\bcafe\b|\bcarne\b|\bacucar\b|\bavioes\b|\bframework\b|\bcalls?\b|\bask\w*|\bpede\w*|\bwill\b|\bvai\b")


def measure(title):
    """A new tariff or export limit that is in force or has a date."""
    t = fold(title)
    return bool(_ON_BRAZIL.search(t) and any(rx.search(t) for rx in _MEASURE)) and not (_HEDGE.search(t) or _DENY.search(t) or _NOT_MEASURE.search(t))


def us_threat(title):
    """A US official says that force inside Brazil is an option."""
    t = fold(title)
    return bool(_BR_PLACE.search(t) and any(rx.search(t) for rx in _US_THREAT)) and not (_DENY.search(t) or _BR_SPEAKS.search(t) or _ELSEWHERE.search(t) or re.search(r"\?", t))


def plot(title):
    """Police stop an armed plot against the federal government or its leaders."""
    t = fold(title)
    if _NOT_PLOT.search(t) or not re.search(r"\b" + _FED + r"\b", t):
        return False
    return bool(re.search(r"\b" + _STOPS + r"\b", t) and re.search(r"\b" + _PLOT + r"\b", t) and re.search(r"\b" + _VIOLENT + r"\b", t))


def storm(title):
    """An attack on a federal building or on the president."""
    t = fold(title)
    return any(rx.search(t) for rx in _STORM) and not (_NOT_STORM.search(t) or _NOT_PLOT.search(t) or _HEDGE.search(t) or _DENY.search(t) or re.search(r"\b" + _PLOT + r"\b", t))


def gangs(title):
    """Gangs attack the state in several places, or one raid or attack kills 20 or more."""
    t = fold(title)
    if _HEDGE.search(t) or _DENY.search(t) or G._TOTAL.search(t) or G._LIST.search(t):
        return False
    if re.search(r"\b" + _GANG + r"\b", t) and any(rx.search(t) for rx in _WAVE) and not re.search(r"\bsuspeit\w*|\bsuspects?\b|\bpres[oa]s?\b|\barrest\w*", t):
        return True
    return bool(_RAID.search(t) and _HERE.search(t)) and G.people(title, 'killed') >= MASS_RAID


def us_strike(title):
    """'against', 'approved' or None: does this headline report a US strike inside Brazil?"""
    t = fold(title)
    if _HEDGE.search(t) or _DENY.search(t) or _ELSEWHERE.search(t) or not _SOIL.search(t) or not any(rx.search(t) for rx in _US_HIT):
        return None
    return 'approved' if _YES.search(t) else 'against'


def army(title):
    """The army, or part of it, moves against the elected government."""
    t = fold(title)
    return bool(_HERE.search(t) and any(rx.search(t) for rx in _COUP)) and not (_HEDGE.search(t) or _DENY.search(t) or _NOT_COUP.search(t))


def relief(title):
    t = fold(title)
    return any(rx.search(t) for rx in _RELIEF) and not (_HEDGE.search(t) or _DENY.search(t) or _PART.search(t))


SAYS = {
    'us': 'the US struck inside Brazil without the approval of its government',
    'army': 'the army, or part of it, moved against the elected government',
    'force': 'a US official threatened to use force in Brazil',
    'measure': 'a new tariff or trade limit has a start date or is in force',
    'plot': 'police stopped an armed plot against the federal government',
    'storm': 'a federal building or a national leader came under attack',
    'gangs': 'gangs attacked the state in several places, or one raid or attack killed 20 or more people',
}
SAYS_LEAD = {
    'us': 'The US struck inside Brazil without the approval of its government.',
    'army': 'Part of Brazil\'s army moved against the elected government.',
    'force': 'A US official threatened to use force in Brazil.',
    'measure': 'A new tariff or trade limit has a start date or is in force.',
    'plot': 'Police stopped an armed plot against the federal government.',
    'storm': 'A federal building or a national leader came under attack.',
    'gangs': 'Gangs attacked the state in several places, or one raid or attack killed 20 or more people.',
}
L4_KINDS = ('us', 'army')
L3_KINDS = ('storm', 'force', 'measure', 'plot', 'gangs')
_READERS = {'us': lambda t: us_strike(t) == 'against', 'us_ok': lambda t: us_strike(t) == 'approved', 'army': army, 'force': us_threat, 'measure': measure,
            'plot': plot, 'storm': storm, 'gangs': gangs, 'relief': relief}


def read(articles):
    """What the headlines say, by rule. Pure: no Redis."""
    import banner_gate
    out = {k: [] for k in _READERS}
    for a in articles or []:
        if not isinstance(a, dict) or banner_gate.is_social(a):
            continue
        t = _headline(a)
        for k, fn in _READERS.items():
            if fn(t):
                out[k].append(a)
    if not PLOT_COUNTS:
        out['plot'] = []
    return out


def _backed(items, now):
    """(newest report date, lead item, outlets) when 2 or more outlets carry it in the window."""
    import banner_gate
    if not items:
        return None
    sup = banner_gate.support(items, hours=WINDOW_HOURS, min_outlets=2, now=now)
    outlets = [o for o in sup.get('outlets') or [] if o and o != 'unknown']
    if len(outlets) < 2:
        return None
    fresh = [a for a in items if banner_gate.is_fresh(a, WINDOW_HOURS, now)]
    newest = max(min(banner_gate._item_time(a), now) for a in fresh)
    lead = max(fresh, key=lambda a: (str(a.get('language') or 'en')[:2] == 'en', banner_gate._item_time(a)))
    return newest, lead, outlets


def _keep(record, kind, hit, now):
    """Write a new report of one event, or drop the event after 7 quiet days."""
    rows = record.setdefault('events', {})
    row = rows.get(kind) if isinstance(rows.get(kind), dict) else None
    if hit and (row is None or _ts(row, 'last') is None or hit[0] > _ts(row, 'last')):
        newest, lead, outlets = hit
        rows[kind] = {'last': newest.isoformat(), 'since': (row or {}).get('since') or newest.isoformat(), 'outlets': outlets[:5],
                      'item': {'title': str(lead.get('title') or '')[:240], 'url': str(lead.get('url') or ''), 'source': str(lead.get('source') or lead.get('outlet') or ''),
                               'language': str(lead.get('language') or 'en')[:2], 'published': newest.isoformat()}}
    row = rows.get(kind)
    if row and (_ts(row, 'last') is None or now - _ts(row, 'last') > timedelta(days=KEEP_DAYS)):
        rows.pop(kind, None)
    return rows.get(kind)


def state(articles, redis_get, redis_set, now=None):
    """{'floor', 'cap', 'reason', 'info', 'act'} for the engine's hold step. L3 and L4 come only from here."""
    now = now or datetime.now(timezone.utc)
    info = {'version': __version__, 'floor': RESTING_LEVEL, 'resting_level': RESTING_LEVEL, 'trigger': '', 'since': None, 'until': None, 'relief': None,
            'quiet_days': 0, 'quiet_days_needed': QUIET_DAYS, 'events': [], 'line': ''}
    out = {'floor': RESTING_LEVEL, 'cap': RESTING_LEVEL, 'reason': REST, 'say_rest': True, 'info': info, 'act': None}
    try:
        record = redis_get(KEY)
        record = dict(record) if isinstance(record, dict) else {}
        r = read(articles)
        live = {}
        for k in L4_KINDS + L3_KINDS:
            row = _keep(record, k, _backed(r[k], now), now)
            if row:
                live[k] = row
                info['events'].append({'id': k, 'level': 4 if k in L4_KINDS else 3, 'says': SAYS[k], 'title': row['item']['title'], 'source': row['item']['source'],
                                       'url': row['item']['url'], 'published': row['last'], 'outlets': row['outlets']})
        relief_since, last_event, last_scan, gap = (_ts(record, k) for k in ('relief', 'last_event', 'last_scan', 'gap_until'))
        hit = _backed(r['relief'], now)
        if hit and relief_since is None:
            relief_since = hit[0]
        if live:
            newest = max(_ts(v, 'last') for v in live.values())
            last_event = max(x for x in (last_event, newest) if x)
        if 'measure' in live and relief_since and _ts(live['measure'], 'last') > relief_since:
            relief_since = None                          # a new tariff after the deal: the deal no longer holds
        if last_scan and now - last_scan > timedelta(hours=72):
            gap = now                                    # no reading is not quiet
        for k, v in (('relief', relief_since), ('last_event', last_event), ('gap_until', gap), ('last_scan', now)):
            if v:
                record[k] = v.isoformat()
            else:
                record.pop(k, None)
        saved = redis_set(KEY, record, RECORD_TTL_HOURS)

        lead = next((k for k in L4_KINDS + L3_KINDS if k in live), None)
        if lead:
            row, level = live[lead], 4 if lead in L4_KINDS else 3
            last = _ts(row, 'last')
            info.update(floor=level, trigger=lead, since=row['since'], until=(last + timedelta(days=KEEP_DAYS)).isoformat(), outlets=row['outlets'], item=row['item'], say=SAYS_LEAD[lead])
            info['line'] = 'L%d stays until 7 days pass with no new report of this. The newest report is from %s.' % (level, _day(last))
            out.update(floor=level, cap=level, reason=SAYS[lead], act={'at': level, 'say': SAYS_LEAD[lead], 'item': row['item']})
            return out
        if relief_since:
            since = max(t for t in (relief_since, last_event, gap) if t)
            days = max(0, int((now - since).total_seconds() // 86400))
            info.update(relief=relief_since.isoformat(), quiet_since=since.isoformat(), quiet_days=days)
            if days >= QUIET_DAYS and saved is not False:
                info['floor'], out['floor'] = 1, 1
                out['reason'] = 'the US tariffs ended, and %d days passed with no new clash' % days
                info['line'] = 'The extra US tariffs ended, and %d quiet days passed.' % days
            else:
                out['reason'] = 'the US tariffs ended or a trade deal was signed, but %d quiet days have not passed yet' % QUIET_DAYS
                info['line'] = 'The US tariffs ended, or a trade deal was signed. The level can go to L1 after %d quiet days. So far: %d.' % (QUIET_DAYS, days)
        else:
            info['line'] = 'The level rests at L2 until the extra US tariffs end and 30 quiet days pass.'
        return out
    except Exception as e:
        print('[Brazil Hold] failed closed at L%d: %s' % (RESTING_LEVEL, str(e)[:100]))
        info['line'] = 'The level rests at L%d.' % RESTING_LEVEL
        return out
