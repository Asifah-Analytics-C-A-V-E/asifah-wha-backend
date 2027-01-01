"""
nicaragua_watch.py -- Asifah Analytics -- WHA backend
v1.0.0 -- 1 January 2027

TWO READS THAT SET NO LEVEL

1. THE SUCCESSION WATCH, in six steps from 0 to 5
     0 seen        Daniel Ortega appeared in public in the last 30 days
     1 missing     30 days or more without a public appearance
     2 moves       posts, arrests or titles move inside the circle
     3 handover    he died or left, and Rosario Murillo rules alone
     4 contested   the army refuses, commanders are arrested, or two people claim power
     5 force       armed units shoot at each other, or a coup
   Steps 3, 4 and 5 come from nicaragua_hold.py, with its two-outlet rule. A message with his
   signature, an old video or a photo is not a public appearance.

2. THE WORDS, AND THE SILENCE
   Each time a friend was hit in 2025 and 2026, Managua said less. So a day when Managua names
   Washington again is news, and so is its silence. For each day with enough reports:
     named    Murillo, Ortega or their government attack the United States by name
     hinted   they attack an "empire" or "aggressors" and name nobody
     missing  they speak, and say nothing of it
   And what US officials say about Nicaragua, in three steps: prisoners, warnings, force.
   Each count stands beside the country's own usual pace. The record starts on the day of the
   first scan. Before ten days of it, the page says so and gives no usual pace.

It reads headlines that the scan already has. No fetch, no AI call.
Redis: nicaragua:succession, nicaragua:words (60 days).

COPYRIGHT (c) 2025-2027 Asifah Analytics. All rights reserved.
"""

import re
from datetime import date, datetime, timedelta, timezone

import nicaragua_hold as H
from haiti_hold import _headline

__version__ = '1.0.0'

KEY_SEEN, KEY_WORDS = 'nicaragua:succession', 'nicaragua:words'
# Infobae Dec 29 2026, IntelliNews Dec 15 2026, Havana Times Dec 30 2026.
LAST_SEEN, LAST_SEEN_SOURCE = '2026-11-09', 'press reports of December 2026'
RECORD_DAYS, RECORD_SPAN = 68, 'September 2 to November 9, 2026'
# The moves of December 2026: an aviation post and river transport left army hands (Infobae, Dec 19 2026).
CIRCLE_SINCE, CIRCLE_NOTE = '2026-12-19', 'In December 2026 the government took an aviation post and river transport away from the army.'
CIRCLE_KEEP_DAYS, MISSING_DAYS, KEEP_DAYS, READY_DAYS, ENOUGH = 60, 30, 60, 10, 5
TTL = 24 * 400

_c = H._c
_ORT = r"\b(?:daniel )?ortega\b"
_SEEN = [_c(_ORT + r".{0,25}?\b(?:re-?appears?|re-?appeared|resurfaces?|resurfaced|(?:is |was )?seen in public|makes? (?:a |his first )?public appearance|attends?|attended|presides?|presided|reaparece|reaparecio|aparece en publico|aparecio en publico|encabeza|encabezo|preside|presidio|asiste|asistio)\b"),
         _c(r"\b(?:reaparece|reaparecio|reaparicion de|reappearance of)\b.{0,25}?" + _ORT)]
_NOT_SEEN = _c(r"\?|\b(?:without|not|never|no|sin|nunca|dias|days|semanas|weeks|mensaje|message|letter|carta|firma\w*|signed?|video de archivo|foto\w*|photo\w*|audio|llamada|phone|by phone|rumou?r\w*|could|podria|will|should|would|until|hasta|murillo (?:dice|says)|laureano|humberto|202[0-5]|aniversario de la muerte)\b")
_MOVES = [_c(r"\b(?:murillo|ortega|regimen|regime|gobierno|government|dictadura|nicaragu\w*)\b.{0,60}?\b(?:takes? away|strips?|stripped|removes?|removed|dismiss\w*|sacks?|sacked|purg\w+|fires|fired|destituy\w+|destitui\w+|quita\w*|quito|resta|arrebata\w*|releva\w*|aparta\w*|cesa|ceso|remueve\w*|removio)\b.{0,60}?\b(?:army|military|general\w*|commander\w*|officers?|minister|chief|ejercito|militar\w*|comandante\w*|jefe\w*|ministr\w*|poder)\b"),
          _c(r"\blaureano\b.{0,50}?\b(?:named|appointed|promoted|becomes|nombrad\w+|designad\w+|ascend\w+|asume|nuevo cargo)\b"),
          _c(r"\b(?:arrest\w*|detien\w+|detenid\w+|detain\w*)\b.{0,40}?\b(?:doctors?|medicos?|escoltas?|bodyguards?|security chief|jefe de seguridad)\b.{0,40}?\b(?:ortega|murillo)\b")]
STEPS = (
    ('seen', 'Seen', 'Ortega appeared in public in the last 30 days.', None),
    ('missing', 'Missing', 'Ortega was not seen in public for 30 days or more.', None),
    ('moves', 'Moves inside the circle', 'Posts move, officers or doctors are arrested, or a son gets a new title.', 2),
    ('handover', 'Handover', 'Ortega died or left. Murillo rules alone.', 2),
    ('contested', 'Contested', 'The army refuses, commanders are arrested, or two people claim power.', 3),
    ('force', 'Force', 'Armed units shoot at each other, or there is a coup.', 4),
)


def seen(title):
    """A headline that reports Ortega in public, as a fact."""
    t = re.sub(r"\b(?:tras|despues de|after|for the first time in)\b.{0,20}?\b(?:dias|days|semanas|weeks|meses|months)\b(?: de ausencia| of absence| sin aparecer)?", ' ', H._clean(title))
    return any(rx.search(t) for rx in _SEEN) and not _NOT_SEEN.search(t) and not H._NOT_ORTEGA.search(t) and not re.search(r"\b(?:jenna|amancio|brian|luis)\b", t)


def moves(title):
    t = H._clean(title)
    return bool(H._HERE.search(t)) and any(rx.search(t) for rx in _MOVES) and not (H._DENY.search(t) or re.search(r"\b(?:could|might|podria|would)\b", t) or H.fallen(title))


def _news(articles):
    return [(a, _headline(a)) for a in articles or [] if isinstance(a, dict) and not H._social(a)]


def succession(articles, info, redis_get, redis_set, now=None):
    """Which step we are on, and since when Ortega was last seen in public."""
    now = now or datetime.now(timezone.utc)
    record = redis_get(KEY_SEEN)
    record = dict(record) if isinstance(record, dict) else {}
    last, source, item = record.get('last_seen') or LAST_SEEN, record.get('source') or LAST_SEEN_SOURCE, record.get('item')
    rows = _news(articles)
    hit = H._backed([a for a, t in rows if seen(t)], now)
    if hit and hit[0].date().isoformat() > last:
        last, source, item = hit[0].date().isoformat(), ', '.join(hit[2][:3]), H._item(hit[1], hit[0])
    circle = record.get('circle') if isinstance(record.get('circle'), dict) else {'since': CIRCLE_SINCE, 'last': CIRCLE_SINCE, 'note': CIRCLE_NOTE, 'item': None}
    hit = H._backed([a for a, t in rows if moves(t)], now)
    if hit and hit[0].date().isoformat() >= str(circle.get('last')):
        circle = {'since': hit[0].date().isoformat(), 'last': hit[0].date().isoformat(), 'note': 'Two or more outlets report a move inside the circle of power.', 'item': H._item(hit[1], hit[0])}
    redis_set(KEY_SEEN, {'last_seen': last, 'source': source, 'item': item, 'circle': circle}, TTL)
    day = now.date()
    unseen = max(0, (day - date.fromisoformat(last)).days)
    moving = (day - date.fromisoformat(str(circle['last']))).days <= CIRCLE_KEEP_DAYS
    live = {e['id'] for e in info.get('events') or []}
    step = (5 if live & {'shooting', 'civil', 'fallen'} else 4 if live & {'contested', 'arrests'} else 3 if info.get('handover') else 2 if moving else 1 if unseen >= MISSING_DAYS else 0)
    return {
        'version': __version__, 'step': step, 'step_id': STEPS[step][0], 'step_name': STEPS[step][1],
        'steps': [{'n': i, 'id': k, 'name': n, 'what': w, 'level_alone': lv, 'now': i == step} for i, (k, n, w, lv) in enumerate(STEPS)],
        'last_seen': last, 'last_seen_source': source, 'last_seen_item': item, 'days_unseen': None if info.get('handover') else unseen,
        'missing': unseen >= MISSING_DAYS, 'record_days': RECORD_DAYS, 'record_span': RECORD_SPAN, 'past_record': unseen > RECORD_DAYS,
        'circle': dict(circle, active=moving), 'handover': info.get('handover'), 'unconfirmed': info.get('unconfirmed') or [],
        'line': _line(step, last, unseen, info),
        'rule': 'A report that Ortega died moves nothing until an official word stands in two outlets, or two major news agencies report it.',
    }


def _say_day(iso):
    d = date.fromisoformat(iso)
    return '%s %d, %d' % (d.strftime('%B'), d.day, d.year)


def _line(step, last, unseen, info):
    gone = 'Ortega was last seen in public on %s, %d days ago.' % (_say_day(last), unseen)
    if step == 5:
        return 'Step 5 of 5: armed force decides who rules Nicaragua.'
    if step == 4:
        return 'Step 4 of 5: it is contested who rules Nicaragua.'
    if step == 3:
        return 'Step 3 of 5: %s The army has not contested it.' % info['handover'].get('say', '')
    if step == 2:
        return 'Step 2 of 5: the circle around Ortega and Murillo is moving. ' + gone
    return ('Step 1 of 5: ' if step else 'Step 0 of 5: ') + gone


# ── words ───────────────────────────────────────────────────────────────
_VOICE = r"(?:\bmurillo\b|\b(?:daniel )?ortega\b|\bmanagua\b|\bnicaragua\b|\bregimen\b|\bdictadura\b|\bgobierno de nicaragua\b|\bcancilleria\b)"
_ATTACKS = r"(?:\bcondemn\w*|\baccus\w*|\bslam\w*|\bblast(?:s|ed)\b|\bdenounc\w*|\bdefi(?:es|ed)\b|\bcalls?\b|\brejects?\b|\battacks?\b|\bcondena\w*|\bacusa\w*|\barremet\w*|\bdenuncia\w*|\brechaza\w*|\brepudia\w*|\bcritica\w*|\btilda\w*|\bllama\b|\bataca\b|\bcarga contra\b|\bdesafia\w*|\bculpa\w*|\bexige\w*)"
_NAMED = _c(_VOICE + r".{0,40}?" + _ATTACKS + r".{0,60}?(?:" + H._USA[3:-1] + r"|\byanquis?\b|\bgringos?\b|\byankees?\b)")
_HINT = _c(_VOICE + r".{0,90}?\b(?:imperi\w*|empires?|potencias? (?:agresoras?|ofensivas?)|aggressive powers?|offensive powers?|agresores|aggressors|invasores|invaders|vendepatrias?|neocolon\w*)\b")
# "Nicaragua avoids naming the US" is a report of silence, and a critic's words are not Managua's.
_NOT_VOICE = _c(r"\b(?:avoids?|without naming|sin nombrar|sin mencionar|no menciona|evita\w*|silen\w+|bajan? el tono|calla\w*|exile\w*|exiliad\w*|opposition|opositor\w*|oposicion|analyst\w*|analista\w*)\b|\?")
_SPEAKS = _c(r"\b(?:murillo|ortega|gobierno de nicaragua|regimen|nicaraguan government)\b.{0,40}?\b(?:says?|said|announc\w*|sends?|condemn\w*|accus\w*|dice|dijo|anuncia\w*|asegura\w*|afirma\w*|envia|saluda\w*|agradece\w*|expresa\w*|condena\w*|acusa\w*|denuncia\w*|llama\w*|celebra\w*|inform\w*)\b|"
             # Murillo's daily address, and the verbs the press uses for it
             r"\bmurillo en multinoticias\b|\b(?:murillo|ortega|regimen|dictadura|gobierno de nicaragua)\b.{0,40}?\b(?:habla\w* (?:de|sobre)|hablo (?:de|sobre)|se refiri\w+|se refiere|rompe\w* (?:el|su) silencio|rompio (?:el|su) silencio|(?:breaks?|broke) (?:its |her |his |the )?silence|se solidariz\w*|emite\w*|emitio|respald\w*|speaks? (?:about|of)|spoke (?:about|of))\b|"
             r"^nicaragua (?:respalda|condena|exige|rechaza|expresa|saluda|agradece|denuncia|condemns|rejects|backs|supports|demands)\b")
_US_TALKS = H._OFFICIAL
_PRISON = _c(_US_TALKS + r".{0,90}?\b(?:free|release|liberar|liberacion|liberen|excarcel\w*)\b.{0,50}?\b(?:prisoners?|pres[oa]s|detain\w*|detenid\w*)\b|" + _US_TALKS + r".{0,60}?\b(?:sanction\w*|sanciona\w*|sanciones|visas?|accountab\w*|cuentas)\b")
_OPTIONS = _c(_US_TALKS + r".{0,60}?\b(?:consequences|consecuencias|patience|paciencia|next steps|ultimatum|deadline|plazo)\b")
_SUCCESSION_WORDS = _c(r"\b(?:sucesion|succession|successor|sucesora?|salud de(?:l dictador)?(?: daniel)? ortega|ortega's (?:health|illness)|laureano|halleslevens|aviles|post-?ortega|despues de ortega|after ortega)\b")
_FOREIGN_ARMS = _c(r"\b(?:punta huete|russian (?:troops|military|advisers|soldiers)|tropas rusas|militares rusos|asesores (?:militares )?rusos|base (?:militar )?(?:rusa|china)|(?:russian|chinese) (?:military )?base|tropas extranjeras|foreign troops|corinto|centro de (?:espionaje|adiestramiento))\b")
COUNTS = ('named', 'hinted', 'speaks', 'us_prisoners', 'us_options', 'us_force', 'succession', 'foreign_arms')
COUNT_NAMES = {'named': 'Managua names the United States', 'hinted': 'Managua hints at it', 'speaks': 'Managua speaks', 'us_prisoners': 'US officials on prisoners and sanctions',
               'us_options': 'US officials on warnings and deadlines', 'us_force': 'US officials on force', 'succession': 'who comes after Ortega', 'foreign_arms': 'foreign troops and bases'}


def kinds(title):
    """Which word patterns one headline carries. Pure."""
    t = H._clean(title)
    out = set()
    if not H._HERE.search(t):
        return out
    if not _NOT_VOICE.search(t):
        if _NAMED.search(t):
            out.add('named')
        elif _HINT.search(t):
            out.add('hinted')
    if out or _SPEAKS.search(t):
        out.add('speaks')
    if H.force(title):
        out.add('us_force')
    if not H._NO_THREAT.search(t) or re.search(r"\b(?:sanction|sancion|visa)\w*\b", t):
        if _OPTIONS.search(t):
            out.add('us_options')
        elif 'named' not in out and _PRISON.search(t):
            out.add('us_prisoners')
    if _SUCCESSION_WORDS.search(t):
        out.add('succession')
    if _FOREIGN_ARMS.search(t):
        out.add('foreign_arms')
    return out


def words(articles, redis_get, redis_set, now=None):
    """Today's words against the usual pace, and how long Managua has not named Washington."""
    import banner_gate
    now = now or datetime.now(timezone.utc)
    record = redis_get(KEY_WORDS)
    days = dict((record or {}).get('days') or {}) if isinstance(record, dict) else {}
    found, week, shown = {}, {k: 0 for k in COUNTS}, {k: [] for k in COUNTS}
    for a, t in _news(articles):
        if not banner_gate.is_fresh(a, 7 * 24, now):
            continue
        when = min(banner_gate._item_time(a), now)
        d = found.setdefault(when.date().isoformat(), dict({k: 0 for k in COUNTS}, read=0))
        d['read'] += 1
        for k in kinds(t):
            d[k] += 1
            week[k] += 1
            shown[k].append((when, a))
    for d, row in found.items():                     # a later scan reads more of the same day: keep the larger count
        old = days.get(d) or {}
        days[d] = {k: max(int(old.get(k) or 0), v) for k, v in row.items()}
    edge = (now.date() - timedelta(days=KEEP_DAYS)).isoformat()
    days = {d: r for d, r in days.items() if d >= edge}
    first = min(days) if days else now.date().isoformat()
    started = (record or {}).get('started') if isinstance(record, dict) else None
    started = started or now.date().isoformat()
    named_last = max([d for d, r in days.items() if r.get('named')] + [str((record or {}).get('named_last') or '') if isinstance(record, dict) else ''])
    redis_set(KEY_WORDS, {'days': days, 'started': started, 'named_last': named_last}, TTL)
    whole = [d for d, r in days.items() if int(r.get('read') or 0) >= ENOUGH]
    ready = len(whole) >= READY_DAYS
    usual = {k: round(7.0 * sum(int(days[d].get(k) or 0) for d in whole) / len(whole), 1) if ready else None for k in COUNTS}
    read = sum(r['read'] for r in found.values())
    state = 'unread' if read < ENOUGH else 'named' if week['named'] else 'hinted' if week['hinted'] else 'missing'
    say = {'unread': 'Too few reports were read this week to say how Managua speaks about Washington. Unread is not silent.',
           'named': 'Managua attacked the United States by name this week. After a year of careful words, that is news.',
           'hinted': 'This week Managua attacked an unnamed power. It did not name the United States.',
           'missing': 'In the reports read this week, Managua did not attack the United States, by name or by hint.'}[state]
    us_step = 3 if week['us_force'] else 2 if week['us_options'] else 1 if week['us_prisoners'] else 0
    return {
        'version': __version__, 'state': state, 'say': say, 'named_last': named_last or None, 'counting_since': started, 'first_day': first,
        'days_since_named': (now.date() - date.fromisoformat(named_last)).days if named_last else None,
        'us_step': us_step, 'us_steps': ['No US official named Nicaragua this week', 'Prisoners and sanctions', 'Warnings and deadlines', 'Force, or "all options"'],
        'us_say': ('No headline read this week has a US official who speaks about Nicaragua.', 'US officials speak of prisoners and sanctions.',
                   'US officials speak of consequences or a deadline. That is one step below force.', 'A US official spoke of force or of "all options" this week. Two outlets make it L3.')[us_step],
        'week': week, 'usual_week': usual, 'ready': ready, 'days_read': len(whole), 'days_needed': READY_DAYS, 'names': COUNT_NAMES, 'read': read,
        'above_usual': [k for k in COUNTS if ready and week[k] >= 3 and week[k] >= 2 * max(usual[k] or 0, 1)],
        'examples': {k: [{'title': str(a.get('title') or '')[:200], 'url': str(a.get('url') or ''), 'source': str(a.get('source') or '')} for _, a in sorted(v, key=lambda x: x[0], reverse=True)[:3]] for k, v in shown.items() if v},
        'note': 'Counted from headlines, from %s on.%s' % (_say_day(started), '' if ready else ' The usual pace shows after %d days with enough reports. So far: %d.' % (READY_DAYS, len(whole))),
    }
