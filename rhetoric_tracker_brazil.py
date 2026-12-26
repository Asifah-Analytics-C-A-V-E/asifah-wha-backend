"""
rhetoric_tracker_brazil.py -- Asifah Analytics -- WHA backend
v1.0.0 -- built Dec 26 2026 (shared engine: wha_rhetoric_engine.py 1.5.0)

THE SO WHAT (why Brazil matters)
  Local:    US tariffs of up to 37.5% hit some factories and farms, while China buys
            most of the soy. The two powers both want Brazil's minerals.
  Regional: Brazil is the largest country in Latin America. It stayed out of the US
            security group for the Americas.
  Global:   It feeds China and it holds the second-largest known reserves of rare
            earths. What it sells, and to whom, changes prices far away.
  Unasked question: if Brazil limits minerals to the US, does China gain a supplier,
            or does Brazil gain a price?

THE LEVEL
  Brazil rests at L2 (a proposal, Dec 26 2026). brazil_hold.py keeps it there and
  states what moves it to L3, L4 or L1. The hold also gives the highest level of the
  week, so a trigger in this file can show on the page but cannot lift the level.

LANGUAGES: Portuguese and English. Articles stay in their original language.

Honesty rules
  * A proposed tariff is a proposal. Only a tariff in force, or with a date, is an act.
  * One gang that kills another is crime, not a change in Brazil's posture.
  * The US list of terrorist groups is a US decision. Brazil did not make one.
  * What police say about a plot is a claim until a court rules on it.
  * Asifah does not make its own predictions. This tracker reads what open sources
    report, to help inform geopolitical analysts.

Facts as of Dec 26 2026 (re-verify ~Feb 9 2027). Sources: White & Case and Agencia
Brasil on the July tariffs; USTR (Nov 25 2026) on the aircraft and sugar proposal;
CNN Brasil (Dec 16 2026) on retaliation; Agencia Brasil (Dec 23 2026) on the
ambassadors; Secex (Dec 4 2026) on trade; USGS on reserves; Brazilian Forum on Public
Safety (Jul 2026) on violent deaths; AP, Reuters, Folha and UOL (Dec 23 2026) on the
police operation in Brasilia.

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

import re

import armed_groups as G
import brazil_hold as H
from wha_rhetoric_engine import CountryRhetoricTracker
from wha_ripples import RIPPLES, UNASKED

VERSION = '1.0.1'


def _p(*patterns):
    """Patterns for folded text: lower case, no accents."""
    return [re.compile(p) for p in patterns]


_US = r"(?:\bus\b|\bu\.s\.|\bunited states\b|\bwashington\b|\btrump\b|\brubio\b|\bhegseth\b|\bgreer\b|\bustr\b|\beua\b|\bestados unidos\b|\bamerican[oa]s?\b|\bnorte-american[oa]s?\b)"
_BR = r"(?:\bbra[sz]il\w*|\blula\b|\bplanalto\b|\bitamaraty\b)"
_TARIFF = r"(?:\btariffs?\b|\bdut(?:y|ies)\b|\bsurcharges?\b|\btarifas?\b|\btarifaco\b|\bsobretaxas?\b|\btaxacao\b)"
# A year-end list of old stories is not this week's news.
_YEAR_END = r"\bmais lidas? (?:de|do|em)\b|\bretrospectiva\b|\byear in review\b|\bmost read of\b"
_BR_ACTS = re.compile(r"\b(?:brazil|brasil|lula|governo)\b.{0,25}\b(?:retaliat\w*|retalia\w*|restrict\w*|restring\w*|limit\w*|ban(?:s|ned)|proib\w*|block\w*|bloque\w*|halt\w*|suspend\w*|tax(?:es|ed|a|ou)|impos\w*|impoe)\b")
_BY_CHINA = re.compile(H._CHN)


def _side(text):
    """Who set the measure: 'brazil', 'china' or 'us'. The country that acts is named with the verb."""
    t = H.fold(text)
    if _BR_ACTS.search(t):
        return 'brazil'
    return 'china' if _BY_CHINA.search(t) else 'us'


def _measure_by(side):
    return G.Any(lambda t: H.measure(t) and _side(t) == side)


_US_GATE = ['united states', 'estados unidos', 'eua', 'u.s.', 'us', 'washington', 'trump', 'rubio', 'hegseth', 'white house', 'casa branca', 'ustr', 'greer', 'american', 'americans',
            'americano', 'americana', 'americanos', 'americanas', 'norte-americano', 'norte-americana', 'norte-americanos', 'pentagon', 'pentagono', 'state department', 'departamento de estado']

ACTORS = {
    'us_brazil': {
        'name': 'The US Trade Fight', 'flag': '🇺🇸', 'icon': '🦅', 'vector': 'us_trade',
        'role': 'Extra US tariffs of 25% and 12.5% have been in force since July 2026. Where both apply, the total is 37.5%. A new proposal covers aircraft and sugar.',
        'baseline': 14,
        'keywords': ['tarifa', 'tarifas', 'tarifaco', 'sobretaxa', 'sobretaxas', 'tariff', 'tariffs', 'duty', 'duties', 'section 301', 'secao 301', 'ustr', 'greer', 'trade talks', 'embaixador', 'ambassador',
                     'rubio', 'trump', 'casa branca', 'white house', 'estados unidos', 'eua', 'united states', 'washington'],
        'requires_home': True, 'requires_any': _US_GATE,
        'tripwires': [
            ('us_measure', 3, [_measure_by('us')]),
            ('tariff_proposal', 2, _p(
                r"\b(?:propos\w+|propoe\w*|proposta|plan(?:s|ned)?|weigh\w*|consider\w*|threat\w*|ameac\w*|avalia\w*|estuda\w*|hearing|audiencia)\b.{0,70}" + _TARIFF,
                _TARIFF + r".{0,60}\b(?:proposals?|proposta|hearing|audiencia|threat\w*|ameac\w*|under review|em analise)\b")),
            ('us_visa_or_sanction', 2, _p(
                _US + r".{0,50}\b(?:sanctions?|sanction(?:s|ed)|revokes?|revoked|magnitsky|sancoes|sancao|sanciona\w*|revoga\w*|cassa\w*)\b.{0,50}\b(?:brazil\w*|brasil\w*|judges?|justices?|juiz\w*|ministros?|moraes|visas?|vistos?|officials?|autoridades)\b")),
            ('ties_repaired', 1, _p(
                r"\b(?:agrement|ambassadors?|embaixador\w*)\b.{0,70}\b(?:accept\w*|agree\w*|approv\w*|restor\w*|return\w*|aceit\w*|aprov\w*|aval|concede\w*|restabelec\w*|retom\w*)\b",
                r"\b(?:accept\w*|agree\w*|approv\w*|restor\w*|aceit\w*|aprov\w*|concede\w*|restabelec\w*)\b.{0,50}\b(?:ambassadors?|embaixador\w*|agrement)\b",
                r"\b(?:resume|restart|reopen|retomam?|reabrem?)\b.{0,40}\b(?:trade talks|negotiations|negociac\w+|dialogo)\b")),
            ('tariffs_end', 1, [G.Any(H.relief)]),
        ],
    },
    'brazil_state': {
        'name': 'Brazil\'s Answer', 'flag': '🇧🇷', 'icon': '🏛️', 'vector': 'us_trade',
        'role': 'President Lula starts his fourth term on January 5, 2027. A government group studies how to answer the US tariffs under the Reciprocity Law of 2025.',
        'baseline': 16,
        # A story about the president alone is not an answer to the tariffs.
        'requires_any': _US_GATE + ['tariff', 'tariffs', 'tarifa', 'tarifas', 'tarifaco', 'sobretaxa', 'sobretaxas', 'reciprocidade', 'reciprocity', 'retaliacao', 'retaliation', 'gecex', 'camex',
                                    'trade', 'comercio', 'comercial', 'exports', 'exportacoes', 'exportacao', 'minerals', 'minerais', 'terras raras', 'rare earths', 'brics', 'mercosul', 'mercosur', 'itamaraty',
                                    'foreign minister', 'chanceler', 'ministro das relacoes exteriores'],
        'keywords': ['lula', 'mauro vieira', 'audo faleiro', 'faleiro', 'itamaraty', 'alckmin', 'reciprocidade', 'reciprocity', 'retaliacao', 'retaliation', 'retalia', 'gecex', 'camex', 'soberania', 'sovereignty', 'planalto', 'governo brasileiro',
                     'brazilian government', 'brics', 'mercosul', 'mercosur'],
        'tripwires': [
            ('brazil_measure', 3, [_measure_by('brazil')]),
            ('retaliation_step', 2, _p(
                r"\b(?:brazil\w*|brasil\w*|lula|governo|gecex|camex|itamaraty)\b.{0,70}\b(?:retaliat\w+|retaliac\w+|retalia\w*|reciprocidade|reciprocity|countermeasures?|contramedidas?)\b",
                r"\b(?:retaliat\w+|retaliac\w+|reciprocidade|reciprocity|countermeasures?|contramedidas?)\b.{0,70}\b(?:brazil\w*|brasil\w*|lula|eua|us|estados unidos)\b")),
        ],
    },
    'china_brazil': {
        'name': 'China', 'flag': '🇨🇳', 'icon': '🐉', 'vector': 'china',
        'role': 'Brazil\'s largest customer. China took 28.5% of its trade in January to November 2026, against 10% for the United States.',
        'baseline': 9,
        'keywords': ['china', 'chines', 'chinesa', 'chineses', 'chinesas', 'chinese', 'beijing', 'pequim', 'xi jinping', 'byd', 'huawei', 'cofco', 'state grid', 'brics'],
        'requires_home': True,
        'requires_any': ['china', 'chines', 'chinesa', 'chineses', 'chinesas', 'chinese', 'beijing', 'pequim', 'xi jinping', 'byd', 'huawei', 'cofco'],
        'tripwires': [
            ('china_measure', 3, [_measure_by('china')]),
            ('china_curb', 2, _p(
                H._CHN + r".{0,60}\b(?:suspend\w*|ban(?:s|ned)?|block\w*|halt\w*|limit\w*|quota|cota|embarg\w*|proib\w*|barra\w*|restring\w*|bloque\w*)\b.{0,60}\b(?:beef|carne\w*|soy\w*|soja|frigorific\w*|meat\w*|imports?|importac\w*|exports?|exportac\w*|plants?)\b",
                r"\b(?:beef|carne\w*|soy\w*|soja)\b.{0,40}\b(?:quota|cota)\b.{0,50}" + H._CHN)),
            ('china_deal', 1, _p(
                r"\b(?:brazil\w*|brasil\w*|lula)\b.{0,60}\b(?:sign(?:s|ed)?|agree\w*|assina\w*|fecha\w*|acordos?|deal|memorando)\b.{0,60}" + H._CHN,
                H._CHN + r".{0,60}\b(?:invest\w*|sign(?:s|ed)?|assina\w*|compra\w*|buys?|acquir\w*)\b.{0,50}\b(?:brazil\w*|brasil\w*)\b")),
        ],
    },
    'critical_minerals': {
        'name': 'Rare Earths & Minerals', 'flag': '⛏️', 'icon': '🧲', 'vector': 'minerals',
        'role': 'Brazil has the second-largest known reserves of rare earths, after China. Its one commercial mine, Serra Verde, belongs to an American company since September 2026.',
        'baseline': 6,
        'requires_home': True,
        'keywords': ['terras raras', 'rare earth', 'rare earths', 'minerais criticos', 'critical minerals', 'serra verde', 'niobio', 'niobium', 'litio', 'lithium', 'usa rare earth', 'grafite', 'graphite', 'viridis', 'brazilian rare earths'],
        'tripwires': [
            ('mineral_rule', 2, _p(
                r"\b(?:rare earths?|terras raras|critical minerals?|minerais criticos|minerais estrategicos|lithium|litio|niobi\w+)\b.{0,70}\b(?:export (?:tax|limits?|licen[cs]es?|controls?|curbs?|ban)|licen[cs]\w+|restric\w+|limit\w*|imposto|taxa\w*|veto|veta|decreto|decree|state company|estatal)\b",
                r"\b(?:tax(?:es|a|ar)?|limit\w*|restrict\w*|restring\w*|ban(?:s|ned)?|proib\w*|curbs?|controls?|licen[cs]\w+)\b.{0,60}\b(?:rare earths?|terras raras|critical minerals?|minerais criticos|minerais estrategicos)\b")),
            ('mineral_deal', 1, _p(
                r"\b(?:rare earths?|terras raras|critical minerals?|minerais criticos|serra verde)\b.{0,70}\b(?:deal|agreement|acordo|contract|contrato|buys?|acquir\w*|compra\w*|invest\w*|financ\w*|offtake|refinar\w*|refinery|processing plant)\b")),
        ],
    },
    'farm_exports': {
        'name': 'Farms & World Food', 'flag': '🌱', 'icon': '🚢', 'vector': 'china',
        'role': 'Soy, beef, coffee, sugar and orange juice. China paid for about 70% of the soy that Brazil sold in January to November 2026.',
        'baseline': 10,
        'requires_home': True,
        'keywords': ['soja', 'soy', 'soybean', 'soybeans', 'carne bovina', 'beef', 'cafe', 'coffee', 'acucar', 'sugar', 'suco de laranja', 'orange juice', 'milho', 'corn', 'safra', 'harvest', 'agronegocio', 'exportacoes', 'exports', 'conab', 'secex'],
        'tripwires': [
            ('harvest_shock', 2, _p(
                r"\b(?:drought|frost|flood\w*|seca|geada|enchente\w*|estiagem|la nina|el nino)\b.{0,60}\b(?:harvest|crops?|soy\w*|coffee|sugar|corn|safra|lavoura\w*|soja|cafe|milho|cana)\b",
                r"\b(?:harvest|crops?|soy\w*|coffee|safra|soja|cafe|milho)\b.{0,50}\b(?:drought|frost|seca|geada|estiagem|losses|perdas|quebra)\b")),
        ],
    },
    'us_security': {
        'name': 'US Force & the Terrorist Label', 'flag': '🇺🇸', 'icon': '🎯', 'vector': 'us_force',
        'role': 'Washington lists the PCC and the Comando Vermelho as terrorist groups since May and June 2026. In July the State Department called talk of US military action in Brazil "absurd".',
        'baseline': 5,
        'keywords': ['terrorist', 'terrorists', 'terroristas', 'terrorista', 'narcoterroristas', 'terrorist organization', 'organizacoes terroristas', 'hegseth', 'southcom', 'comando sul', 'pentagon', 'pentagono', 'airstrike', 'military action',
                     'acao militar', 'intervencao militar', 'us troops', 'tropas americanas', 'shield of the americas', 'escudo das americas', 'alcantara', 'fbi', 'dea'],
        'requires_home': True, 'requires_any': _US_GATE + ['southcom', 'comando sul', 'fbi', 'dea'],
        'tripwires': [
            ('us_strike_against', 3, [G.Any(lambda t: H.us_strike(t) == 'against')]),
            ('us_strike_ok', 3, [G.Any(lambda t: H.us_strike(t) == 'approved')]),
            ('us_force_threat', 3, [G.Any(H.us_threat)]),
            ('terror_label', 2, _p(
                r"\b(?:pcc|comando vermelho|red command|first capital command|faccoes|gangs?)\b.{0,70}\b(?:terroris\w+|foreign terrorist)\b", r"\bterroris\w+\b.{0,70}\b(?:pcc|comando vermelho|red command|first capital command|faccoes)\b")),
        ],
    },
    'pcc_cv': {
        'name': 'The PCC & the Comando Vermelho', 'flag': '💀', 'icon': '🔫', 'vector': 'gangs',
        'role': 'Brazil\'s two largest criminal groups. They run prisons, city districts and cocaine routes to Europe, and the PCC also works in Paraguay.',
        'baseline': 12,
        'keywords': ['pcc', 'primeiro comando da capital', 'first capital command', 'comando vermelho', 'red command', 'faccao', 'faccoes', 'crime organizado', 'organized crime', 'traficantes', 'milicia', 'milicias', 'tiroteio', 'chacina',
                     'megaoperacao', 'favela', 'seguranca publica', 'public security', 'gang', 'gangs'],
        'tripwires': [
            ('gang_wave', 3, [G.Any(H.gangs)]),
            ('gang_killing', 2, _p(
                r"\b(?:chacina|massacre)\b", r"\b(?:\d{1,2}|dozens|dezenas)\b[^.]{0,25}\b(?:killed|dead|mort[oa]s|morrem|morreram)\b[^.]{0,60}\b(?:shootout|police operation|gangs?|faccao|faccoes|operacao|tiroteio|confronto|favela)\b",
                r"\b(?:shootout|police operation|police raid|gang war|operacao policial|megaoperacao|tiroteio|confronto|guerra de faccoes)\b[^.]{0,60}\b(?:\d{1,2}|dozens|dezenas)\b[^.]{0,20}\b(?:killed|dead|mort[oa]s|morrem|morreram)\b")),
            ('gang_money', 1, _p(r"\b(?:pcc|comando vermelho|faccao|faccoes)\b.{0,70}\b(?:laundering|lavagem|fintech\w*|postos de combustive\w*|fuel|bloque\w+|assets|bens|bilh\w+)\b")),
        ],
    },
    'political_violence': {
        'name': 'Attacks on the State', 'flag': '⚠️', 'icon': '🛡️', 'vector': 'democracy',
        'role': 'On December 23, 2026 police searched 15 addresses in eight states over a suspected plan to attack federal buildings. A crowd stormed the same buildings on January 8, 2023.',
        'baseline': 6,
        'requires_home': False,
        'keywords': ['ante impetum', 'atentado', 'atentados', 'plano de ataque', 'explosivos', 'explosives', 'extremistas', 'extremists', 'posse presidencial', 'inauguration', 'esplanada', 'tres poderes', 'pcdf', 'forcas armadas', 'armed forces',
                     'exercito', 'political violence', 'violencia politica'],
        'tripwires': [
            ('armed_plot', 3 if H.PLOT_COUNTS else 2, [G.Any(H.plot)]),
            ('state_attacked', 3, [G.Any(H.storm)]),
            ('army_moves', 3, [G.Any(H.army)]),
        ],
    },
    'courts_congress': {
        'name': 'Courts, Congress & Bolsonaro', 'flag': '⚖️', 'icon': '📜', 'vector': 'democracy',
        'role': 'Former president Bolsonaro serves 27 years and three months for the coup plot of 2022, under house arrest. His party holds the largest block in the new Congress.',
        'baseline': 14,
        'keywords': ['bolsonaro', 'stf', 'supremo', 'supreme court', 'moraes', 'congresso', 'congress', 'senado', 'senate', 'camara dos deputados', 'anistia', 'amnesty', 'dosimetria', 'impeachment', 'golpe', 'coup', 'flavio bolsonaro',
                     'policia federal', 'federal police', 'tse'],
        'requires_home': False,
        'tripwires': [
            ('coup_case', 2, _p(
                r"\bbolsonaro\b.{0,70}\b(?:sentence|prison|house arrest|released?|amnesty|appeal|pena|prisao|domiciliar|solto|soltura|anistia|recurso|reducao)\b", r"\b(?:amnesty|anistia|dosimetria)\b.{0,70}\b(?:bolsonaro|coup|golpe|congress\w*|stf|supremo|senado|camara)\b")),
            ('impeachment', 2, _p(r"\bimpeachment\b.{0,60}\b(?:moraes|lula|ministro|justice|stf|president\w*)\b", r"\b(?:moraes|lula|stf)\b.{0,40}\bimpeachment\b")),
        ],
    },
}

VECTORS = {
    'us_trade': {'name': 'The US Trade Fight', 'plain': 'the trade fight with the US', 'actors': ['us_brazil', 'brazil_state']},
    'china': {'name': 'China & Farm Exports', 'plain': 'trade with China', 'actors': ['china_brazil', 'farm_exports']},
    'minerals': {'name': 'Rare Earths & Minerals', 'plain': 'rare earths and other minerals', 'actors': ['critical_minerals']},
    'us_force': {'name': 'US Force & the Terrorist Label', 'plain': 'US military talk about Brazil\'s gangs', 'actors': ['us_security']},
    'gangs': {'name': 'The PCC & the Comando Vermelho', 'plain': 'criminal gangs', 'actors': ['pcc_cv']},
    'democracy': {'name': 'Democracy & the Courts', 'plain': 'democracy and the courts', 'actors': ['political_violence', 'courts_congress']},
}

RED_LINES = [
    {'id': 'us_against', 'label': 'The US strikes inside Brazil without Brazil\'s approval', 'tripwires': ['us_strike_against'],
     'why': 'No report shows such a strike. In July 2026 the State Department called the idea "absurd". This moves Brazil to L4.'},
    {'id': 'army', 'label': 'The army moves against the elected government', 'tripwires': ['army_moves'],
     'why': 'In 2025 the Supreme Court convicted former president Bolsonaro and senior officers of a coup plot. This moves Brazil to L4.'},
    {'id': 'measure', 'label': 'A new tariff or trade limit takes effect or gets a start date', 'tripwires': ['us_measure', 'china_measure', 'brazil_measure'],
     'why': 'The US proposed a 10% tariff on finished aircraft and a new tariff on sugar. The hearing is on January 14, 2027. No start date is set. This moves Brazil to L3.'},
    {'id': 'force', 'label': 'A US official threatens to use force in Brazil', 'tripwires': ['us_force_threat'],
     'why': 'The US put the PCC and the Comando Vermelho on its list of terrorist groups in 2026. This moves Brazil to L3.'},
    {'id': 'plot', 'label': 'An armed plot against the government, or an attack on a federal building', 'tripwires': ['armed_plot', 'state_attacked'],
     'why': 'On December 23, 2026 police searched 15 addresses over a suspected plan to attack federal buildings, and found weapons and explosives.'},
    {'id': 'gangs', 'label': 'Gangs attack the state in several places, or one raid kills 20 or more', 'tripwires': ['gang_wave'],
     'why': 'On October 28, 2025 a police raid in Rio de Janeiro left 121 people dead. This moves Brazil to L3.'},
]
GREEN_LINES = [
    {'id': 'tariffs_end', 'label': 'The US ends the extra tariffs, or the two sides sign a trade deal', 'tripwires': ['tariffs_end'],
     'why': 'After that, 30 days with no new clash would bring Brazil down to L1.'},
    {'id': 'ties', 'label': 'Ambassadors and trade talks come back', 'tripwires': ['ties_repaired'],
     'why': 'On December 22, 2026 Brazil accepted a new US ambassador, and both sides said that talks on trade and crime will start again.'},
]
if not H.PLOT_COUNTS:                       # a stopped plot is news, and not a line crossed
    RED_LINES[4] = dict(RED_LINES[4], label='An attack on a federal building or a national leader', tripwires=['state_attacked'])

MEANINGS = {
    'us_trade': {
        'plain': ('The US added a 25% tariff on some Brazilian goods on July 22, 2026, and 12.5% more on July 24. Where both apply, the total is 37.5%. They reach about a fifth of what Brazil '
                  'sells to the US. Coffee, beef and orange juice are exempt.'),
        'global': 'It shows how a large country answers US tariffs: with a new customer, with a tariff of its own, or with a deal.',
        'not_implied': 'A proposal, a hearing or a study is not a tariff. The aircraft and sugar tariffs have no start date yet.',
    },
    'answer': {
        'plain': ('Brazil\'s Reciprocity Law of 2025 lets it answer a tariff with a tariff. In December 2026 a government group started to study the options. CNN Brasil reports that they include '
                  'licences or a tax on minerals for the US, and a higher levy on US technology companies.'),
        'global': 'A limit on minerals would reach US companies that try to buy less from China.',
        'not_implied': 'A study is not a decision. No measure against the US is in force.',
    },
    'china': {
        'plain': ('China took 28.5% of Brazil\'s trade in January to November 2026, and the US took 10%. Brazil sold China US$28.85 billion more than it bought. '
                  'China also sets limits: Brazilian beef above a yearly quota pays 67%.'),
        'global': 'Soy from Brazil lets China buy less from American farmers. China promised to buy 25 million tonnes a year from the US in 2026 to 2028, so the two compete for the same buyer.',
        'not_implied': 'More trade with China is not an alliance. Brazil also sells to the US, and an American company owns its one commercial rare earth mine.',
    },
    'minerals': {
        'plain': ('Brazil holds about 21 million tonnes of rare earths, second to China with 44 million, on the US Geological Survey\'s count. These metals go into magnets for cars, wind turbines and weapons. '
                  'The only commercial mine, Serra Verde in Goi\u00e1s, belongs to the American company USA Rare Earth.'),
        'global': 'China refines most of the world\'s rare earths. A second large source would weaken that hold, and both Washington and Beijing know it.',
        'not_implied': 'Reserves in the ground are not production. A new mine and a refinery take years.',
    },
    'farms': {
        'plain': ('Brazil sells more soy, coffee, sugar and beef abroad than any other country. China bought 77.3 million tonnes of its soy in January to November 2026, and paid about 70% of all its soy income.'),
        'global': 'A bad harvest or a new trade limit in Brazil can raise food prices on other continents.',
        'not_implied': 'One dry month does not make a bad harvest. The state crop agency Conab gives the count.',
    },
    'us_force': {
        'plain': ('The US put the PCC and the Comando Vermelho on two terrorist lists in May and June 2026. Brazil objects, because it fears that the label could be used to justify US force. '
                  'In July the State Department called that idea "absurd". In August the US defense secretary called listed groups "legitimate targets", in a general statement.'),
        'global': 'The US already uses force against drug groups at sea. Brazil is the largest country in the region where the label now applies.',
        'not_implied': 'The label freezes money and bans support. It is not an order to attack.',
    },
    'gangs': {
        'plain': ('Brazil had 40,775 violent deaths in 2025, or 19.1 for each 100,000 people, on the count of the Brazilian Forum on Public Safety. Police killed 6,602 of them. '
                  'The PCC and the Comando Vermelho fight over prisons, districts and cocaine routes.'),
        'regional': 'The PCC also works in Paraguay and Bolivia, on the way from the coca fields to the ports.',
        'not_implied': 'One gang that kills another is crime. It does not change Brazil\'s position toward other countries.',
    },
    'plot': {
        'plain': ('On December 23, 2026 police searched 15 addresses in eight states. They found weapons and explosives. The suspected plan names Congress, the presidential palace and the metro in Bras\u00edlia. '
                  'Police say that the evidence does not clearly show a plan for the inauguration on January 5.'),
        'global': 'Brazil jailed a former president for a coup plot. Other democracies watch whether that makes the next plot less likely.',
        'not_implied': 'What police say is a claim until a court rules. A plan that police stopped is not an attack.',
    },
    'courts': {
        'plain': ('The Supreme Court gave former president Bolsonaro 27 years and three months for the coup plot of 2022. In December 2026 it upheld a law that can shorten such sentences. '
                  'His party holds the largest block in the Congress that starts work on February 1, 2027.'),
        'global': 'Washington named the Bolsonaro case when it first punished Brazil in 2025. What the court does can move the trade fight.',
        'not_implied': 'A hard political fight is not a threat to democracy by itself. Force against the institutions is.',
    },
}

TRIPWIRE_PLAIN = {
    'us_measure': ('a new US tariff with a start date', 'economic'),
    'tariff_proposal': ('a proposal or a threat of new tariffs', 'economic'),
    'us_visa_or_sanction': ('US sanctions or visa bans on Brazilian officials', 'diplomatic'),
    'ties_repaired': ('steps to repair ties with the United States', 'diplomatic'),
    'tariffs_end': ('an end to the extra US tariffs, or a trade deal', 'economic'),
    'brazil_measure': ('a trade limit that Brazil put on another country', 'economic'),
    'retaliation_step': ('a step by Brazil toward an answer to the tariffs', 'economic'),
    'china_measure': ('a new Chinese tariff or trade limit', 'economic'),
    'china_curb': ('a Chinese limit on Brazilian food', 'economic'),
    'china_deal': ('a new deal with China', 'economic'),
    'mineral_rule': ('talk of a rule or a tax on Brazil\'s minerals', 'economic'),
    'mineral_deal': ('a deal for Brazil\'s minerals', 'economic'),
    'harvest_shock': ('weather damage to the harvest', 'economic'),
    'us_strike_against': ('a US strike in Brazil without Brazil\'s approval', 'kinetic'),
    'us_strike_ok': ('a US strike in Brazil that Brazil approved', 'kinetic'),
    'us_force_threat': ('a US threat to use force in Brazil', 'kinetic'),
    'terror_label': ('the US terrorist label on Brazilian gangs', 'diplomatic'),
    'gang_wave': ('gang attacks in several places, or a raid with many dead', 'kinetic'),
    'gang_killing': ('a killing tied to gangs or to a police raid', 'kinetic'),
    'gang_money': ('police action against gang money', 'governance'),
    'armed_plot': ('an armed plot against the government that police stopped', 'governance'),
    'state_attacked': ('an attack on a federal building or a national leader', 'kinetic'),
    'army_moves': ('a move by the army against the elected government', 'kinetic'),
    'coup_case': ('news in the coup case against Bolsonaro', 'governance'),
    'impeachment': ('a push to remove a judge or the president', 'governance'),
}

TRIPWIRE_MEANING = {
    'us_measure': 'us_trade', 'tariff_proposal': 'us_trade', 'us_visa_or_sanction': 'us_trade', 'ties_repaired': 'us_trade', 'tariffs_end': 'us_trade', 'brazil_measure': 'answer', 'retaliation_step': 'answer',
    'china_measure': 'china', 'china_curb': 'china', 'china_deal': 'china', 'mineral_rule': 'minerals', 'mineral_deal': 'minerals', 'harvest_shock': 'farms',
    'us_strike_against': 'us_force', 'us_strike_ok': 'us_force', 'us_force_threat': 'us_force', 'terror_label': 'us_force', 'gang_wave': 'gangs', 'gang_killing': 'gangs', 'gang_money': 'gangs',
    'armed_plot': 'plot', 'state_attacked': 'plot', 'army_moves': 'plot', 'coup_case': 'courts', 'impeachment': 'courts',
}

SO_WHAT_RULES = [
    {'tripwires': ['us_strike_against'], 'weight': 8.0,
     'confirmed': 'The United States struck inside Brazil without the approval of its government. Watch three things: Brazil\'s answer, the minerals trade, and which neighbors speak up for Brazil.',
     'single': 'One outlet reports a US strike in Brazil without Brazil\'s approval. No second outlet confirms it yet.'},
    {'tripwires': ['army_moves'], 'weight': 7.8,
     'confirmed': 'Part of the army moved against the elected government. Watch who the other commanders follow, and what the Supreme Court and Congress do in the first hours.',
     'single': 'One outlet reports a move by the army against the government. No second outlet confirms it yet.'},
    {'tripwires': ['us_strike_ok'], 'weight': 7.4,
     'confirmed': 'The United States struck in Brazil with the approval of its government. Asifah reads that as support, not pressure. Watch what Congress and the neighbors say.'},
    {'tripwires': ['us_force_threat'], 'weight': 7.2,
     'confirmed': 'A US official spoke of force in Brazil. The terrorist label on the PCC and the Comando Vermelho gives that talk a legal base in the US. Watch whether the State Department repeats that such an action is "absurd".'},
    {'tripwires': ['brazil_measure'], 'weight': 7.0,
     'confirmed': 'Brazil put a trade limit on another country. If the limit is on minerals for the US, watch who buys them next, and at what price.',
     'single': 'One outlet reports a new trade limit by Brazil. No second outlet confirms it yet.'},
    {'tripwires': ['us_measure'], 'weight': 6.8,
     'confirmed': 'A new US tariff on Brazilian goods has a start date or is in force. Watch whether Brazil answers with its Reciprocity Law, and whether the goods go to China instead.',
     'single': 'One outlet reports a new US tariff on Brazil. No second outlet confirms it yet.'},
    {'tripwires': ['china_measure', 'china_curb'], 'weight': 6.4,
     'confirmed': 'China put a limit on Brazilian goods. The largest customer can press Brazil too. Watch beef prices at home, and whether the meat goes to the US.'},
    {'tripwires': ['state_attacked'], 'weight': 6.6,
     'confirmed': 'A federal building or a national leader came under attack. Watch whether it was one person or a group, and what the army says.'},
    {'tripwires': ['armed_plot'], 'weight': 6.2,
     'confirmed': 'Police stopped what they call an armed plot against the government. Watch the inauguration on January 5, and whether a court accepts what police say.'},
    {'tripwires': ['gang_wave'], 'weight': 6.0,
     'confirmed': 'Gangs attacked the state in several places, or one raid killed many people. Watch two answers: a larger federal role in public safety, and a new push from Washington.'},
    {'tripwires': ['mineral_rule', 'mineral_deal'], 'weight': 5.8,
     'confirmed': 'Brazil\'s minerals are in the news. The question behind it is who refines them. President Lula said on December 24 that Brazil will not sell raw stone cheaply any more.'},
    {'tripwires': ['tariff_proposal', 'retaliation_step'], 'weight': 5.4,
     'confirmed': 'New trade measures are on the table, and none has a start date. The US hearing on aircraft and sugar is on January 14, 2027.'},
    {'tripwires': ['ties_repaired'], 'weight': 5.2,
     'confirmed': 'Washington and Bras\u00edlia repaired part of their ties. That lowers the risk of new measures, but the tariffs of July 2026 stay in force.'},
    {'tripwires': ['us_visa_or_sanction'], 'weight': 5.6,
     'confirmed': 'Washington put sanctions or visa bans on people in Brazil. In 2025 it did that to a Supreme Court judge over the Bolsonaro case, so watch whether the court is the target again.'},
    {'tripwires': ['terror_label'], 'weight': 5.0,
     'confirmed': 'The US terrorist label on Brazil\'s gangs is in the news. Banks and fuel companies feel it first, because US law punishes anyone who does business with a listed group.'},
    {'tripwires': ['harvest_shock'], 'weight': 4.6,
     'confirmed': 'Weather hurt a harvest in Brazil. Watch world prices for coffee, soy and sugar in the weeks that follow.'},
    {'tripwires': ['coup_case', 'impeachment'], 'weight': 4.4,
     'confirmed': 'The fight over the courts moved this week. It matters outside Brazil, because Washington named the Bolsonaro case when it punished Brazil in 2025.'},
]
VECTOR_SO_WHAT = {
    'us_trade': (3.8, 'There is more news than usual about the trade fight with the US. ' + MEANINGS['us_trade']['not_implied']),
    'china': (3.6, 'There is more news than usual about trade with China. ' + MEANINGS['china']['not_implied']),
    'minerals': (3.5, 'There is more news than usual about minerals. ' + MEANINGS['minerals']['not_implied']),
    'us_force': (3.4, 'There is more news than usual about US force and Brazil\'s gangs. ' + MEANINGS['us_force']['not_implied']),
    'democracy': (3.2, 'There is more news than usual about democracy and the courts. ' + MEANINGS['courts']['not_implied']),
    'gangs': (3.0, 'There is more news than usual about gangs. ' + MEANINGS['gangs']['not_implied']),
}
STANDING_SO_WHAT = [
    ('The question that few people ask: if Brazil limits its minerals to the United States, does China gain a supplier, or does Brazil gain a price? '
     'The only commercial rare earth mine belongs to an American company, and its output is promised to the US for about 15 years. A limit would test that contract first.'),
    'Asifah does not make its own predictions. This tracker reads what open sources report about Brazil, to help inform geopolitical analysts.',
]


def _us_options(articles):
    """The US line in Brazil's own words. A strike at sea or in another country is not a strike in Brazil."""
    away = lambda t: bool(H._ELSEWHERE.search(t) and any(rx.search(t) for rx in H._US_HIT))
    out = {'articles': [a for a in articles if not away(H.fold(a.get('title') or ''))], 'lines': {
        'pressure': 'The United States and Brazil are at odds, with tariffs or threats in the news.',
        'support': 'Business between the United States and Brazil is in the news.',
        'mixed': 'The United States presses Brazil on trade and crime, and the two still do business.',
        'talks': 'Washington and Bras\u00edlia are talking.',
        'migration': 'US deportations of Brazilians are in the news.'}}
    if any(H.us_strike(a.get('title') or '') == 'approved' for a in articles):
        out['alongside'] = True
        out['lines']['strikes'] = 'A US strike in Brazil is in the news, and the government in Bras\u00edlia approved it. That is support.'
    return out


# A price in a cattle or grain market is not a government that presses Brazil, and a
# quarrel between Washington and Beijing is not one between Beijing and Brasilia.
_MARKET = re.compile(
    r"\bpress(?:iona\w*|ure\w*|uring)\b[\w\s]{0,20}\b(?:mercados?|precos?|cotac\w+|arroba|boi|soja|frete|markets?|prices?|futures)\b"
    r"|\b(?:mercados?|precos?|arroba|boi|soja|markets?|prices?|futures)\b[\w\s]{0,20}\b(?:pression\w+|under pressure|sob pressao)\b"
    r"|\b(?:grains?|cattle|soybeans?|corn|futures)\b.{0,60}\b(?:collapse\w*|profit taking|follow|close\w*|higher|lower|rall\w+)\b")
_ACT = re.compile(r"\b(?:suspen\w+|embarg\w+|proib\w+|ban(?:s|ned)?|impoe|impos\w+|corta|cuts?|reduz\w*|limita|restring\w+|restrict\w*|halts?|blocks?|bloque\w+|retali\w+)\b")
_US_QUARREL = re.compile(r"\b(?:tariffs?|tarifas?|trade war|guerra comercial|trade tensions?|disputa|dispute|threat\w*|ameac\w*|retali\w+|sanctions?|sancoes|chips?)\b")
_US_NAME = re.compile(r"\b(?:us|usa|eua|estados unidos|united states|trump|washington|casa branca|white house)\b")

_BUSINESS = re.compile(r"\b(?:invest\w*|buys?|bought|compra\w*|deals?|acordos?|vende\w*|sells?)\b")


def _china_options(articles):
    """The China line in Brazil's own words, without market reports and without the US-China quarrel."""
    def aside(a):
        t = H.fold(a.get('title') or '')
        return bool((_MARKET.search(t) and not _ACT.search(t)) or (_US_NAME.search(t) and _US_QUARREL.search(t) and not _BUSINESS.search(t)))
    return {'articles': [a for a in articles if not aside(a)], 'lines': {
        'support': 'Trade and investment between China and Brazil are in the news.',
        'pressure': 'China and Brazil are at odds over trade this week.',
        'mixed': 'China buys from Brazil and invests there, and it also limits some Brazilian goods.',
        'talks': 'Beijing and Bras\u00edlia are talking.',
        'pullback': 'Trade between China and Brazil is falling, on this week\'s reports.'}}


CONFIG = {
    'unasked_question': UNASKED['brazil'], 'ripples': RIPPLES['brazil'], 'ripples_as_of': '2026-12-26',
    'slug': 'brazil', 'name': 'Brazil', 'flag': '🇧🇷', 'version': VERSION, 'facts_as_of': '2026-12-26',
    'source_class': 'absorber',
    'hold': H.state,
    'actors': ACTORS, 'vectors': VECTORS,
    'rss_feeds': {},
    'google_queries': [
        ('Brazil tariffs United States', 'en-US', 'US'), ('Brazil China trade', 'en-US', 'US'), ('Brazil rare earths', 'en-US', 'US'), ('Brazil Lula', 'en-US', 'US'),
        ('Brazil gangs PCC "Comando Vermelho"', 'en-US', 'US'),
        ('tarifas EUA Brasil', 'pt-BR', 'BR', 'BR:pt-419'), ('Brasil China exporta\u00e7\u00f5es', 'pt-BR', 'BR', 'BR:pt-419'), ('terras raras minerais cr\u00edticos', 'pt-BR', 'BR', 'BR:pt-419'),
        ('Lula Trump', 'pt-BR', 'BR', 'BR:pt-419'), ('PCC Comando Vermelho', 'pt-BR', 'BR', 'BR:pt-419'), ('EUA fac\u00e7\u00f5es terroristas', 'pt-BR', 'BR', 'BR:pt-419'),
        ('STF Bolsonaro', 'pt-BR', 'BR', 'BR:pt-419'), ('plano atentado Bras\u00edlia pol\u00edcia', 'pt-BR', 'BR', 'BR:pt-419'), ('soja carne exporta\u00e7\u00e3o Brasil', 'pt-BR', 'BR', 'BR:pt-419'),
    ],
    'gdelt_en': ['Brazil tariffs', 'Brazil "rare earths"'],
    'gdelt_pt': ['tarifas EUA Brasil', 'PCC "Comando Vermelho"'],
    'newsapi_queries': ['Brazil tariffs Trump', 'Brazil China minerals', 'Brazil Lula'],
    'brave_queries': ['Brazil US tariffs news', 'Brazil China trade news', 'Brazil gangs police news'],
    'scrub': ['brazil nut', 'brazil nuts', 'brazil, indiana', 'el salvador', 'bahia blanca'],
    'context_terms': ('brazil', 'brazilian', 'brazilians', 'brasil', 'brasileiro', 'brasileira', 'brasileiros', 'brasileiras', 'lula', 'bolsonaro', 'brasilia', 'planalto', 'itamaraty', 'rio de janeiro', 'sao paulo',
                      'amazonia', 'bahia', 'minas gerais', 'goias', 'mato grosso', 'salvador', 'ceara', 'fortaleza', 'pernambuco', 'recife', 'manaus', 'porto alegre', 'pcc', 'comando vermelho', 'stf', 'alckmin',
                      'embraer', 'petrobras', 'serra verde', 'policia federal', 'pcdf', 'conab', 'secex', 'moraes'),
    'own_outlets': ('globo.com', 'g1', 'folha', 'estadao', 'uol', 'cnn brasil', 'cnnbrasil', 'agencia brasil', 'agenciabrasil', 'metropoles', 'poder360', 'valor econ', 'veja', 'correio braziliense', 'correiobraziliense', 'gazeta do povo',
                    'brasil de fato', 'infomoney', 'the brazilian report', 'rio times', 'riotimes', 'mercopress'),
    'foreign_markers': ('argentina', 'milei', 'paraguai', 'uruguai', 'chile', 'colombia', 'venezuela', 'bolivia', 'peru', 'mexico', 'portugal', 'lisboa', 'angola', 'mocambique', 'ucrania', 'gaza', 'el salvador', 'bukele', 'israel', 'ira',
                        'champions', 'libertadores', 'premier league', 'real madrid', 'copa do mundo', 'world cup'),
    'exclusions': {
        'coup_case': _p(r"\b(?:film|filme|serie|book|livro)\b", _YEAR_END),
        'gang_killing': _p(r"\b(?:haiti|ecuador|equador|mexico|colombia|rebeliao de 1992|carandiru)\b", r"\b20(?:0\d|1\d|2[0-5])\b", r"\banuario\b|\bin 2025\b|\bem 2025\b"),
        'ties_repaired': _p(r"\breject\w*|\brejeita\w*|\brecusa\w*|\bisrael\w*|\bargentin\w*"),
        'tariff_proposal': _p(r"\bmexico\b|\bcanada\b|\benergia\b|\bonibus\b|\bconta de luz\b|\baneel\b"),
        'harvest_shock': _p(r"\bargentin\w*|\bindia\b|\bvietn\w*"),
        'terror_label': _p(r"\blifts?\b|\bretira\b", _YEAR_END),
        'china_deal': _p(r"\bargentin\w*"),
    },
    'hold_l5_note': 'No rule here takes Brazil to L5. This tracker stops at L4, and the card above says what moves the level.',
    'red_lines': RED_LINES, 'green_lines': GREEN_LINES,
    'meanings': MEANINGS, 'tripwire_plain': TRIPWIRE_PLAIN, 'tripwire_meaning': TRIPWIRE_MEANING,
    'actor_meaning': {'us_brazil': 'us_trade', 'brazil_state': 'answer', 'china_brazil': 'china', 'critical_minerals': 'minerals', 'farm_exports': 'farms', 'us_security': 'us_force',
                      'pcc_cv': 'gangs', 'political_violence': 'plot', 'courts_congress': 'courts'},
    'vector_pressure': {'us_trade': 'economic', 'china': 'economic', 'minerals': 'economic', 'us_force': 'diplomatic', 'gangs': 'kinetic', 'democracy': 'governance'},
    'so_what_rules': SO_WHAT_RULES, 'vector_so_what': VECTOR_SO_WHAT, 'standing_so_what': STANDING_SO_WHAT,
    'quiet_so_what': 'The news on Brazil is quiet in this scan. The US tariffs of July 2026 are still in force, so the pressure is still there.',
    'background': 'Brazil sits between its largest customer, China, and the United States, which taxes some of its goods at up to 37.5%. It sells to both.',
    'spokes': [
        ('us', 'us_brazil', 'hemispheric_partner',
         'Washington presses Brazil with tariffs and a terrorist label on its gangs, and it wants Brazil\'s rare earths. Talks started again in December 2026. The tariffs stay in force.'),
        ('china', 'china_brazil', 'resource_client',
         'China buys more from Brazil than any other country does: soy, iron ore, oil and beef. Beijing gains food and metal that do not come from the US, and Brazil gains a buyer that can also press it.'),
    ],
    'spoke_options': {
        'us': _us_options,
        'china': _china_options,
    },
    'hub_names': {'us': 'US', 'china': 'China'},
}

tracker = CountryRhetoricTracker(CONFIG)


def scan_brazil_rhetoric(force=False):
    return tracker.scan(force=force)


def register_brazil_rhetoric_endpoints(app, force_gate=None, start_background=True):
    tracker.register(app, force_gate=force_gate, start_background=start_background, warmup_seconds=870)
