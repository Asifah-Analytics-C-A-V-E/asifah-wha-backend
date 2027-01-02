"""
us_lead_story.py -- Asifah Analytics -- which event opens the "So What" box on the US page
v1.0.0 -- 2 January 2027
v1.1.0 -- 2 January 2027 (the strikes on Iran are one of the page's Top Signals too, and only there)
v1.1.1 -- 2 January 2027 (a day is the day in Washington, not the day in London)

THE QUESTION
  Two or three large events can be news in the same week. Which one does the page tell first?

THE RULE
  * The event behind the level comes first. At L4 because of Iran, the box opens with Iran.
  * When two events carry the same level, the one with the newer report comes first.
  * The others follow as the second and the third story. The election result comes after the events.
  * The line that explains the level uses the same order, and so does the Americas page, so every page
    gives one answer.

WHAT AN EVENT IS
  A reported act that can set the US level by itself: large US or Israeli operations against Iran
  (us_iran_state.py on the Middle East server) and a US strike on Cuba (us_cuba_state.py). Each one
  hands over a story: {'key', 'level', 'when', 'new', 'what', 'name', 'said', 'step', 'judge', 'since',
  'bullets', 'brief', 'item'}. An event that is no longer new, and that does not set the level, gets one
  sentence at the end.

Text only. The level is set before this. No fetch, no AI call, no date and no quote typed in.
"""

import re
from datetime import datetime, timedelta, timezone

__version__ = '1.1.1'

MAX_BULLETS = 7                # Cuba's ties to the US (cuba_us_ties.py) can add one more
_PLACE = ('The second story is', 'The third story is', 'The fourth story is')
# The words that us_signal_interpreter.compute_so_what_factor() uses for the tone at home, the longest first.
_TONE = (('volatile+', 'very sharp'), ('volatile', 'sharp'), ('active+', 'busier than usual'), ('active', 'normal'), ('quiet', 'quiet'), ('crisis', 'at its sharpest'))
_US = re.compile(r"(?<![\w.])U\.?S\.?(?!\w)|\b(?i:united states|americans?|america|pentagon|centcom|trump)\b")
_ISRAEL = re.compile(r"\b(?:israelis?|israel|idf)\b", re.I)


def _time(v):
    try:
        t = v if isinstance(v, datetime) else datetime.fromisoformat(str(v).replace('Z', '+00:00'))
        return t if t.tzinfo else t.replace(tzinfo=timezone.utc)
    except Exception:
        return None


_NEVER = datetime.min.replace(tzinfo=timezone.utc)


def day(v, year=False):
    """The month and the day in Washington. A report of 7:26 PM there already has the next day as its UTC date.
    A time of exactly midnight UTC is a date without an hour, so it keeps its day."""
    t = _time(v)
    if t is None:
        return ''
    t = t.astimezone(timezone.utc)
    try:
        if t.hour or t.minute or t.second:
            from zoneinfo import ZoneInfo
            t = t.astimezone(ZoneInfo('America/New_York'))
    except Exception:
        pass                                      # no time zone data on this machine: the UTC day
    return '%s %d%s' % (t.strftime('%B'), t.day, ', %d' % t.year if year else '')


def newer(a, b):
    """True when a is later than b. A time that cannot be read is the oldest."""
    return (_time(a) or _NEVER) > (_time(b) or _NEVER)


def order(stories):
    """The highest level first. At one level, the newer report first."""
    return sorted((s for s in stories or [] if s), key=lambda s: (s['level'], _time(s.get('when')) or _NEVER), reverse=True)


def iran(fps, floor, now=None):
    """The story of large operations against Iran, or None.
    fps: what the other trackers published. floor: the tracker's own answer on whether they set the US level."""
    if not floor:
        return None
    now = now or datetime.now(timezone.utc)
    page = (fps or {}).get('iran') or {}
    n = (page.get('us_iran_state') or {}).get('newest') or {}
    title, when, level = str(n.get('title') or ''), _time(n.get('when')), int(floor.get('floor') or 0)
    who = 'US and Israeli' if _US.search(title) and _ISRAEL.search(title) else 'US' if _US.search(title) else 'Israeli' if _ISRAEL.search(title) else 'US or Israeli'
    # A report of the last two days is this news. An older one needs its date.
    dated = ', from %s' % day(when) if when and now - when > timedelta(days=2) else ''
    newest = 'The newest report%s: \u201c%s\u201d%s.' % (dated, title, ' (%s)' % n['outlet'] if n.get('outlet') else '') if title else ''
    sea = page.get('hormuz') or {}
    sea = ' '.join(re.split(r'(?<=\.) (?=[A-Z])', str(sea.get('text') or ''))[:2]) if sea.get('active') else ''
    watch = 'Watch for: an attack by Iran on US forces, more strikes, or a ceasefire that both sides confirm.'
    return {'key': 'iran', 'level': level, 'when': n.get('when'), 'new': True, 'what': '%s strikes on Iran' % who, 'name': 'the %s strikes on Iran' % who,
            'said': 'Two or more outlets report large %s strikes on Iran.' % who,
            'step': 'This puts the US at L%d. L%d ends after 14 days with no such report, or when a US-Iran ceasefire holds.' % (level, level),
            'judge': 'We judge that US forces, and the countries that host them, are now more exposed to an attack by Iran.',
            'since': '', 'bullets': [x for x in (newest, 'In the world, the strikes add pressure on the oil route out of the Gulf. ' + sea if sea else '', watch) if x], 'brief': [watch],
            'item': {'title': title, 'outlet': n.get('outlet') or '', 'source': n.get('outlet') or '', 'url': n.get('url') or '', 'published': n.get('when') or ''}}


def write(result, stories):
    """The "So What" box of the US page, in place. Changes text only."""
    stories = order(stories)
    if not stories or not isinstance(result, dict):
        return result
    level = int(result.get('theatre_level') or 0)
    sets = [s for s in stories if s['level'] == level]
    told = [s for s in stories if s['new'] or s is (sets or [None])[0]]         # the event behind the level leads, also when it is not new
    late = [s['said'] + s['since'] for s in stories if s not in told]
    so = dict(result.get('so_what') or {})
    old, bullets = str(so.get('description') or ''), [b for b in so.get('bullet_points') or [] if 'No specific country' not in str(b)]
    if told:
        first, rest = told[0], told[1:]
        home = next((w for k, w in _TONE if k in str(so.get('factor') or '').lower()), '')
        election = re.search(r"This week's story is the election result\. (.*?)(?= Day to day,|$)", old, re.S)
        then = ['%s.%s' % (s['name'], s['since']) for s in rest] + (['the election result. ' + election.group(1).strip()] if election else [])
        so['factor'] = first['what']
        # A level that another reason set is not explained with this event.
        so['description'] = ' '.join(x for x in [first['said'] + first['since'], first['step'] if first['level'] == level else '', first['judge']] +
                                     ['%s %s' % p for p in zip(_PLACE, then)] + late +
                                     ['The tone of the politics at home is a separate reading: %s this week.' % home if home else ''] if x)
        so['bullet_points'] = (first['bullets'] + [b for s in rest for b in s['brief']] + bullets)[:MAX_BULLETS]
    else:
        so['description'] = ' '.join([old] + late).strip()
        so['bullet_points'] = ([b for s in stories for b in s['bullets'][:2]] + bullets)[:MAX_BULLETS]
    result['so_what'] = so
    return result


def reason(result, story):
    """The event as the reason for the level, for the regional page (level_reasons.py) and the short line. Text only.
    Without it, the Americas page takes its reason from any headline about the US."""
    level = int(result.get('theatre_level') or 0)
    if story and story['level'] == level:
        result['level_act'] = {'at': level, 'say': story['said'], 'item': story['item']}
        result['signal_text_short'] = '\U0001f1fa\U0001f1f8 US L%d: %s' % (level, story['said'])
        result['signal_text_long'] = '\U0001f1fa\U0001f1f8 The US is at L%d. %s %s' % (level, story['said'], story['step'])
    return result


def signal(result, story, leads):
    """The strikes on Iran as one of the US page's Top Signals: first while they come first, below the other event when
    that one does. It is there only as long as the story is, so it goes when the strikes no longer set a level.

    'page_only' keeps it on this page. The Middle East server already sends Iran's own level to the Global Pressure
    Index, so wha_regional_bluf.py leaves this copy out of the list that the index reads."""
    if story:
        mine = {'short_text': story['said'], 'long_text': ' '.join(x for x in [story['said'], story['bullets'][0] if story['item']['title'] else '', story['step'] if story['level'] == int(result.get('theatre_level') or 0) else ''] if x),
                'severity': 'critical', 'level': story['level'], 'priority': 14 if leads else 12, 'category': 'us_strikes_on_iran', 'pressure_type': 'kinetic', 'theatre': 'us', 'countries': ['us', 'iran'],
                'icon': '\U0001f534', 'color': '#ef4444', 'actor_key': 'us_defense', 'source_link': story['item']['url'] or '/rhetoric-iran.html', 'page_only': True}
        result['top_signals'] = sorted([mine] + list(result.get('top_signals') or []), key=lambda x: -int(x.get('priority', 0) or 0))
    return result
