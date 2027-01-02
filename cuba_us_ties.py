"""
cuba_us_ties.py -- Asifah Analytics -- the diplomatic ties between Cuba and the US, as one live state
v1.0.0 -- 28 December 2026
v1.1.0 -- 28 December 2026 -- the reports behind the break and the flights go along with the lines

THE QUESTION
  Did Cuba or the US break off diplomatic ties? What does that mean in Cuba, in the region and in the world?

THE RULE
  * Two or more news outlets must report the break in a headline. Cuba's state media and social posts
    do not count. A threat, a call, a question or a story about 1961 or 2015 does not count.
  * Each part needs its own two outlets: the break, the order to the diplomats, the stop of the flights
    that return Cuban migrants, and the country that speaks for each side. A part with one outlet is not shown.
  * It ends when two outlets report that the ties are back. The flights line ends when two outlets
    report that the flights are back.
  * It fades. For a week it is a full text. After that it is one dated sentence, because a break stays true
    when the news moves on. When no headline has named the break for 60 days, the sentence goes too.

IT CHANGES NO LEVEL. The state is saved with Cuba's own result, and the US page reads it from there.
No fetch, no AI call, no date and no quote typed in.
"""

import re
from datetime import datetime, timedelta, timezone

import us_lead_story

__version__ = '1.1.2'          # the day is the day in Washington

KEY = 'cuba:us_ties'                     # the saved state: it must outlive the headlines
KEEP_SECONDS = 90 * 24 * 3600
FULL_DAYS, SILENT_DAYS = 7, 60

_CUBA = r"(?:\bcub(?:a|an|ans|ano|anos|ana|anas)\b|\bhavana\b|\bla habana\b|\bdiaz-canel\b|\bbruno rodriguez\b|\bкуб\w*|\bгаван\w*|古巴)"
_US = (r"(?:\bu\. ?s\.?(?!\w)|\bus\b|\busa\b|\bunited states\b|\bamerican\b|\bwashington\b|\btrump\b|\bee\.? ?uu\b|\beeuu\b|\beua\b|\beu\b|\bestados unidos\b|"
       r"\bestadounidens\w+|\bnorteamerican\w+|\bсша\b|\bамерик\w+|美国|美)")
_TIES = r"(?:ties|relations(?:hips?|hip)?|links|relaciones?|lazos|vinculos|nexos|relacoes)"
# Only words that belong to "ties": "cuts all remaining diplomatic ties", never "breaks its silence on ties".
_MID = (r"(?: (?:all|any|its|their|his|the|off|remaining|last|full|formal|official|officially|formally|diplomatic\w*|consular|bilateral\w*|commercial|political|and|with|us|u\.s\.|american|cuban|"
        r"las|los|sus|todas|todos|toda|sus|relacione|diplomaticas|diplomaticos|de|as|suas|oficialmente|formalmente|consulares|y|e)){0,5}? ")
_ORG = (r"(?:compan\w+|firms?|banks?|bancos?|empresas?|airlines?|aerolineas?|universit\w+|universidad\w*|leagues?|liga|teams?|baseball|hotels?|chains?|church\w*|groups?|famil\w+|media|networks?|unions?|"
        r"businesses|investors?|artists?|cities|city|(?<!united )states|farmers|cruise|clubs?|federation|band|star|singer|actor|player\w*)")
_CUT = re.compile(
    r"\b(?:sever(?:s|ed|ing)?|cuts?|cutting|breaks?|broke|breaking|broken|ends?|ended|ending|ruptur(?:es|ed))(?: off)?" + _MID + _TIES + r"\b|"
    r"\b(?:severance|rupture|break|end|severing)(?: \w+){0,3}? (?:of|in|off|with)" + _MID + r"?" + _TIES + r"\b|"
    r"\b(?:romp(?:e|en|io|ieron|er|iendo)|cort(?:a|an|o|aron)|quiebra)" + _MID + r"?" + _TIES + r"\b|\b(?:ruptura|rompimiento|quiebre|corte) (?:de|en|das|de las|de sus)" + _MID + r"?" + _TIES + r"\b|"
    r"\bрасторг\w+|\b(?:разрыв\w*|разорв\w+|разрыва\w+|прекра\w+) (?:\w+ ){0,3}(?:отношени\w+|дипотношени\w+)|断交|断绝(?:外交)?关系")
_BACK = re.compile(
    r"\b(?:restor(?:e|es|ed|ing)|resum(?:e|es|ed|ing)|re-?establish(?:es|ed|ing)?|renew(?:s|ed)?|reopen(?:s|ed)?|normali[sz]e[sd]?)" + _MID + r"(?:" + _TIES + r"|embass(?:y|ies))\b|"
    r"\b(?:restablec\w+|reanud\w+|retom\w+|reabr\w+|normaliz\w+)" + _MID + r"?(?:" + _TIES + r"|embajadas?)\b|восстан\w+ (?:\w+ ){0,3}(?:отношени\w+|дипотношени\w+)|恢复(?:外交)?关系")
_OUT = re.compile(
    r"\b(?:orders?|ordered|tells?|told|expels?|expelled|expelling|kicks?|throws?|gives?|asks?|says?|must|to|have to|will have to)\b(?: [\w.'\u2019-]+){0,6}? (?:diplomats?|diplomatic (?:staff|personnel|corps)|embassy (?:staff|personnel))\b(?: [\w'\u2019-]+){0,4}? (?:out|leave|depart|go|expelled|home)\b|"
    r"\b(?:expels?|expelled|expelling|expulsion of|kicks? out|throws? out)\b(?: [\w.'\u2019-]+){0,3}? (?:diplomats?|diplomatic (?:staff|personnel|corps)|embassy (?:staff|personnel))\b|"
    r"\bdiplomats?(?: [\w'\u2019-]+){0,3}? (?:must|have to|told to|ordered to|to|will) (?:leave|depart)\b|"
    r"\b(?:expuls\w+|ech\w+ a|saca\w*|ordena\w*|ordeno|exige\w*|pide\w*)\b(?: [\w.'-]+){0,6}? (?:diplomatic\w+|funcionarios|personal de (?:la )?embajada|embajador\w*)\b|"
    r"\bdiplomatic\w+(?: [\w.'-]+){0,3}? (?:tendran que|deben|deberan|debera|tiene\w* que) (?:abandonar|salir|irse|dejar)\b|\b(?:salida|expulsion) (?:de|del) (?:los |las )?(?:\w+ ){0,3}?(?:diplomatic\w+|personal diplomatico)\b|"
    r"\bвысыла\w+|\bвысл\w+ (?:\w+ )?дипломат\w*")
_NOT_YET = re.compile(
    r"\b(?:could|would|will|may|might|if|whether|threat\w*|warns?|warned|consider\w*|weigh\w*|mulls?|ponders?|urges?|urged|calls? (?:for|on)|demands?|should|wants?|asks? \w+ to (?:cut|break|sever)|on (?:the )?(?:verge|brink)|risks?|fears?|close to|"
    r"podria\w*|puede\w*|amenaz\w*|advierte\w*|si|considera\w*|evalua\w*|estudia\w*|pide\w* (?:romper|cortar)|insta\w*|exige\w* (?:romper|cortar)|deberia\w*|al borde|a punto de|"
    r"not|never|no|denies|denied|rules? out|refuses?|without|niega\w*|descarta\w*|sin|may yet|мож\w+|грозит|угрожа\w+)\b|[?\u00bf\uff1f]")
_OLD = re.compile(r"\b(?:19\d\d|20[01]\d|202[0-5]|eisenhower|obama|anniversar\w*|aniversario|years? (?:ago|since)|decades? ago|hace \w+ (?:anos|decadas)|history of|historia de|bay of pigs|playa giron|cold war|guerra fria|the last time|la ultima vez)\b")
# A third country that breaks ties with one of the two, or that restores them.
_OTHERS = (r"\b(?:venezuela|caracas|nicaragua|managua|bolivia|colombia|ecuador|peru|chile|argentina|mexico|brazil|brasil|honduras|panama|paraguay|uruguay|costa rica|guatemala|el salvador|haiti|jamaica|canada|spain|espana|"
           r"russia|rusia|moscow|china|beijing|iran|tehran|north korea|corea del norte|israel|ukraine|ucrania|germany|alemania|france|francia|turkey|turquia|south africa|sudafrica|algeria|argelia|vietnam|belarus|"
           r"qatar|egypt|egipto|sweden|suecia|poland|polonia|lebanon|libano|syria|siria|iraq|irak|saudi arabia|arabia saudi\w*|uk|britain|reino unido|"
           r"countries|nations|governments|paises|gobiernos|allies|aliados|caricom|celac|alba|eu|ue|company|empresas?|airlines?|banks?|bancos?|universit\w+|church)\b")

_FLIGHT = (r"(?:(?:deportation|repatriation|migrant|migration|migratory|deportee|removal|return)(?:[- ]\w+)? flights?|flights? (?:that |which )?(?:return\w*|carry\w*|deport\w*|repatriat\w*|of|for|with|bringing) (?:\w+ ){0,3}?(?:cubans?|migrants?|deportees|deported)|"
           r"(?:deportations?|repatriations?) (?:flights?|of cubans|from (?:the )?(?:us\b|u\.s\.|united states))|"
           r"vuelos? (?:de |con |para )?(?:\w+ ){0,3}?(?:deportacion\w*|deportad\w+|repatriacion|repatriad\w+|devolucion|devuelt\w+|retorno|migra\w+)|deportaciones? (?:de cubanos|desde))")
_STOP = r"(?:suspend(?:s|ed|ing)?|cancel(?:s|ed|led|ling|ing)?|halt(?:s|ed|ing)?|stop(?:s|ped|ping)?|end(?:s|ed|ing)?|freez(?:es|ing)|froze|paus(?:es|ed|ing)|suspend(?:e|en|io|ieron|er|iendo)|suspension|cancel(?:a|an|o|aron|acion)|deten(?:e|dra)|interrump\w+|paraliz\w+|no longer accept\w*)"
_START = r"(?:resum(?:e|es|ed|ing|ption)|restart(?:s|ed|ing)?|reanud\w+|reinici\w+|accepts? again)"
_NO_FLIGHT = re.compile(_STOP + r"\b(?: (?:of|off|to|the|all|its|los|las|de|a|todos|sus|also|receiving|accepting|recibir|la|recepcion)\b| [\w'\u2019-]+){0,5}? " + _FLIGHT + r"|" + _FLIGHT + r"(?: [\w'\u2019-]+){0,4}? " + _STOP + r"\b")
_FLIGHT_BACK = re.compile(_START + r"\b(?: [\w'\u2019-]+){0,5}? " + _FLIGHT + r"|" + _FLIGHT + r"(?: [\w'\u2019-]+){0,3}? " + _START + r"\b")

# The country that speaks for one side ("protecting power"). It is named only when two outlets name the same one.
_SPEAKERS = {'Switzerland': r"switzerland|swiss|suiza|suizo", 'Sweden': r"sweden|swedish|suecia", 'Norway': r"norway|norwegian|noruega", 'Mexico': r"mexico|mexican\w*",
             'Qatar': r"qatar\w*|catar", 'Canada': r"canada|canadian|canadiens\w*", 'Spain': r"spain|spanish|espana", 'the Czech Republic': r"czech\w*|chec[oa]\w*",
             'Brazil': r"brazil\w*|brasil\w*", 'the Vatican': r"vatican\w*|holy see|santa sede", 'Oman': r"oman\w*", 'Pakistan': r"pakistan\w*"}
_SPEAKS = r"(?:represents?|represented|representing|represent|look(?:s|ing)? after|protecting power|handles?|takes? over|hosts?|representa\w*|represente|potencia protectora|asum\w+|se encarga\w*|custodia\w*)"
_INTERESTS = {'US': r"(?:(?:u\.s\.|us|american|washington(?:'s|\u2019s)?) (?:interests|affairs)|(?:the )?(?:us|united states) in (?:cuba|havana)|intereses (?:de (?:ee\.? ?uu\.?|eeuu|estados unidos|washington)|estadounidenses|norteamericanos))",
              'Cuba': r"(?:(?:cuban|cuba(?:'s|\u2019s)|havana(?:'s|\u2019s)) (?:interests|affairs)|cuba in (?:washington|the (?:us|united states))|intereses (?:de cuba|cubanos|de la habana))"}


def _parts(t):
    return [p for p in re.split(r"\s[|\u2013\u2014]\s|\s-\s|[;:]|(?<=\w\w[.?!]) ", t) if p.strip()]


def _clause(before):
    """The words from the last "as", "after" or "that" to the verb: its own clause."""
    return re.split(r"\b(?:as|while|after|that|because|when|que|mientras|cuando|porque|tras)\b", before)[-1]


def _actor(part, m):
    """'cuba' or 'us': who does it. None when a third country does, or when it is about other ties."""
    others = _OTHERS.replace('|eu|', '|')
    # "After US strike, Cuba severs ties": the strike is not the subject.
    before = re.sub(r"^\W*(?:after|following|tras|luego de|despues de|hours after|horas despues de)\b[^,]*,", ' ', part[:m.start()])
    before = re.sub(_US + r"(?:'s|\u2019s)?(?: \w+)? (?:strikes?|attacks?|air ?strikes?|bombings?|raids?)\b", ' ', before)
    before = _clause(before)
    after = part[m.end():]
    if re.match(r" (?:of|de) ", after):                 # "ties of trust"
        return None
    if re.search(r"(?:%s|%s)(?:'s|\u2019s)? (?:\w+ )?%s\b" % (_US, _CUBA, _ORG), before):
        return None
    with_ = re.match(r"(?: (?:diplomatic\w*|oficialmente|formalmente|officially))?[,\u201d\"]? ?(with|con|com|to|entre|between|\u0441)\b (?:the |los |el |la |both )?(.{1,60})", after)
    near = re.split(r"\b(?:after|tras|as|following|amid|over|en respuesta|despues|because|por)\b", with_.group(2))[0] if with_ else ''
    if with_:
        if not re.search(r"^\W*(?:\w+ )?(?:%s|%s)" % (_US, _CUBA), near) or re.search(others, near) or re.search(r"\b" + _ORG + r"\b", near):
            return None
        if with_.group(1) in ('between', 'entre') and not (re.search(_US, near) and re.search(_CUBA, near)):
            return None
    named = sorted([(x.start(), who) for who, rx in (('cuba', _CUBA), ('us', _US), ('other', others)) for x in re.finditer(rx, before)])
    if named:
        # "Cuba and Nicaragua break ties with the US" is Cuba's act too. "Cuba's ally Russia cuts ties" is not.
        first, last = named[0][1], named[-1]
        if first == 'other' and not (with_ and with_.group(1) in ('between', 'entre')):
            return None
        if first != 'other' and last[1] == 'other' and not re.search(r"(?:,|\band|\by|\be|&)\s+(?:the )?$", before[:last[0]]):
            return None
        return 'us' if first == 'us' else 'cuba'
    if re.search(_US, near):
        return 'cuba'
    if re.search(_CUBA, near):
        return 'us'
    return 'cuba' if re.search(_CUBA, after) else None


def headline(t):
    """What one folded headline reports: a set of 'cut:cuba', 'cut:us', 'out', 'back'."""
    out = set()
    if not re.search(_CUBA, t) or not re.search(_US, t) or _OLD.search(t):
        return out
    for part in _parts(t):
        m = _CUT.search(part)
        if m and not _NOT_YET.search(_clause(part[:m.start()]) + m.group(0)) and not re.search(r"[?\uff1f]", part):
            who = _actor(part, m)
            if who:
                out.add('cut:' + who)
        b = _BACK.search(part)
        if b and not _NOT_YET.search(part) and not re.search(_OTHERS.replace('|eu|', '|'), part) and not re.search(r"\b(?:talks?|to|dialogo|para)\b", part[:b.start()]):
            out.add('back')
        o = _OUT.search(part)
        if o and not re.search(r"\b(?:not|no|never|could|may|might|threat\w*|if|podria|amenaz\w*|si)\b", part[:o.end()]) and re.search(_US, part):
            # "US orders its diplomats to leave Cuba" is Washington's own order.
            lead = re.search(_US, part), re.search(_CUBA, part[:o.start()] + ' ')
            own = lead[0] and lead[0].start() < 3 and not lead[1] and re.search(r"\b(?:orders?|ordered|tells?|told|ordena\w*|ordeno|pide\w*)\b", part[:o.end()])
            cubans = re.search(r"\b(?:cuban diplomats?|cuban embassy|diplomatic\w+ cuban\w+|embajada cubana|cuba(?:'s|\u2019s) diplomats?)\b", part)
            if (not own or 'cut:cuba' in out) and not cubans and not re.search(_OTHERS.replace('|eu|', '|'), part[:o.start()]):
                out.add('out')
    return out


_WASHINGTON = r"(?:" + _US + r"|\bstate department\b|\bpentagon\b|\brubio\b|\bwhite house\b|\bdepartamento de estado\b|\bcasa blanca\b)"
_SHUT = re.compile(r"\b(?:orders?|ordered|closes?|closed|shuts?|ordena\w*|ordeno|cierra\w*|cerro|clausur\w+)\b(?: [\w.'\u2019-]+){0,5}? (?:" + _US + r"(?: [\w'\u2019-]+)? embassy\b(?!\W+(?:staff|personnel|to (?:stay|remain|open)))"
                   r"|embassy of the (?:us|united states)\b|embajada (?:\w+ ){0,3}?" + _US + r")")


def cuba_order(t):
    """What Havana itself orders in one folded headline: 'out' (US diplomats must leave), 'shut' (the US embassy must close) or ''.
    An order from Washington, a threat, a question and another country's embassy give ''."""
    if not re.search(_CUBA, t) or not re.search(_US, t) or _OLD.search(t):
        return ''
    said = headline(t)
    if 'out' in said and 'cut:cuba' in said:
        return 'out'
    for part in _parts(t):
        for kind, rx in (('out', _OUT), ('shut', _SHUT)):
            m = rx.search(part)
            if not m or '?' in part or (kind == 'out' and 'out' not in said):
                continue
            before = re.sub(_US + r"(?:'s|\u2019s)?(?: \w+)? (?:strikes?|attacks?|air ?strikes?|bombings?|raids?)\b", ' ', part[:m.start()])
            named = sorted([(x.start(), who) for who, rx2 in (('cuba', _CUBA), ('us', _WASHINGTON), ('other', _OTHERS.replace('|eu|', '|'))) for x in re.finditer(rx2, before)])
            if named and named[-1][1] == 'cuba' and not _NOT_YET.search(_clause(before)):
                return kind
    return ''


def flights(text):
    """'stop', 'back' or '' for the flights that return Cuban migrants from the US. text: folded headline and summary."""
    for s in re.split(r"[.;|](?=\s|$)|\s-\s", text):
        if not re.search(_CUBA, s) and not re.search(_CUBA, text):
            continue
        if _OLD.search(s) or re.search(r"\b(?:could|may|might|would|threat\w*|if|podria\w*|amenaz\w*|not|venezuela\w*|nicaragua\w*|haiti\w*|honduras)\b", s):
            continue
        if _FLIGHT_BACK.search(s):
            return 'back'
        m = _NO_FLIGHT.search(s)
        # "The US suspends deportation flights to Cuba" is another act, by another side.
        if m and not re.search(r"^\W*(?:the )?(?:us|u\.s\.|united states|trump|washington|ice|dhs|judge|eeuu|ee\.? ?uu\.?|estados unidos|juez)\b(?! diplom)", s.strip()):
            return 'stop'
    return ''


def speakers(t):
    """[(side, country)] when a folded headline names the country that speaks for one side."""
    if not re.search(_CUBA, t) or _OLD.search(t) or re.search(r"\b(?:could|may|might|would|until|once|podria\w*|offers?|ofrece\w*|asks?|pide\w*)\b|[?]", t) or not re.search(_SPEAKS, t):
        return []
    return [(side, name) for side, rx in _INTERESTS.items() if re.search(rx, t) for name, c in _SPEAKERS.items() if re.search(r"\b(?:%s)\b" % c, t)]


def _time(v):
    try:
        t = v if isinstance(v, datetime) else datetime.fromisoformat(str(v).replace('Z', '+00:00'))
        return t if t.tzinfo else t.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def _first(rows):
    """The first report that a second outlet joins within a day, or None. rows: [(when, outlet)]."""
    rows = sorted(rows)
    return next((d for d, o in rows if any(o2 != o and timedelta(0) <= d2 - d <= timedelta(days=1) for d2, o2 in rows)), None)


def _reports(rows, most=3):
    """The newest report of each outlet, as links for a reader: [{'title', 'outlet', 'url', 'when'}]."""
    out = {}
    for r in sorted(rows, key=lambda r: (bool(re.search(r"\b(?:ties|relations|relaciones|flights?|vuelos)\b", r['text'])), r['when']), reverse=True):
        out.setdefault(r['outlet'], {'title': r.get('title') or '', 'outlet': r.get('name') or r['outlet'], 'url': r.get('url') or '', 'when': r['when'].isoformat()})
    return list(out.values())[:most]


def read(rows, saved=None, now=None):
    """The state from this week's headlines and the saved one, or None when there is no break.
    rows: [{'when', 'outlet', 'text' (folded headline), 'full' (folded headline and summary), 'title', 'url', 'name'}]."""
    now = now or datetime.now(timezone.utc)
    s = dict(saved) if isinstance(saved, dict) and _time(saved.get('first')) else {}
    got = {k: [] for k in ('cut:cuba', 'cut:us', 'out', 'back', 'stop', 'fly')}
    speak = {}
    for r in rows or []:
        if not r.get('when'):
            continue
        for k in headline(r['text']):
            got[k].append(r)
        f = flights(r.get('full') or r['text'])
        if f:
            got['stop' if f == 'stop' else 'fly'].append(r)
        for k in speakers(r['text']):
            speak.setdefault(k, set()).add(r['outlet'])
    pairs = lambda rs: [(r['when'], r['outlet']) for r in rs]
    cut = got['cut:cuba'] + got['cut:us']
    start = _first(pairs(cut))
    ended = _first(pairs(got['back']))
    if s and ended and ended > _time(s['first']) and not (start and start > ended):
        return None
    if start and ended and ended > start:
        return None
    if start and (not s or start - _time(s['first']) > timedelta(days=30)):          # a new break, after ties were back
        s = {'first': start.isoformat()}
    if not s:
        return None
    if start:
        who = max(('cut:cuba', 'cut:us'), key=lambda k: len({r['outlet'] for r in got[k]}))
        s['by'] = who[4:]
        best = max(got[who], key=lambda r: (bool(re.search(r"\b(?:ties|relations)\b", r['text'])), r['when']))
        s['item'] = {'title': best['title'], 'outlet': best.get('name') or best['outlet'], 'url': best['url'], 'when': best['when'].isoformat()}
        s['outlets'] = sorted({r['outlet'] for r in cut})[:8]
        s['reports'] = _reports(got[who])
    if cut:
        s['seen'] = max([r['when'] for r in cut] + [_time(s.get('seen')) or cut[0]['when']]).isoformat()
    since = _time(s['first']) - timedelta(hours=12)
    if _first(pairs(r for r in got['out'] if r['when'] >= since)):
        s['diplomats_out'] = True
    stop, fly = _first(pairs(r for r in got['stop'] if r['when'] >= since)), _first(pairs(got['fly']))
    if stop:
        s['flights_stop'] = s.get('flights_stop') or stop.isoformat()
        s['flights_reports'] = _reports([r for r in got['stop'] if r['when'] >= since])
    if fly and s.get('flights_stop') and fly > _time(s['flights_stop']):
        s.pop('flights_stop')
        s.pop('flights_reports', None)
    for (side, name), outlets in speak.items():
        if len(outlets) >= 2:
            s['speaks_for_' + side.lower()] = name
    if now - (_time(s.get('seen')) or _time(s['first'])) > timedelta(days=SILENT_DAYS):
        return None
    s.update(version=__version__, ts=now.isoformat())
    return s


def parts(s):
    """What a page shows of the state. A change here is news for the US page."""
    return {k: v for k, v in (s or {}).items() if k in ('first', 'by', 'diplomats_out', 'flights_stop', 'speaks_for_us', 'speaks_for_cuba')}


def words(s, now=None):
    """The text of the state: {'phase', 'fact', 'cuba', 'region', 'world', 'flights', 'line', 'short', 'page'}, or None."""
    if not s or not _time(s.get('first')):
        return None
    now, first = now or datetime.now(timezone.utc), _time(s['first'])
    cuba = s.get('by') != 'us'
    act = 'Cuba broke off diplomatic ties with the US' if cuba else 'The US broke off diplomatic ties with Cuba'
    day = us_lead_story.day(first)
    short = '%s on %s.' % (act, us_lead_story.day(first, year=True))
    if (now - first).days > FULL_DAYS:
        return {'phase': 'past', 'fact': short, 'short': short, 'line': 'Diplomatic ties: ' + short + ' No two outlets have reported that the ties are back.', 'page': short, 'effects': []}
    fact = 'Two or more outlets report that %s. The first reports are from %s.' % (act.replace('The US', 'the US', 1), day)
    if s.get('diplomats_out'):
        fact += ' Cuba also told US diplomats to leave.'
    in_cuba = ('In Cuba, we judge that visa work and help for US citizens at the US embassy in Havana can stop %s.' %
               ('when the diplomats leave' if s.get('diplomats_out') else 'if the embassy closes'))
    speaks = [(side, s.get('speaks_for_' + side.lower())) for side in ('US', 'Cuba')]
    named = ['%s will speak for %s' % (n[0].upper() + n[1:], 'the US in Cuba' if side == 'US' else 'Cuba in the US') for side, n in speaks if n]
    region = ('In the region, two or more outlets report that %s.' % ' and that '.join(named) if named else
              'In the region, no country is confirmed yet as the one that speaks for the US in Cuba or for Cuba in the US.')
    flight = ('Two or more outlets report that Cuba stopped the flights that return Cuban migrants from the US. We judge that this gives Cuba a way to press Washington on migration, and Florida feels it first.'
              if s.get('flights_stop') else '')
    world = ('In the world, a break in ties is not a declaration of war. We judge that a mistake between the two sides is now harder to correct, because the embassies no longer carry messages. Calls between officials can go on.')
    line = ' '.join(x for x in ('Diplomatic ties: ' + fact, in_cuba, region, world) if x)
    return {'phase': 'full', 'fact': fact, 'cuba': in_cuba, 'region': region, 'world': world, 'flights': flight, 'line': line, 'short': short,
            'page': ' '.join(x for x in (fact, 'We judge that a mistake between the two sides is now harder to correct, because the embassies no longer carry messages. Calls between officials can go on.', flight) if x),
            'effects': [act + '.'] + (['Cuba stopped the flights that return Cuban migrants from the US.'] if s.get('flights_stop') else [])}


def into_so_what(so_what, w):
    """Cuba's "So What" card: a line of its own for the break, and one for the flights. Returns a new dict."""
    if not w or not isinstance(so_what, dict):
        return so_what
    out, new = dict(so_what), [{'icon': '\U0001f91d', 'text': w['line']}]
    if w.get('flights'):
        new.append({'icon': '\u2708\ufe0f', 'text': 'Return flights: ' + w['flights']})
    old = list(so_what.get('indicators') or [])
    out['indicators'] = new + old if w['phase'] == 'full' else old + new
    return out


def effect_reports(s, w):
    """The reports behind each line that into_effects() adds, so that the regional page and its writer can name them:
    {line: [{'title', 'outlet', 'url', 'when'}]}."""
    if not s or not w:
        return {}
    found = [s.get('reports') or []] + ([s.get('flights_reports') or []] if s.get('flights_stop') else [])
    return {line: rows for line, rows in zip(w.get('effects') or [], found) if len(rows) >= 2}


def into_effects(effects, w):
    """What followed the strike, for the regional text: the break comes after the report on people killed or hurt."""
    return (effects or [])[:1] + w['effects'] + (effects or [])[1:] if w and w.get('effects') else effects


def on_us_page(result, s, now=None, at=0):
    """The US page's "So What" card: one bullet, first while it is new. Text only.
    at: how many bullets of a bigger story come before it (us_lead_story.py)."""
    ts = _time((s or {}).get('ts'))
    now = now or datetime.now(timezone.utc)
    if not ts or now - ts > timedelta(days=3) or not isinstance(result, dict):
        return result
    w = words(s, now)
    so = dict(result.get('so_what') or {})
    bullets = [b for b in so.get('bullet_points') or [] if 'No specific country' not in str(b)]
    so['bullet_points'] = (bullets[:at] + [w['page']] + bullets[at:] if w['phase'] == 'full' else bullets + [w['page']])[:8]
    result['so_what'], result['us_cuba_ties'] = so, s
    return result
