"""
armed_groups.py -- Asifah Analytics -- WHA backend
v1.0.1 -- 26 December 2026 (a year-end list of attacks is not an attack)

READS NEWS ABOUT ARMED GROUPS. Colombia uses it first. Brazil can reuse it.

  people(title, 'killed')   how many people one headline says were killed
  people(title, 'hurt')     how many it says were hurt
  mass_casualty(title)      5 or more killed, or 20 or more hurt, in one attack
  is_attack(title)          an attack by an armed group or by hands unknown
  attack_days(...)          the days in the last week that had a reported attack
  Any(fn)                   lets a function stand in for a tripwire pattern

English, Spanish and Portuguese. Every function takes one headline and reads
only what it says. A total for a year or a month is not an attack. Fighters
killed by an army strike are not victims of an attack by an armed group.
No fetch, no AI call, no Redis.

COPYRIGHT (c) 2025-2026 Asifah Analytics. All rights reserved.
"""

import re
from datetime import timedelta

from haiti_hold import fold

__version__ = '1.0.1'

MASS_KILLED = 5
MASS_HURT = 20


def _c(p):
    return re.compile(p, re.I)


_WORDS = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10, 'eleven': 11, 'twelve': 12,
          'thirteen': 13, 'fourteen': 14, 'fifteen': 15, 'sixteen': 16, 'eighteen': 18, 'twenty': 20,
          'un': 1, 'una': 1, 'dos': 2, 'tres': 3, 'cuatro': 4, 'cinco': 5, 'seis': 6, 'siete': 7, 'ocho': 8, 'nueve': 9, 'diez': 10, 'once': 11, 'doce': 12,
          'trece': 13, 'catorce': 14, 'quince': 15, 'dieciseis': 16, 'dieciocho': 18, 'veinte': 20,
          'dois': 2, 'quatro': 4, 'sete': 7, 'oito': 8, 'dez': 10, 'doze': 12, 'treze': 13,
          'dozens': 24, 'scores': 40, 'decenas': 24, 'dezenas': 24, 'hundreds': 200, 'cientos': 200, 'centenas': 200}
_N = r"(\d{1,3}|" + '|'.join(sorted(_WORDS, key=len, reverse=True)) + r")"
_MORE = r"(?:at least |more than |nearly |about |over |some |up to |al menos |mas de |unos |unas |por lo menos |pelo menos |cerca de |los |las |a )*"
_GAP = r"(?:[\s,'-]+(?!and\b|y\b|e\b|wound|hurt|injur|herid|ferid|while|mientras)[a-z'.]+){0,4}?[\s,]+"
_KILLED = r"(?:killed|dead|die[sd]?|deaths|slain|murdered|muert[oa]s?|muere[n]?|murio|murieron|asesinad[oa]s?|fallecid[oa]s?|fallecen|mort[oa]s|morrem|morreram)"
_HURT = r"(?:wounded|hurt|injured|injur(?:ies|es)|herid[oa]s?|lesionad[oa]s?|ferid[oa]s?)"
_KILLS = r"(?:kill(?:s|ed|ing)?|leav(?:es|ing)|left|claims?|deja(?:n|ron|ndo)?|dejo|mata(?:n|ron)?|mato|asesina(?:n|ron)?|asesino|cobra|death toll (?:of|at|rises to|hits)|deixa(?:m|ram)?)"
_HURTS = r"(?:wound(?:s|ed|ing)?|injur(?:es|ed|ing)|hurts?|leav(?:es|ing)|left|deja(?:n|ron|ndo)?|dejo|hiere[n]?|deixa(?:m|ram)?)"
_RX = {
    'killed': [_c(r"\b" + _N + r"\b" + _GAP + _KILLED + r"\b"), _c(r"\b" + _N + r"\s+" + _KILLED + r"\b"),
               _c(r"\bkill(?:s|ed|ing)?\s+" + _MORE + _N + r"\b(?! (?:years|days|percent|months))"), _c(r"\b(?:mata\w*|mato|asesin\w+|mueren|murieron|fallecen)\s+" + _MORE + _N + r"\b(?! (?:anos|dias|meses))"),
               _c(r"\bdeath toll (?:of|at|rises to|hits)\s+" + _MORE + _N + r"\b")],
    'hurt': [_c(r"\b" + _N + r"\b" + _GAP + _HURT + r"\b"), _c(r"\b" + _N + r"\s+" + _HURT + r"\b"),
             _c(r"\b(?:wound(?:s|ed|ing)?|injur(?:es|ed|ing)|hurts?|hiere[n]?|hieren)\s+" + _MORE + _N + r"\b")],
}
# A count over time, an old event, or something that is not an attack.
_TOTAL = _c(r"\bthis year\b|\bso far\b|\bin 20\d\d\b|\ben 20\d\d\b|\ben lo (?:que va|corrido)\b|\beste ano\b|\bsince (?:january|august|20\d\d)\b|\bdesde (?:enero|agosto|20\d\d)\b|\b(?:in|en) (?:the )?(?:last|past|ultimos?|un|a) (?:\w+ )?(?:months?|mes(?:es)?|years?|anos?)\b"
            r"|\bquarter\b|\btrimestre\b|\bbetween \w+ and \w+\b|\bentre enero\b|\btotal(?:es)?\b|\bbalance\b|\bcifras?\b|\bfigures\b|\banual\b|\bpercent\b|%")
# A year-end list of attacks ("Colombia's 10 deadliest attacks of 2026"). One attack, "the deadliest of 2026", is still news.
_LIST = _c(r"\btop \d+\b|\b(?:\d{1,2}|five|six|seven|eight|nine|ten|cinco|seis|siete|ocho|nueve|diez) (?:deadliest|worst|biggest|bloodiest|most|peores|mayores|ataques|atentados|masacres)\b[^:]{0,40}\b(?:of|in|de|del|en) (?:the year|ano|20\d\d)\b"
           r"|(?<!one of the )\b(?:deadliest|worst|biggest|bloodiest) (?:attacks|bombings|massacres|shootings)\b|\bdeadliest year\b|\bano mas (?:violento|mortifero|sangriento)\b"
           r"|\bpeores (?:ataques|atentados|masacres)\b|\b(?:ataques|atentados|masacres|hechos)\b[^:]{0,30}\bque marcaron\b|\b(?:attacks|massacres|bombings) that (?:marked|shaped|defined)\b")
_OLD = _c(r"\banniversar\w*|\baniversario\b|\byears? (?:ago|after|since|on)\b|\bhace \w+ anos\b|\banos despues\b|\b(?:19\d\d|20[01]\d|202[0-5])\b|\btrial\b|\bjuicio\b|\bcondenad\w+|\bsentenc\w+|\bmemorial\b|\bhomenaje\b|\bfuneral\w*|\bsepelio\b")
_NOT_ATTACK = _c(r"\bearthquake\b|\bterremoto\b|\bsismo\b|\btemblor\b|\bflood\w*|\binundaci\w+|\blandslides?\b|\bdeslizamientos?\b|\bderrumbe\b|\bavalancha\b|\bmine collapse\b|\bmina\b(?! antipersona)|\bbus (?:crash|accident)\b|\baccident\w*|\bcrash\w*|\bchoque\b|\bvolc\w+|\bincendio\b|\bdengue\b|\bfiebre\b|\bfever\b|\bheart attack\b|\binfarto\b"
                 r"|\bstampede\b|\bshipwreck\b|\bnaufragio\b|\bpoison\w*|\bintoxica\w+|\bfootball\b|\bfutbol\b|\bcyber\w*|\bciber\w*|\bverbal\w*|\bfireworks\b|\bpolvora\b")
_ATTACK = _c(r"\battack(?:s|ed|ers?)?\b|\bambush\w*|\bbomb(?:s|ed|ing|ings)?\b|\bblasts?\b|\bexplo(?:sion|sions|des|ded|sives?)\b|\bmassacre\w*|\bgunmen\b|\bgunfire\b|\bshoot(?:ing|ings|out)\b|\bshot dead\b|\bgrenades?\b|\bdrones? (?:strike|kill|hit|attack)\w*|\bexplosive drones?\b|\bsniper\b|\bstorm(?:s|ed)\b|\braid by (?:rebels|gunmen)\b"
             r"|\bataque\w*|\batac(?:a|an|aron|o)\b|\batentados?\b|\bemboscada\w*|\bexplos\w+|\bmasacre\w*|\bhostigamientos?\b|\bgranadas?\b|\bcarros? bomba\b|\bcar bombs?\b|\bcilindros?(?: bomba)?\b|\bfrancotirador\w*|\bbaland?\w*|\bplan pistola\b|\bmoto ?bomba\b|\bchacina\b")
# The army did it, or the dead are fighters.
_BY_ARMY = _c(r"\bbombardeos?\b|\bbombarde(?:a|an|o|aron)\b|\boperativo\b|\boperacion militar\b|\babatid\w+|\bneutraliza\w*|\bdados? de baja\b|\bdar de baja\b|\b(?:army|military|air force|government|security forces)(?:'s)?(?: (?!base|post|vehicle|patrol|camp|unit|helicopter)\w+){0,2} (?:strike|strikes|airstrike|airstrikes|raid|bombing|bombs|kills)\b|\bcolombia(?:n)? (?:airstrikes?|air strikes?|bombs)\b"
              r"|\b(?:rebels?|guerrill\w+|dissidents?|fighters?|terroristas?|disidentes?|narcoterroristas?|cabecillas?|combatants?|combatientes?|insurgents?)\b(?: \w+){0,3} (?:killed|dead|die[sd]?|muert[oa]s|mueren|murieron|abatid\w+|fallecid\w+)\b"
              r"|\b(?:kills?|killed|killing|mata\w*|mueren|murieron)\b(?: \w+){0,3} (?:rebels?|guerrill\w+|dissidents?|disidentes?|terroristas?|combatientes?|fighters|insurgents?)\b|\bmuert\w+ de (?:guerrill\w+|disidentes?|terroristas?)\b")


class Any:
    """Lets a function stand in for a tripwire pattern (the engine calls .search)."""

    def __init__(self, fn):
        self.fn = fn

    def search(self, text):
        return bool(self.fn(text))


def _num(s):
    return int(s) if s.isdigit() else _WORDS.get(s, 0)


def people(title, what='killed'):
    """The highest count of killed or hurt people that one headline gives, else 0."""
    t = fold(title)
    return max([_num(m.group(1)) for rx in _RX[what] for m in rx.finditer(t)] or [0])


def by_army(title):
    """True for a strike by the state, or when the dead are fighters."""
    return bool(_BY_ARMY.search(fold(title)))


def is_attack(title):
    t = fold(title)
    return bool(_ATTACK.search(t)) and not (_NOT_ATTACK.search(t) or _OLD.search(t) or _TOTAL.search(t) or _LIST.search(t) or _BY_ARMY.search(t))


def mass_casualty(title):
    """One attack with 5 or more killed, or 20 or more hurt."""
    return is_attack(title) and (people(title, 'killed') >= MASS_KILLED or people(title, 'hurt') >= MASS_HURT)


def attack_days(items, now, when, days=7):
    """(days with a reported attack, outlets) in the last `days` days.
    `items` are (article, headline) pairs, `when` reads an article's date."""
    seen, outlets = set(), set()
    for a, t in items:
        d = when(a)
        if d is None or d > now + timedelta(hours=2) or now - d > timedelta(days=days) or not is_attack(t):
            continue
        seen.add(min(d, now).date())
        outlets.add(str(a.get('outlet') or a.get('source') or '').strip().lower())
    outlets.discard('')
    return sorted(seen), sorted(outlets)
