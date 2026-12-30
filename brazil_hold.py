"""
brazil_hold.py -- Asifah Analytics -- WHA backend
v1.0.0 -- 26 December 2026

BRAZIL'S LEVEL RULES (agreed Dec 26 2026)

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
  * Ordinary trade and health policy: anti-dumping duties, a ban for animal or plant
    disease, a stop at a few meat plants, a strike by workers, a court or Senate vote.
  * China's yearly beef quota. It is an old limit with a new number.
  * A measure aimed at a fourth country. The rule is about the US, China and Brazil
    pressing each other. A Brazilian limit on its own minerals counts with no target named.
  * Words. A politician who "attacks" the Supreme Court in a speech (in Portuguese,
    "ataca o STF") is in the press nearly every day. An attack needs a physical sign:
    an explosion, a bomb, shots, a break-in.
  * A US "deal strike", or a US official who rules force out.

  The headline decides, never the article text and never a social post. On any error
  the resting level holds. colombia_hold.py is the pattern. No fetch, no AI call.
  One Redis record: brazil:hold_state.

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

import re
from datetime import datetime, timedelta, timezone

import armed_groups as G
from haiti_hold import _day, _headline, _ts, fold

__version__ = '1.1.1'   # Dec 26 2026 (c): "announces" needs a rate or a date, "on the table" is a threat, one army unit counts like many, and a street or a district named after a building is not the building | 1.1.0 Dec 26 2026 (b): an attack needs a physical sign, a measure needs the US, China or Brazil on both sides, and ordinary trade or health policy no longer counts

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
_ACT = (r"(?:impose[sd]?|imposing|slap(?:s|ped)?|hit[s]? .{0,30} with|order(?:s|ed)|sign(?:s|ed)|rais(?:es|ed)|hike[sd]?|doubles?|doubled|dobra[m]?|dobrou|appl(?:ies|ied)|takes? effect|took effect|(?:comes?|came|enters?|entered) into (?:force|effect)|start(?:s|ed)?(?: on| today)?|"
        r"retaliate[sd]?|restrict(?:s|ed)|limit(?:s|ed)|ban(?:s|ned)|block(?:s|ed)|halt(?:s|ed)|suspend(?:s|ed) (?:imports|exports|licen[cs]es)|"
        r"impoe[m]?|impos|impuseram|aplica[m]?|aplicou|decreta|decretou|determina|determinou|assina|assinou|eleva|elevou|aumenta|aumentou|taxa|sobretaxa|entra[m]? em vigor|entrou em vigor|entraram em vigor|comeca[m]? a valer|passa[m]? a valer|retalia|retaliou|restringe|restringiu|limita|limitou|proibe|proibiu|bloqueia|bloqueou|suspende|suspendeu)")
_MEASURE = [_c(r"\b" + _ACT + r"\b.{0,70}\b" + _TARIFF + r"\b"), _c(r"\b" + _TARIFF + r"\b.{0,60}\b" + _ACT + r"\b"),
            _c(r"\b(?:brazil|brasil|lula|china|us|eua|trump)\b.{0,25}\b(?:restrict(?:s|ed)|limit(?:s|ed)|ban(?:s|ned)|block(?:s|ed)|halt(?:s|ed)|suspend(?:s|ed)|tax(?:es|ed)|restringe|restringiu|limita|limitou|proibe|proibiu|bloqueia|bloqueou|suspende|suspendeu|taxa|taxou)\b.{0,40}\b(?:exports?|imports?|minerals?|rare earths?|beef|soy\w*|exportac\w+|importac\w+|minerais|terras raras|carne|soja)\b"),
            _c(r"\b(?:trump|eua|estados unidos|china|brasil|lula|governo)\b.{0,12}\btax(?:a|am|ou|aram)\b(?! de\b).{0,40}\d ?%")]
# "Announces" is also the word for a proposal. It counts only with a rate or a start date beside it.
_ANNOUNCED = _c(r"\b(?:announce[sd]?|announcing|unveil(?:s|ed)?|anuncia(?:m|ram)?|anunciou|divulga(?:m|ram)?)\b.{0,80}\b" + _TARIFF + r"\b|\b" + _TARIFF + r"\b.{0,60}\b(?:announced|unveiled|anunciad[ao]s?)\b")
_FIXED = _c(r"\d ?%|\b\d+ (?:percent|per cent|por cento)\b|\b(?:takes?|took|taking|into) effect\b|\beffective\b|\bin force\b|\bem vigor\b|\ba valer\b|\ba partir d[eo]\b|\b(?:starting|starts|from|on|beginning|em|dia) (?:next )?(?:monday|tuesday|wednesday|thursday|friday|\d{1,2}\b|january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|aug|sept?|oct|nov|dec|janeiro|fevereiro|marco|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)")
_NOT_MEASURE = _c(r"\blast (?:year|month|summer|july)\b|\bano passado\b|\bmes passado\b|\bhurt\w*|\bsqueez\w*|\bprejudic\w*|\bafet\w*|\bimpact\w*|\bresponse\b|\brespon[sd]\w*|\bresposta\b|\baneel\b|\bconta de luz\b|\bluz\b|\bagua\b|\bpassagem\b|\bpedagio\b|\blift\w*|\bremov\w*|\bexempt\w*|\bcuts?\b|\bcut(?:ting)?\b|\breduc\w*|\blower\w*|\bscrap\w*|\brelief\b|\bends?\b|\brefund\w*|\bunder (?:a )?(?:us )?tariff|\bdespite\b|\btruce\b|\btregua\b|\bisen\w*|\bretira\w*|\breduz\w*|\bderruba\w*|\bexclu\w*|\bzera\w*|\btarifa zero\b|\bfare\b|\bsob tarifa\b|\bapesar\b"
                  r"|\bgroup\b|\bgrupo\b|\bsupreme court (?:strikes|rules)\b|\bselic\b|\bjuros\b|\binterest rate\b|\benergia\b|\bonibus\b|\bmetro\b|\bbusiness\b.{0,10}\brates?\b|\bprevious\w*|\bnext year\b|\bbig techs?\b|\bcota[s]? (?:raciais|de tela)\b|\bracial\b|\bmexic\w*|\bcanad\w*|\bindia\b|\bargentin\w*|\beuropean union\b|\buniao europeia\b")
_ON_BRAZIL = _c(r"\bbra[sz]il\w*|\bembraer\b|\blula\b")
_MINERAL = r"(?:minerals?|minerais|minerios? criticos?|rare earths?|terras raras|lithium|litio|niobium|niobio|graphite|grafite)"
# Brazil limits its own minerals: that is a move in this contest even when no buyer is named.
_OWN_MINERALS = _c(r"^(?:(?:governo|o|president|presidente) )*(?:brazil|brasil|lula)\b.{0,60}\b" + _MINERAL + r"\b")
_ROUTINE = _c(  # ordinary trade, health, labour and court news
    r"\banti-?dumping\b|\bcountervailing\b|\bsafeguards?\b|\bsalvaguardas?\b|\bavian\b|\bbird flu\b|\bgripe aviaria\b|\binfluenza\b|\bnewcastle\b|\bfoot-and-mouth\b|\baftosa\b|\bmad cow\b|\bvaca louca\b|\bbse\b|"
    r"\bsanitar\w*|\bphytosanitary\b|\bfitossanit\w*|\bdiseases?\b|\bdoencas?\b|\bpests?\b|\bpragas?\b|\bfung\w+|\bvirus\b|\bsalmonel\w*|\bcontamina\w*|\bresidues?\b|\bresiduos?\b|\bpesticid\w*|\bagrotoxic\w*|\bfood safety\b|\brecall\w*|\banvisa\b|"
    r"\bbeef quotas?\b|\bcotas? (?:de|para|da) (?:carne|importac\w*|20\d\d)\b|\bquotas? for 20\d\d\b|\bplants?\b|\bmeatpackers?\b|\bfrigorific\w*|\bunidades\b|\bgreve\w*|\bstrikes?\b|\bstoppage\b|\bparalisac\w*|\bcaminhoneir\w*|\btruckers?\b|\bauditores\b|\bprotest\w*|\broads?\b|\brodovi\w*|\bports?\b|\bportos?\b|\brains?\b|\bchuvas?\b|\bdrought\b|\bseca\b|"
    r"\bcourts?\b|\bjudges?\b|\bjustica\b|\btribuna\w*|\bjuiz\w*|\bstf\b|\bsenate\b|\bsenado\b|\bsenators?\b|\bsenadores\b|\bhouse (?:votes?|passes)\b|\bcamara\b|\bdeals?\b|\bagreements?\b|\bpacts?\b|\bacordos?\b|\bmemorand\w*")
_FOURTH = _c(  # a measure aimed at, or taken by, somebody else
    r"\b(?:vietnam\w*|vietna\w*|india|indian\w*|mexic\w*|canad\w*|argentin\w*|paragua\w*|urugua\w*|chile\w*|colombia\w*|colombian\w*|peru\w*|bolivia\w*|venezuel\w*|equador\w*|ecuador\w*|cuba\w*|japan\w*|japao|japones\w*|korea\w*|coreia\w*|corean\w*|taiwan\w*|"
    r"indonesia\w*|thai\w*|tailand\w*|malaysia\w*|malasia|philippin\w*|filipin\w*|russia\w*|russ[oa]s?|ukrain\w*|ucrania\w*|turk\w*|turqu\w*|iran\w*|ira|israel\w*|saudi\w*|saudit\w*|egypt\w*|egito|south africa\w*|africa do sul|nigeria\w*|"
    r"eu|ue|europe\w*|european union|uniao europeia|europeu\w*|europeia\w*|uk|british|reino unido|britanic\w*|german\w*|alema\w*|france|french|franca|frances\w*|spain|espanha|italy|italia\w*|ireland|irlanda|norw\w*|norueg\w*|australia\w*|new zealand|nova zelandia|pakistan\w*|paquist\w*|bangladesh\w*)\b")
_TWO_SIDES = _c(_USA + r"|" + _CHN)

# ── a US threat of force ──
_FORCE = r"(?:strikes?|airstrikes?|air strikes?|military (?:action|force|operations?|intervention|strikes?)|bomb(?:s|ing|ings)?|invad\w+|invasion|troops|ground operations?|use of force|atacar|bombarde\w+|bombardeios?|acao militar|acoes militares|forca militar|uso da forca|intervencao militar|operac(?:ao|oes) (?:militar\w*|terrestre\w*)|tropas|invasao)"
# These words are a threat by themselves. "Says" and "warns" are not: they need "could", "will" or "legitimate targets".
_THREAT = r"(?:threaten\w*|vows?|vowed|weighs?|weighing|considers?|considering|plans?|planning|prepares?|preparing|ready|may|might|could|will|would|orders?|ameaca\w*|avalia\w*|considera\w*|cogita\w*|planeja\w*|prepara\w*|promete\w*|pode\w*|vai|vao|autoriza\w*)"
_LEGIT = r"(?:legitimate targets?|fair game|alvos? legitimos?)"
_US_FIRST = r"^(?:(?:exclusive|breaking|urgente|exclusivo)[:,]? )?(?:(?:the|os|o|a|governo|government|president|presidente|vice|secretar\w+|general|gen\.?|almirante|admiral|senior|top|chefe|head|defen[sc]e|defesa|estado|state|guerra|war|of|do|da|dos|de) ){0,6}"
_US_THREAT = [_c(_US_FIRST + _USA + r"(?:'s)?(?:[\s,'-]+[\w'.-]+){0,6}?[\s,]+" + _THREAT + r"\b.{0,90}\b" + _FORCE + r"\b"), _c(_US_FIRST + _USA + r".{0,90}\b" + _LEGIT + r"\b"),
              _c(_US_FIRST + _USA + r".{0,60}\b" + _FORCE + r"\b.{0,50}\b(?:on the table|(?:is |are |remains? |still )(?:an option|possible)|possible$|sobre a mesa|na mesa|(?:e|sao|segue|continua) (?:uma opcao|possive(?:l|is)))\b")]
_NO_RULE_OUT = _c(r"\b(?:(?:does|do|did|will|would|has|have|is) not|(?:does|do|did|wo|would|has|have|is)n't|refus(?:es?|ed|ing) to|declin(?:es?|ed|ing) to|not|without) rul(?:e|es|ed|ing) out\b|\bnao (?:descarta\w*|exclu[ií]\w*)\b")
_NO_FORCE = _c(r"\boff the table\b|\bfora de questao\b|\bnot on the table\b|\bno (?:plans?|intention|need|talk|us troops|strikes?|military)\b|\bnot (?:planning|considering|going|preparing|weighing|seeking|plan|consider|intend|strike|attack|bomb|invade|send|use)\b|\b(?:wo|does|do|is|are|would)n't\b|\brul(?:e|es|ed|ing) out\b|\bagainst (?:us )?(?:strikes?|military|force)\b|\boppos\w*|\breject\w*|"
              r"\bnao (?:planeja\w*|pretende\w*|vai|vao|ha|considera\w*|avalia\w*|cogita\w*|quer|atacar\w*|fara|usara)\b|\bsem (?:planos?|intencao)\b|\brejeita\w*|\bcontra (?:acao|intervencao)\b")
_NOT_FORCE = _c(r"\bstrik\w+ (?:a |an |the |new |trade |mineral |rare |historic |major |big |critical |earths? |minerals? ){0,4}(?:deals?|pacts?|agreements?|accords?|bargains?|compromise|partnerships?|balance|tone|chord)\b|\bjoint\w*|\bconjunt\w*|\bexercis\w*|\bexercicios?\b|\bdrills?\b|\btrain\w*|\btreina\w*|\bwith brazil\w*|\bcom o brasil\b|\bto help\b|\bajudar\b|\btravel\w*|\btourists?\b|\bturistas?\b|\bworld cup\b|\bcopa\b|\bnas redes\b")
_BR_SPEAKS = _c(r"^(?:brazil(?:ian)?|brasil|lula|itamaraty|governo lula|governo brasileiro|mauro vieira|vieira|audo faleiro|faleiro|amorim|celso amorim|foreign minister|chanceler)\b")
_BR_PLACE = _c(r"\b(?:brazil\w*|brasil\w*|pcc|comando vermelho|rio de janeiro|sao paulo)\b")

# ── a plot or an attack against the state ──
_FED = (r"(?:congress|congresso|senate|senado|supreme court|supremo|stf|planalto|presidential palace|president|presidente|inauguration|posse|lula|alckmin|alexandre de moraes|moraes|ministr[oa]s? d[oe] (?:stf|supremo|governo|estado)|justices?|federal buildings?|predios? (?:publicos?|federais?|federal)|esplanada|tres poderes|government|governo)")
# "Brasilia" and "capital" are also a city with ordinary crime: they count only as the target of an attack.
_CITY = _c(r"\b(?:attack\w*|bomb\w*|explos\w*|ataques?|atentados?)\W+(?:\w+\W+){0,2}?(?:capital|brasilia)\b")
_STOPS = r"(?:police|authorities|agents|policia|pf|pcdf|operac(?:ao|oes)|operation|arrest\w*|raid(?:s|ed)?|foil\w*|thwart\w*|stop(?:s|ped)?|target(?:s|ed)?|dismantl\w*|detain\w*|pres[oa]s?|prende\w*|mira|desarticula\w*|impede\w*|investiga\w*|frustra\w*|apreende\w*)"
_PLOT = r"(?:plot(?:s|ted|ting)?|plan(?:s|ned|ning)?|plan[eo]s?|planej\w+|prepar\w+|tram\w+|conspir\w+|network suspected)"
_VIOLENT = r"(?:attack\w*|bomb\w*|explosive\w*|kill\w*|assassinat\w*|violent|violence|ataques?|atentados?|explosiv\w*|matar|assassin\w*|morte de|armas)"
_AT_STATE = _c(r"\b(?:" + _PLOT[3:-1] + r"|" + _VIOLENT[3:-1] + r")\b.{0,60}\b" + _FED + r"\b|\b(?:lula|moraes|alckmin)(?:'s)? (?:assassination|murder|death|inauguration)\b")
_NOT_AIMED = _c(r"\bplan(?:o)? (?:nacional|national|de (?:seguranca|combate|governo|acao|enfrentamento|metas|saude))\b|\b(?:plan|plano) (?:to|para) (?:fight|combat|curb|tackle|combater|enfrentar|reduzir)\b|\bpacote\b|\bschools?\b|\bescolas?\b|\bcreches?\b|\bchurch\w*|\bigrejas?\b|\bsynagogue\w*|\bsinagogas?\b|\bmosque\w*|\bmesquitas?\b|\bshopping\b|\bex-?(?:mulher|marido|namorad\w+|wife|girlfriend)\b|"
                r"^(?:presidente |president |governo |ministro )?(?:lula|alckmin|moraes)\b[\w' ]{0,20}?\b(?:diz|disse|says?|said|critica\w*|defende\w*|sanciona\w*|anuncia\w*|lanca\w*|promete\w*|cobra\w*|pede\w*|signs?|launches|announces|vows?|condena\w*|condemns?)\b")
_NOT_PLOT = _c(r"\bbolsonaro\b|\bcoup plot\b|\btrama golpista\b|\bgolpistas?\b|\b8 de janeiro\b|\b8/1\b|\bjan(?:uary)?\.? 8\b|\bconvict\w*|\bconden\w*|\bsentenc\w*|\btrial\b|\bjulgament\w*|\bpunhal\b|\bbraga netto\b|\b(?:19\d\d|20[01]\d|202[0-5])\b|\bfilm\w*|\bserie\b|\bnovela\b|\bpcc planej\w*|\bmoro\b|\bfour years ago\b|\bquatro anos\b")
_BUILDING = (r"(?:congress|congresso(?: nacional)?|senate|senado|camara dos deputados|chamber of deputies|supreme court|supremo(?: tribunal federal)?|stf|presidential palace|palacio (?:do planalto|da alvorada)|planalto|esplanada(?: dos ministerios)?|(?:praca dos )?tres poderes|"
             r"federal (?:buildings?|police headquarters)|government buildings?|sede (?:do governo|da policia federal|do stf|do supremo)|ministerio (?:da|do|das|dos) \w+)")
_BLAST = r"(?:explosions?|explosao|explosoes|(?:car |suicide )?bomb(?:ing)?s? (?:attacks?|blasts?|explodes?|goes off|hits?)|bombings?|bombas? (?:explode\w*|atinge\w*)|carro-?bomba|shots? (?:are |were )?fired|gunfire|gunm[ae]n|shooting|tiros|disparos|tiroteio|molotov\w*|coquete(?:l|is) molotov|granadas?|grenades?)"
_BREAK_IN = r"(?:storm(?:s|ed|ing)?|invade[ds]?|invading|break(?:s|ing)? into|broke into|breach(?:es|ed)?|ransack\w*|occup(?:y|ies|ied)|set fire to|torch(?:es|ed)?|invad(?:e|em|iu|iram|ido|ida)|depreda\w*|ateia\w* fogo|ateou fogo|atearam fogo|incendeia\w*|incendiaram|vandaliza\w*)"
_ATTACK = r"(?:attack(?:s|ed|ing)?|assault(?:s|ed)?|ataca(?:m|do|da|ndo|ram)?|atacou|ataques?|atentados?)"
# "Ataca" and "attack" are the daily words for criticism. They count only with a physical sign in the same headline.
_PHYSICAL = _c(r"\bexplosiv\w*|\bexplos(?:ao|oes|ions?)\b|\bbombs?\b|\bbombas?\b|\bbomb(?:ed|ing|ings)\b|\btiros?\b|\bdisparos?\b|\bshots?\b|\bshooting\b|\bgunfire\b|\bgunm[ae]n\b|\barmad[oa]s?\b|\barmed\b|\binvad(?:e|em|iu|iram|ed)\b|\bstorm(?:s|ed)\b|\bfogo\b|\bincendi\w*|\barson\b|\bmolotov\w*|\bferid[oa]s?\b|\binjur(?:ed|es|ies)\b|\bwounded\b|\besfaque\w*|\bstabb\w*|\bfacadas?\b|\bdepreda\w*|\bdrones?\b")
_NEAR = r"\b.{0,45}\b"
_STORM = [_c(r"\b(?:" + _BLAST + "|" + _BREAK_IN + r")" + _NEAR + _BUILDING + r"\b"), _c(r"\b" + _BUILDING + _NEAR + r"(?:" + _BLAST + r"|storm(?:ed|ing)|invad(?:ed|ido|ida)|breached|ransacked|depredad[oa]|sob ataque|under attack|evacuad[oa] apos (?:explos\w*|tiros|bomba))\b"),
          _c(r"\b(?:gunm[ae]n|assassination attempts? (?:on|against)|shots? fired at|stab(?:s|bed)|esfaque\w*|tentativa de (?:assassinato|assassinar|matar)|atentado (?:contra|a|ao)|tiros contra|disparos contra|attempt on the life of)\b.{0,30}\b(?:president lula|presidente lula|lula|alckmin|alexandre de moraes|moraes|ministro do (?:stf|supremo))\b"),
          _c(r"\b(?:presidente? )?(?:lula|alckmin|moraes)\b.{0,20}\b(?:is |was |e |foi )?(?:shot(?! down)|stabbed|(?:wounded|injured) in (?:an? )?(?:attack|shooting)|esfaquead\w+|balead\w+|ferid\w+ (?:em|a) (?:ataque|atentado|tiros?|bala))\b")]
_ATTACKED = [_c(r"\b" + _ATTACK + _NEAR + r"(?:" + _BUILDING + r"|president lula|presidente lula)\b"), _c(r"\b" + _BUILDING + r"\b.{0,20}\b(?:is |was |e |foi )?(?:attacked|atacad[oa]|alvo de (?:ataque|atentado))\b")]
_NOT_STORM = _c(r"\bverbal\w*|\bcritic\w*|\btweet\w*|\bdiscurso\b|\bspeech\b|\bsays?\b|\bdiz\b|\bdizem\b|\bgastos?\b|\beconomia\b|\bcyber\w*|\bciber\w*|\bhack\w*|\bsistemas?\b|\bsites?\b|\bsimula\w*|\btreina\w*|\bdrill\b|\bdeputad\w*|\bsenador\w*|\boposicao\b|\bopposition\b|\bnas redes\b|\bredes sociais\b|\bpodcast\b|\bentrevista\b|"
                r"\bexplos(?:ao|oes) (?:de|do|da|nos|dos) (?!bombas?\b|artefatos?\b|explosiv\w*|granadas?\b|fogos\b|carros?\b)\w+|\bexplosions? (?:in|of) (?:spending|costs?|cases|debt|demand|lawsuits)\b|\btiros? no pe\b|\btiros? de (?:misericordia|largada)\b|\bstorm(?:s|ed)? out\b|\bdemocracia\b|\bdemocracy\b|\bestado de direito\b|\brains?\b|\bchuvas?\b|\btempestad\w*|\bflood\w*|\bweather\b|\bfilm\w*|"
                r"\bstf (?:invade|occup)\w*|\bcompetenc\w*|\bprerrogativ\w*|\bpoderes do\b|\bterras?\b|\bocupac\w*|\bfavelas?\b|\bjulga\w*|\brules?\b|\bruling\b|\bdecide\w*|\bdecis\w+|\bvota\w*|\banulou\b|\bmantem\b|\bsupremo (?:mantem|solta|condena|decide|libera)\b")
# Streets, districts and shops carry these names too: Planalto Paulista, Rua do Senado, Alvorada in the south.
_NAMESAKE = _c(r"\bplanalto (?:paulista|central|norte|sul|catarinense|gaucho|medio|serrano|verde|d[aeo]s? \w+)\b|\b(?:rua|ruas|avenida|av\.?|alameda|travessa|bairro|distrito|vila|jardim|parque|conjunto|morro|comunidade|estacao|metro|shopping|hotel|clube|edificio|condominio|supermercado|bar|posto)(?: d[aeo]s?)? (?:planalto|senado|congresso|supremo|esplanada|alvorada|tres poderes)\b")
_ELSE_STATE = _c(r"\b(?:us|u\.s\.|american|peru\w*|paragua\w*|argentin\w*|bolivia\w*|colombia\w*|venezuel\w*|ecuador\w*|equador\w*|mexic\w*|nepal\w*|kenya\w*|quenia\w*|georgia\w*|iraq\w*|iraque\w*|sri lanka|bangladesh\w*|serbia\w*|servia|honduras|guatemal\w*|haiti\w*|capitol|capitolio)\b")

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
_SOIL = _c(r"\b(?:in|inside|on|within|no|em|dentro do|sobre o|contra o)(?: the| territorio| soil| solo| interior do)?[\s,]+(?:northern |western |southern )?(?:brazil\w*|brasil\w*|rio de janeiro|sao paulo|amazon\w*|amazonas|roraima|acre|foz do iguacu)\b|\b(?:bombs|bombed|bombing of|bombardeia\w*|bombardeou|invades|invaded|airstrikes? (?:on|hit)|strikes on)(?: o| the| northern| western| southern)? (?:brazil|brasil)\b|\bbrazilian (?:soil|territory)\b|\b(?:solo|territorio) brasileiro\b|\b(?:pcc|comando vermelho)\b.{0,30}\b(?:camps?|bases?|leaders?|targets?|lideres?|alvos?)\b")
# A bare "strike", "raid" or "ataca" is also a deal, a labour strike or a speech. It needs a military sign,
# and "ataca" needs a target right after it.
_ARMS = _c(r"\b(?:air|drone|missile|military)[ -]?strikes?\b|\bairstrikes?\b|\bbomb\w*|\bmissil\w*|\bmissiles?\b|\bdrones?\b|\bcamps?\b|\bbases?\b|\bacampament\w*|\bhideouts?\b|\bstrongholds?\b|\btargets?\b|\balvos?\b|\bkill\w*|\bdead\b|\bmat(?:a|am|ou|aram)\b|\bmort[oe]s?\b|\btroops\b|\bforces\b|\bcommandos?\b|\btropas\b|\bforcas\b|\bpentagon\w*|\bsouthcom\b|\bterritor\w+|\bsoil\b|\bsolo\b|\bpcc\b|\bcomando vermelho\b|\bcartels?\b|\bgangs?\b|\bfacc(?:ao|oes)\b|\btraficantes\b")
_BARE_ATACA = _c(r"\bataca\w*|\batacou\b")
_ATACA_WHAT = _c(r"\b(?:ataca(?:m|ram)?|atacou) (?:(?:o|a|os|as|uma?|alvos?|base|bases|acampamentos?|posicoes|lideres|chefes|membros|do|da|de|dos|das) ){0,4}(?:alvos?|bases?|acampamentos?|pcc|comando vermelho|cv|faccoes|faccao|traficantes|carte(?:l|is)|narco\w*|territorio)\b")
_NOT_HIT = _c(r"\bstr(?:ikes?|uck|iking) (?:a |an |the |new |trade |mineral |rare |historic |major |big |critical |earths? |minerals? |energy |defen[sc]e ){0,4}(?:deals?|pacts?|agreements?|accords?|bargains?|compromise|partnerships?|truce|balance|tone|chord|gold|oil)\b|\bstrikes? (?:down|out|off|at)\b|\bdeals?\b|\bagreements?\b|\bpacts?\b|\bacordos?\b|"
              r"\bsanction\w*|\bsanc(?:ao|oes)\b|\btreasury\b|\btesouro\b|\bvis(?:a|as|tos?)\b|\bfinanc\w*|\bassets\b|\bindict\w*|\bextradi\w*|\bcourts?\b|\blawsuits?\b|\bembass\w*|\bconsul\w*|\bembaixad\w*|\btourists?\b|\bturistas?\b|\bcitizens?\b|\bcidada\w*|\bmissionar\w*|\bstudents?\b|\binfluenc\w*|\bwanted\b|\bfugitiv\w*|\bforagid\w*|\bweapons\b|\brifles?\b|\bfuzis\b|"
              r"\bamerican (?:man|woman|killed|dies|shot|couple)\b|\bearthquakes?\b|\blightning\b|\bstorm\w*|\btornado\w*|\bcivil police\b|\bpolicia (?:civil|militar|federal)\b|\bbrazilian police\b|\bno (?:us|american) strikes?\b|\bsem ataque\b|\bnot\b|\bnao\b")
_ELSEWHERE = _c(r"\bboats?\b|\bvessels?\b|\bships?\b|\bembarca\w+|\bbarcos?\b|\blanchas?\b|\bnavios?\b|\bat sea\b|\bcaribbean\b|\bcaribe\b|\bpacific\w*|\bvenez\w+|\bcolombia\w*|\becuador\w*|\bequador\w*|\bmexic\w+|\biran\w*|\bcuba\w*|\bparagua\w+|\bbolivia\w*|\btariff\w*|\btarifa\w*|\bstrikes? (?:a |down |back|trade )|\bworkers?\b|\bunion\b|\bgreve\b|\bverbal\w*|\bcritic\w*|\bnas redes\b|\bpix\b")
_YES = _c(r"\bwith (?:brazil(?:'s|ian)?|lula(?:'s)?|brasilia(?:'s)?)(?: government(?:'s)?)? (?:approval|consent|permission|blessing|help)\b|\bjoint(?:ly)?\b|\bat brazil(?:'s|ian)? request\b|\bconjunt\w+|\bcom (?:a )?(?:autorizacao|aprovacao|permissao|aval)\b|\ba pedido do (?:governo|brasil)\b|\b(?:brazil|brasil|lula|governo) (?:approve[sd]|authori[sz]e[sd]|autoriz\w+|aprov\w+)\b")

# ── the army against the government ──
_ARMY = r"(?:army|military|armed forces|troops|soldiers|generals?|tanks?|exercito|militares|forcas armadas|tropas|generais|tanques|quartel\w*)"
_POWER = r"(?:power|poder|governo|government|country|pais|presidency|presidencia|president|presidente|lula|congress|congresso|senado|supreme court|supremo|stf|planalto|presidential palace|palacio|capital|brasilia|esplanada)"
# "Presidente de garimpo" is not the president.
_POWER = _POWER.replace("president|presidente", r"presidente?(?! (?:d[aeo]s?|of) (?!republica|brasil|brazil|the republic))")
_ART = r"(?:[\s,]+(?:of|over|the|o|a|do|da|de|elected|brazil's|brazilian|in|em|no)){0,4}[\s,]+"
# The army must move against the government itself. Troops who take over an airport or a favela do their job.
_COUP = [_c(r"\b" + _ARMY + r"\b(?:[\s,]+[\w'.-]+){0,3}?[\s,]+(?:seiz(?:e|es|ed)|tak(?:e|es) (?:over|control|power)?|took (?:over|control|power)?|oust(?:s|ed)?|topple[sd]?|depos(?:e|es|ed)|overthr(?:ow|ows|ew)|arrest(?:s|ed)?|detain(?:s|ed)?|toma(?:m|ram)?|tomou|assumem|assumiram|depoe[m]?|depos|depuseram|derruba(?:m|ram)?|derrubou|prende(?:m|ram)?|prendeu)" + _ART + _POWER + r"\b"),
         _c(r"\b" + _ARMY + r"\b(?:[\s,]+[\w'.-]+){0,3}?[\s,]+(?:tak(?:e|es)|took|seiz(?:e|es|ed)|toma(?:m|ram)?|tomou)[\s,]+(?:o )?(?:power|poder)\b"),
         _c(r"\b" + _ARMY + r"\b(?:[\s,]+[\w'.-]+){0,3}?[\s,]+(?:surround(?:s|ed)?|encircle[sd]?|storm(?:s|ed)?|cerca(?! de\b)|cercam|cercou|cercaram|invade[m]?|invadiu|invadiram|ocupa(?:m|ram)?|ocupou)" + _ART + _POWER + r"\b"),
         _c(r"\b" + _ARMY + r"\b(?:[\s,]+[\w'.-]+){0,3}?[\s,]+(?:mutin(?:y|ies|ied)|rebel(?:s|led)?|refuse[sd]? (?:to obey|orders)|se rebela(?:m|ram)?|se rebelou|se amotina|se amotinou|se amotinam|se amotinaram|desobedece[m]?|rompem com)\b"),
         _c(r"\b" + _ARMY + r"\b.{0,25}\b(?:stages?|staged|launch(?:es|ed)?|mounts?|dao|deram|da|deu|lancam|lancaram)[\s,]+(?:an? |um )?(?:military )?(?:coup|golpe (?:de estado|militar))\b"),
         _c(r"\b(?:military coup|coup d'?etat|golpe (?:militar|de estado)|army mutiny|motim (?:militar|no exercito))\b.{0,20}\b(?:under ?way|em curso|em andamento|topples?|ousts?|derruba|depoe)\b")]
_GUARD = _c(r"\bsecurity\b|\bseguranca\b|\bposse\b|\binauguration\b|\bparade\b|\bdesfile\b|\bensaio\b|\brehears\w*|\bceremon\w*|\bcerimon\w*|\bsummit\b|\bcupula\b|\bexercis\w*|\bexercicios?\b|\bdrills?\b|\btrein\w*|\bprotect\w*|\bproteg\w*|\breforc\w*|\bpatrol\w*|\bpatrulh\w*|\bairports?\b|\baeroportos?\b|\bmeeting\b|\breuniao\b|\bvisit\w*|\bministry\b|\bministerio\b|\bcommand of\b|\bcomando d[oae]\b|\bfals[oa]s?\b|\bpix\b|\bidos[oa]s?\b|\bhelp\w*|\bajuda\w*|\baid\b|\brelief\b")
_NOT_COUP = _c(r"\bbolsonaro\b|\btrama\b|\bplot\b|\btrial\b|\bjulgament\w*|\bconden\w*|\bconvict\w*|\bsentenc\w*|\bstf\b|\bsupreme court\b|\b8 de janeiro\b|\bjan(?:uary)?\.? 8\b|\bpen(?:a|as)\b|\bdosimetria\b|\bamnesty\b|\banistia\b|\bdictatorship\b|\bditadura\b|\bregime\b|\bfavelas?\b|\bgangs?\b|\bfaccao\b|\bfaccoes\b|\btraficant\w*|\bcocaine\b|\bdrugs?\b|\bgarimp\w*|\bmin(?:ers|ing)\b"
               r"|\bbolivia\w*|\bvenezuela\w*|\bmali\b|\bniger\b|\bguinea\b|\bguine\b|\bperu\w*|\bcolombia\w*|\bmyanmar\b|\bincendio\w*|\bflood\w*|\benchente\w*")

# ── the tariffs end ──
_RELIEF = [_c(r"\b(?:lift|remove|end|scrap|drop|cancel)(?:s|ed|ped)?\b.{0,30}\b(?:all |the |extra |additional |punitive )*tariffs\b.{0,30}\bbrazil\w*"), _c(r"\b(?:retira|retiram|derruba|derrubam|suspende|encerra|elimina|revoga)\w*\b.{0,30}\b(?:tarifaco|tarifas|sobretaxas?)\b.{0,40}\b(?:brasil\w*)"),
           _c(r"\b(?:brazil and (?:the )?(?:us|united states)|(?:us|united states) and brazil|brasil e (?:eua|estados unidos)|(?:eua|estados unidos) e brasil)\b.{0,30}\b(?:sign(?:s|ed)?|assinam|assinaram|fecham|fecharam)\b.{0,30}\b(?:trade (?:deal|agreement|pact)|acordo (?:comercial|de comercio|tarifario))\b")]
_PART = _c(r"\bsome\b|\bpartial\w*|\bcoffee\b|\bbeef\b|\bsugar\b|\baircraft\b|\balguns\b|\bparte\b|\bparcial\w*|\bcafe\b|\bcarne\b|\bacucar\b|\bavioes\b|\bframework\b|\bbills?\b|\bvot\w*|\bsenat\w*|\bsenad\w*|\bcourts?\b|\bjudges?\b|\bpush\w*|\burge\w*|\bcomo\b|\bhow\b|\bcalls?\b|\bask\w*|\bpede\w*|\bwill\b|\bvai\b")


def measure(title):
    """A new tariff or export limit that is in force or has a date, set by the US, China or Brazil on one of the others."""
    t = fold(title)
    if not _ON_BRAZIL.search(t) or _HEDGE.search(t) or _DENY.search(t) or _NOT_MEASURE.search(t) or _ROUTINE.search(t) or _FOURTH.search(t):
        return False
    return bool(_TWO_SIDES.search(t) or _OWN_MINERALS.search(t)) and (any(rx.search(t) for rx in _MEASURE) or bool(_ANNOUNCED.search(t) and _FIXED.search(t)))


def us_threat(title):
    """A US official says that force inside Brazil is an option."""
    t = _NO_RULE_OUT.sub(' may ', re.sub(r'\bnot off the table\b', 'on the table', fold(title)))      # "does not rule out" is a threat, "rules out" is the opposite
    if not _BR_PLACE.search(t) or not any(rx.search(t) for rx in _US_THREAT):
        return False
    return not (_DENY.search(t) or _NO_FORCE.search(t) or _NOT_FORCE.search(t) or _BR_SPEAKS.search(t) or _ELSEWHERE.search(t) or '?' in t)


def plot(title):
    """Police stop an armed plot against the federal government or its leaders."""
    t = fold(title)
    if _NOT_PLOT.search(t) or _NOT_AIMED.search(t) or not (_AT_STATE.search(t) or _CITY.search(t)):
        return False
    return bool(re.search(r"\b" + _STOPS + r"\b", t) and re.search(r"\b" + _PLOT + r"\b", t) and re.search(r"\b" + _VIOLENT + r"\b", t))


# Words that call for, praise or threaten an attack are not one: "PF prende advogado por incitar atentado contra Lula"
# is an arrest for incitement (Dec 30 2026).
_INCITED = _c(r"\bincit\w*\s+(?:a\s+|an\s+|o\s+|ao\s+)?(?:atentado|ataque|attacks?|invas\w*|invad\w*|violen\w*|golpe)|"
              r"\bameac\w*\s+(?:de\s+)?(?:invadir|atacar|matar|explodir|morte|atentado|ataque|bomba)|\bthreat(?:en|ens|ened|ening)\s+to\s+(?:attack|storm|invade|bomb|kill|blow up)|"
              r"\bcall(?:s|ed|ing)?\s+for\s+(?:an?\s+)?(?:attack|storming|invasion|violence)|\bpedi(?:a|u|ndo|r)\s+(?:a\s+)?(?:morte|atentado|ataque|invasao)|"
              r"\bapologia\s+(?:a|ao)\s+(?:atentado|ataque|golpe)|\bincentiv\w*\s+(?:a\s+|o\s+)?(?:ataque|atentado|invasao)|\burg(?:es|ed|ing)\s+(?:supporters\s+)?to\s+(?:attack|storm|invade)")


# Judge the clause that holds the act: "Manifestantes invadem STF e ameacam ministros" is a storming, and a threat in
# another clause does not cancel it (Dec 30 2026).
_CLAUSE = re.compile(r"\s*[,;:|]\s*|\s+(?:e|and|after|apos|depois de|as|while|enquanto|amid|em meio a)\s+")
# Bolsonaro's name alone marks the coup-plot trial; a mob of his supporters storming a building is still a storming.
_NOT_PLOT_STORM = _c(_NOT_PLOT.pattern.replace(r"\bbolsonaro\b|", "", 1))


def storm(title):
    """A physical attack on a federal building or on a national leader. Words about them are not one."""
    t = fold(title)
    if _NOT_STORM.search(t) or _NOT_PLOT_STORM.search(t) or _DENY.search(t) or _ELSE_STATE.search(t) or _NAMESAKE.search(t):
        return False
    if not (_HERE.search(t) or re.search(r"\b(?:stf|supremo|congresso nacional|camara dos deputados|palacio da alvorada|esplanada dos ministerios|tres poderes|moraes|alckmin|bolsonar\w*|lula)\b", t)):
        return False                                 # a congress or a senate with no country named
    for c in _CLAUSE.split(t):
        if not c or _INCITED.search(c) or _HEDGE.search(c) or re.search(r"\b" + _PLOT + r"\b", c):
            continue
        if any(rx.search(c) for rx in _STORM) or (_PHYSICAL.search(c) and any(rx.search(c) for rx in _ATTACKED)):
            return True
    return False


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
    if _HEDGE.search(t) or _DENY.search(t) or _ELSEWHERE.search(t) or _NOT_HIT.search(t) or not _SOIL.search(t) or not any(rx.search(t) for rx in _US_HIT):
        return None
    if not _ARMS.search(t) or (_BARE_ATACA.search(t) and not _ATACA_WHAT.search(t)):
        return None
    return 'approved' if _YES.search(t) else 'against'


def army(title):
    """The army, or part of it, moves against the elected government."""
    t = fold(title)
    return bool(_HERE.search(t) and any(rx.search(t) for rx in _COUP)) and not (_HEDGE.search(t) or _DENY.search(t) or _NOT_COUP.search(t) or _GUARD.search(t))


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
