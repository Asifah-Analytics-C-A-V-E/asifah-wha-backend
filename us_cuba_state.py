"""
us_cuba_state.py -- Asifah Analytics -- a US strike on Cuba, as one live state that two pages share
v1.0.0 -- 28 December 2026

THE QUESTION
  Did the US strike Cuba, did it strike again, and is that still this week's news?

THE RULE (approved 28 December 2026)
  * Two or more outlets report a US strike on Cuba: the US reads L3 or higher.
  * Two or more outlets report a second strike, or US troops on land in Cuba: the US reads L4.
  * One outlet moves nothing. A plan, a threat, a vote or a denial moves nothing.

WHEN IT STEPS DOWN, by itself
  * L4 goes back to L3 when fewer than two outlets report the second strike or the landing in
    the last eight days.
  * L3 ends when fewer than two outlets report the strike in the last eight days. The level is
    then the one that the scan of US rhetoric gives.
  * An answer from Cuba's scan that is older than three days moves nothing.

HOW IT WORKS
  The Cuba tracker reads the headlines (cuba_us_acts.py) and calls read(). The answer is saved with
  Cuba's own result. The US tracker calls floor() and lead(). It reads the reported ACT, never
  Cuba's level, because no country's level lifts another country's level.

  A second strike counts when the headline says so ("strikes Cuba again", "second wave") and the
  report is at least 12 hours newer than the first one. A new strike that no headline calls a second
  strike stays at L3.

No fetch, no AI call, no date and no quote typed in.
"""

import re
from datetime import datetime, timedelta, timezone

import lead_story

__version__ = '1.0.1'          # 1.0.1: quotes a plain report of the strike, not what a critic calls it

STALE = timedelta(days=3)
LEAD_DAYS = 7                 # after that, the strike is no longer the opening story
SECOND_AFTER = timedelta(hours=12)

_HIT = r"(?:air ?strikes?|strikes?|attacks?|raids?|bombings?|bombardments?|missiles?|waves?|rounds?)"
_AGAIN = re.compile(
    r"\b(?:second|third|fourth|another|fresh|renewed|additional|new|more) (?:u\. ?s\. |us |american |military |air |missile |drone |night of |day of |wave of |round of |deadly ){0,3}" + _HIT + r"\b|"
    r"\b(?:strikes?|struck|hits?|bombs?|bombed|attacks?|attacked)\b.{0,40}\b(?:again|(?:for )?(?:a|the) (?:second|third|fourth) time|(?:second|third|fourth) (?:straight |consecutive )?(?:day|night))\b|"
    r"\b(?:segund[oa]|tercer[oa]?|otr[oa]|nuev[oa]s?) (?:\w+ )?(?:ataques?|bombardeos?|oleadas?|rondas?)\b|"
    r"\b(?:ataca|bombardea|ataco|bombardeo)\b.{0,40}\b(?:de nuevo|otra vez|nuevamente|por segunda vez)\b|\bvuelven? a (?:atacar|bombardear)\b|"
    r"\u0441\u043d\u043e\u0432\u0430|\u043f\u043e\u0432\u0442\u043e\u0440\u043d|\u0432\u0442\u043e\u0440\u043e\u0439 \u0443\u0434\u0430\u0440|\u518d\u6b21|\u7b2c\u4e8c\u8f6e")
_ENGLISH = re.compile(r"\b(?:u\.s\.|us|united states|american)\b")


def _time(v):
    try:
        t = v if isinstance(v, datetime) else datetime.fromisoformat(str(v).replace('Z', '+00:00'))
        return t if t.tzinfo else t.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def _two(rows):
    return len({r['outlet'] for r in rows}) >= 2


# A plain report starts with who struck: "U.S. strikes Havana", "Estados Unidos ataca objetivos militares en Cuba".
_WHO = r"(?:the )?(?:u\.? ?s\.?|united states|american|pentagon|trump|ee\.? ?uu\.?|eeuu|estados unidos|washington)"
_PLAIN = re.compile(r"^(?:breaking|urgent|update|ultima hora|urgente)?\W{0,3}" + _WHO + r"(?: (?!not\b|no\b)[\w.'\u2019-]+){0,6}? \W?"
                    r"(?:strikes?|struck|hits?|bombs?|bombed|attacks?|attacked|launch(?:es|ed)|lands?|landed|ataca|ataco|bombardea|bombardeo|lanza|lanzo|golpea|desembarca)\b", re.I)
# What somebody thinks of the strike, or what came after it.
_VIEW = re.compile(r"\b(?:war crimes?|crimen(?:es)? de guerra|illegal|ilegal(?:es)?|unlawful|condemn\w*|conden\w+|denounc\w*|denunci\w+|slams?|blasts|celebrat\w*|celebra\w*|protest\w*|rechaz\w+|"
                   r"should|must|urges?|reacts?|reaction|reacciona\w*|opinion|analysis|analisis|photos?|fotos?|video|explained|what we know|fact.?check)\b", re.I)


def _best(rows):
    """The report to quote: a plain report of the act before a view of it, then one in English, then the newest."""
    def rank(r):
        speaker = re.match(r"[^:\u201c\"]{2,45}:", r['text']) and not _PLAIN.search(r['text'].split(':')[0])
        fit = lead_story.fit({'title': r['title'], 'outlet': r.get('name') or r['outlet'], 'url': r['url']})
        return (fit > 0, not speaker and not _VIEW.search(r['text']), bool(_PLAIN.search(r['text'])), bool(_ENGLISH.search(r['text'])), r['when'])
    r = max(rows, key=rank)
    head, _, tail = r['title'].rpartition(' - ')         # "headline - Outlet | its slogan"
    name = re.sub(r'\W', '', r['outlet'].lower().replace('www.', '').rsplit('.', 1)[0].split('.')[-1])
    title = head if head and '|' in tail and name and name in re.sub(r'\W', '', tail.lower()) else r['title']
    return {'title': title, 'outlet': r.get('name') or r['outlet'], 'url': r['url'], 'when': r['when'].isoformat()}


def read(rows, saved=None, now=None):
    """The state, from this week's strike headlines.
    rows: [{'kind': 'strike'|'landing', 'when', 'outlet', 'text' (folded), 'title', 'url'}], eight days at most.
    saved: the state of the scan before, which holds the day of the first report."""
    now = now or datetime.now(timezone.utc)
    out = {'version': __version__, 'state': 'none', 'ts': now.isoformat(), 'first': None, 'outlets': [], 'newest': None}
    rows = [r for r in rows or [] if r.get('when')]
    if not _two(rows):
        return out
    dated = sorted((r['when'], r['outlet']) for r in rows)
    # The first report that a second outlet joins within a day. One early misread headline sets no date.
    first = next((d for d, o in dated if any(o2 != o and timedelta(0) <= d2 - d <= timedelta(days=1) for d2, o2 in dated)), dated[0][0])
    old = saved if isinstance(saved, dict) and saved.get('state') not in (None, 'none') else {}
    if _time(old.get('first')) and _time(old['first']) < first:
        first = _time(old['first'])
    landing = [r for r in rows if r['kind'] == 'landing']
    again = [r for r in rows if r['kind'] == 'strike' and _AGAIN.search(r['text']) and r['when'] - first >= SECOND_AFTER]
    state, why = ('landing', landing) if _two(landing) else ('second_strike', again) if _two(again) else ('strike', rows)
    out.update(state=state, first=first.isoformat(), outlets=sorted({r['outlet'] for r in why})[:8], newest=_best(why))
    return out


def current(cuba, now=None):
    """The state that Cuba's saved result carries, or None when there is none, or it is old."""
    try:
        now = now or datetime.now(timezone.utc)
        s = (cuba or {}).get('us_cuba_state')
        if not isinstance(s, dict):
            # A result saved before this file existed: the confirmed strike, with no date.
            f, act = (cuba or {}).get('us_forces_near_cuba') or {}, (cuba or {}).get('level_act') or {}
            if f.get('level') != 4 or len(set(f.get('outlets') or [])) < 2:
                return None
            i = act.get('item') or {}
            s = {'state': 'landing' if 'landed' in str(f.get('say')) else 'strike', 'ts': cuba.get('scanned_at'), 'first': None, 'outlets': f['outlets'],
                 'newest': {'title': i.get('title') or '', 'outlet': i.get('outlet') or '', 'url': i.get('url') or '', 'when': None}}
        at = _time(s.get('ts'))
        if s.get('state') not in ('strike', 'second_strike', 'landing') or not at or now - at > STALE:
            return None
        return s
    except Exception as e:
        print('[US and Cuba] state skipped: %s' % str(e)[:80])
        return None


_SAY = {'strike': 'Two or more outlets report a US strike on Cuba.',
        'second_strike': 'Two or more outlets report a second US strike on Cuba.',
        'landing': 'Two or more outlets report US troops on land in Cuba.'}
_WHAT = {'strike': 'US strike on Cuba', 'second_strike': 'Second US strike on Cuba', 'landing': 'US troops in Cuba'}


# The words that us_signal_interpreter.compute_so_what_factor() uses for the tone at home, the longest first.
_TONE = (('volatile+', 'very sharp'), ('volatile', 'sharp'), ('active+', 'busier than usual'), ('active', 'normal'), ('quiet', 'quiet'), ('crisis', 'at its sharpest'))


def _day(v):
    t = _time(v)
    return '%s %d' % (t.strftime('%B'), t.day) if t else ''


def _quote(s):
    n = s.get('newest') or {}
    return '\u201c%s\u201d%s' % (n['title'], ' (%s)' % n['outlet'] if n.get('outlet') else '') if n.get('title') else ''


def level_of(s):
    return 0 if not s else 3 if s['state'] == 'strike' else 4


def floor(s):
    """{'floor', 'floor_reason'} for level_gate.apply(), or {}."""
    if not s:
        return {}
    q = _quote(s)
    return {'floor': level_of(s), 'floor_reason': _SAY[s['state']][0].lower() + _SAY[s['state']][1:].rstrip('.') + ('. A report: ' + q if q else '')}


def _next_step(s):
    if s['state'] == 'strike':
        return ('One strike is an act of force, but it is not a campaign, so the US reads L3. A second strike, or US troops on land in Cuba, '
                'makes it L4. L3 ends when fewer than two outlets report the strike over eight days.')
    what = 'the second strike' if s['state'] == 'second_strike' else 'the landing'
    return ('This is more than one limited strike, so the US reads L4. It goes back to L3 when fewer than two outlets report %s over eight days.' % what)


def lead(result, s, meaning=None, now=None):
    """Put the strike on top of the US page while it is news. Changes text only, in place. The level is set before this.
    meaning: Cuba's strike_meaning (cuba_strike_meaning.py) when it is there, for the answers from other countries."""
    if not s or not isinstance(result, dict):
        return result
    now = now or datetime.now(timezone.utc)
    m = meaning if isinstance(meaning, dict) else {}
    level = int(result.get('theatre_level') or 0)
    say, day, q = _SAY[s['state']], _day(s.get('first')), _quote(s)
    first = _time(s.get('first'))
    new = s['state'] != 'strike' or not first or (now - first).days <= LEAD_DAYS
    said = say + (' The first reports are from %s.' % day if day and s['state'] == 'strike' else '')
    # A higher level has its own reason, such as large operations against Iran. Do not explain it with this strike.
    step = _next_step(s) if level == level_of(s) else ''
    judge = ('We judge that Washington moved from pressure to force against Cuba.' if s['state'] == 'strike' else
             'We judge that the risk of a wider conflict is now higher.')

    so = dict(result.get('so_what') or {})
    old = str(so.get('description') or '')
    if new:
        home = next((w for k, w in _TONE if k in str(so.get('factor') or '').lower()), '')
        election = re.search(r"This week's story is the election result\. (.*?)(?= Day to day,|$)", old, re.S)
        so['factor'] = _WHAT[s['state']]
        so['description'] = ' '.join(x for x in (said, step, judge, 'The second story is the election result. ' + election.group(1).strip() if election else '',
                                                 'The tone of the politics at home is a separate reading: %s this week.' % home if home else '') if x)
    else:
        so['description'] = (old + ' ' + said).strip()
    # Who feels it: in the region, in the world, and what to watch.
    ripple = ['In the region: ' + m['region'] if m.get('region') else 'In the region: Cuba\u2019s page shows what its neighbors say and whether people leave by sea.',
              'In the world: ' + m['world'] if m.get('world') else 'In the world: Cuba\u2019s page shows the answers of Russia, China and Iran.',
              'Watch for: %s, or a Russian or Iranian military move in Cuba.' % (
                  {'strike': 'a second strike, US troops on land in Cuba', 'second_strike': 'more strikes, US troops on land in Cuba'}.get(s['state'], 'fighting on land'))]
    so['bullet_points'] = ((ripple if new else ripple[:2]) + [b for b in so.get('bullet_points') or [] if 'No specific country' not in str(b)])[:7]
    result['so_what'] = so

    signal = {'short_text': say, 'long_text': ' '.join(x for x in (said, 'A report: %s.' % q if q else '', step) if x),
              'severity': 'critical' if s['state'] != 'strike' else 'high', 'level': level_of(s), 'priority': (12 if s['state'] == 'strike' else 13) if new else 8,       # below Cuba's own red line in the region
              'category': 'us_strike_on_cuba', 'pressure_type': 'kinetic', 'theatre': 'us', 'countries': ['us', 'cuba'], 'icon': '\U0001f536', 'color': '#f97316',
              'actor_key': 'us_defense', 'source_link': (s.get('newest') or {}).get('url') or '/rhetoric-cuba.html'}
    result['top_signals'] = sorted([signal] + [x for x in result.get('top_signals') or [] if x.get('category') != 'us_strike_on_cuba'],
                                   key=lambda x: -int(x.get('priority', 0) or 0))
    if level == level_of(s):
        n = s.get('newest') or {}
        result['level_act'] = {'at': level, 'say': say + (' A second strike, or US troops on land in Cuba, would make it L4.' if s['state'] == 'strike' else ''),
                               'item': {'title': n.get('title') or '', 'outlet': n.get('outlet') or '', 'source': n.get('outlet') or '', 'url': n.get('url') or '', 'published': n.get('when') or ''}}
        result['signal_text_short'] = '\U0001f1fa\U0001f1f8 US L%d: %s' % (level, say)
        result['signal_text_long'] = ' '.join(x for x in ('\U0001f1fa\U0001f1f8 The US is at L%d.' % level, said, step) if x)
    result['us_cuba_state'] = s
    return result
