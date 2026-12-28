"""
cuba_strike_meaning.py -- Asifah Analytics -- what a US strike on Cuba means, from the reporting
v1.0.0 -- 28 December 2026

THE QUESTION
  Two or more outlets report a US strike on Cuba. What does it mean in Cuba, in the region and
  in the world? And what do the answers of Russia, China and Iran mean?

THE RULE
  * Words and acts stay apart. A condemnation is words. A promise of aid is words. A military move
    is an act, and only cuba_l4_acts.py can confirm one (two outlets).
  * Only headlines from after the strike count as a reaction. What a government said the week before
    is not an answer to the strike.
  * One outlet is named as one outlet. State media is what a government wants said. No report reads
    "unread, not calm".
  * Facts come first. A judgment starts with "We judge", so a reader can tell them apart.
  * The text follows the reporting. It has no date and no quote typed in.
  * It fades. After three days the strike is no longer the opening story. After a week it is one
    sentence. When two outlets no longer report the strike, it is gone.

IT CHANGES NO LEVEL. It reads headlines that the scan already has. No fetch, no AI call.
"""

import re
from datetime import datetime, timedelta, timezone

import cuba_scenario_watch as watch
from evidence_gate import article_date

__version__ = '1.0.0'

FIRST_KEY = 'cuba:us_strike:first'       # when this strike was first reported
KEEP_SECONDS = 10 * 24 * 3600
LEAD_DAYS, FULL_DAYS = 3, 7

_AGAIN = re.compile(r"\b(?:second|third|fourth|another|fresh|renewed|again|new (?:air ?|missile |drone )?(?:strikes?|attacks?|wave)|more (?:air ?)?strikes|"
                    r"segundo|tercer|otro ataque|nuevos? (?:ataques?|bombardeos?)|de nuevo|otra vez|vuelve a (?:atacar|bombardear))\b")
_DEATHS = re.compile(r"\b(?:kills?|killed|dead|deaths?|die[sd]?|fatalit\w+|muertos?|muertes|fallecid\w+|matan?|mato|mortos?)\b|погиб|убит|死亡")
_NO_DEATHS = re.compile(r"\b(?:no|not|zero|without|sin|ningun\w*|unclear|unknown)\b.{0,30}\b(?:kill\w*|dead|deaths?|casualt\w+|fatalit\w+|muert\w+|victimas|fallecid\w+)\b|"
                        r"\b(?:could|would|may|might|podria\w*|drug boats?|narco\w*|venezuela\w*|caracas|years? ago)\b")

# What each answer means, by how far it goes. 1 to 3: words and diplomacy. 4: aid. 5: a warning of a military answer.
JUDGE = {
    'russia': {3: 'We judge that Moscow objects, but does not show that it will defend Cuba. Ships, troops or weapons on the way would show that.',
               4: 'We judge that Moscow wants Cuba to hold out, and wants no fight with the US.',
               5: 'We judge that Moscow tries to make a second US strike cost more. A warning can still stop at words.'},
    'china': {3: 'We judge that Beijing defends a principle, that no country may attack another, and does not offer to protect Cuba.',
              4: 'We judge that Beijing helps Cuba to keep going, and stays out of the fight.',
              5: 'We judge that this is more than Beijing usually says about a country so far from China. Read the reports first.'},
    'iran': {3: 'We judge that Tehran uses the strike to support its own case against Washington. Words do not show that it can help Cuba.',
             4: 'We judge that Tehran wants to show that it stands with Cuba. A delivery, not a promise, would show it.',
             5: 'We judge that Tehran links Cuba to its own fight with the US. Watch the Gulf as well as Cuba.'},
}
SAID = {1: 'voices concern', 2: 'speaks against the strike', 3: 'takes a diplomatic step, such as a UN meeting or an offer to mediate',
        4: 'promises aid, oil or credit', 5: 'warns of a military answer'}
ACTOR = {'russia': 'russia_cuba_axis', 'china': 'china_cuba_axis', 'iran': 'iran_cuba_axis'}


def _join(names):
    names = list(names)
    return names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]


def _two(outlets):
    return len(set(outlets)) >= 2


def strike_date(strikes, stored, now):
    """The day this strike was first reported. strikes: [(date, outlet, folded headline)].
    A later strike starts the clock again when two outlets of the last two days report a new one."""
    dates = sorted(d for d, _, _ in strikes)
    first = dates[0] if dates else now
    try:
        saved = datetime.fromisoformat(str(stored)) if stored else None
    except ValueError:
        saved = None
    if saved and saved.tzinfo and saved <= now:
        again = [(d, o) for d, o, t in strikes if _AGAIN.search(t) and now - d <= timedelta(days=2) and d - saved > timedelta(hours=12)]
        first = min(d for d, _ in again) if _two(o for _, o in again) else saved
    return first


def partner_line(pid, name, read, event):
    """One partner's answer: {'said', 'did', 'means', 'line', 'level'}."""
    lvl, status = int(read.get('stance_level') or 0), read.get('status')
    acted = bool(event and event.get('level', 0) >= 3 and event.get('grade') == 'corroborated')
    did = 'It has made a military move in Cuba, on two or more outlets.' if acted else \
        'One outlet reports a military move. No second outlet confirms it.' if event else 'No military move is confirmed.'
    if not lvl or status in (None, 'not_seen', 'rumour'):
        said, means = 'no answer to the strike reached this scan. That is unread, not calm.', ''
    else:
        who = {'reported_once': ', on one outlet only', 'state_media_only': ', in its own state media only'}.get(status, '')
        said = SAID[lvl] + who + '.'
        means = JUDGE[pid][max(3, lvl)] if status == 'confirmed' else ''
    if acted:
        means = 'We judge that this is no longer a crisis between two countries. US and %s forces now stand close to each other near Florida.' % \
                {'russia': 'Russian', 'china': 'Chinese', 'iran': 'Iranian'}[pid]
    return {'id': pid, 'name': name, 'level': lvl, 'status': status or 'not_seen', 'acted': acted, 'said': said, 'did': did, 'means': means,
            'line': ' '.join(x for x in ('%s: %s' % (name, said), did, means) if x)}


def build(forces, pool, events, strikes, stored=None, now=None):
    """The meaning of a confirmed US strike or landing, or None. pool: the scan's items, state media
    included. strikes: this week's strike headlines, as (date, outlet, folded headline)."""
    if (forces or {}).get('level') != 4:
        return None
    now = now or datetime.now(timezone.utc)
    events = events or {}
    first = strike_date(strikes, stored, now)
    age = (now - first).days
    after = [a for a in pool or [] if (article_date(a) or datetime.min.replace(tzinfo=timezone.utc)) >= first - timedelta(hours=1)]
    read = watch._partner_read(after)
    alert = {s['id']: s['status'] for s in watch._grade_signals([a for a in after if not watch._is_voice(a)], watch.CUBA_ALERT)}
    landed = 'landed' in (forces.get('say') or '')
    what = 'US landing in Cuba' if landed else 'US strike on Cuba'
    day = '%s %d' % (first.strftime('%B'), first.day)

    partners = [partner_line(p, read[p]['name'], read[p], events.get(p)) for p in ('russia', 'china', 'iran')]
    acted = [p for p in partners if p['acted']]
    spoke = [p for p in partners if p['status'] == 'confirmed']
    warned = [p for p in spoke if p['level'] >= 5]

    # In Cuba
    dead = _two(o for _, o, t in strikes if _DEATHS.search(t) and not _NO_DEATHS.search(t))
    local = 'Two or more outlets report deaths.' if dead else 'No deaths are confirmed in this scan.'
    if alert.get('war_footing') == 'confirmed':
        local += ' Havana speaks of a state of war.'
    elif alert.get('mobilisation') == 'confirmed':
        local += ' Havana calls up reserves or militias.'
    elif alert.get('combat_readiness') == 'confirmed':
        local += ' Havana says that its forces are on higher alert.'
    local += ' The strike adds danger to a crisis of power cuts and shortages.'
    # In the region
    against = [read[p]['name'] for p in ('mexico', 'brazil') if read[p]['status'] == 'confirmed' and read[p]['stance_level'] >= 2]
    region = (_join(against) + (' oppose' if len(against) > 1 else ' opposes') + ' the strike. ') if against else ''
    if read['regional_un']['status'] == 'confirmed' and read['regional_un']['stance_level'] == 3:
        region += 'Regional or UN bodies offer to mediate or call a meeting. '
    region += ('Many people leave Cuba by sea.' if (events.get('disaster') or {}).get('kind') == 'departure' and events['disaster'].get('level') == 4 else
               'No mass departure is confirmed. If one starts, Florida, Mexico and the Caribbean receive people first.')
    # In the world
    if acted:
        world = '%s made a military move in Cuba. That is an act, not words.' % _join(p['name'] for p in acted)
    elif spoke:
        world = '%s answered. These are words: no military move by Russia, China or Iran is confirmed.' % _join(p['name'] for p in spoke)
    else:
        world = 'No answer from Russia, China or Iran is confirmed on two outlets yet.'

    if acted:
        judge = 'We judge that the crisis has grown past Washington and Havana.'
    elif warned:
        judge = 'We judge that the risk is higher than after a condemnation alone, because %s warns of a military answer.' % _join(p['name'] for p in warned)
    elif spoke:
        judge = 'We judge that this is still a crisis between Washington and Havana, with strong words from outside and no outside force.'
    else:
        judge = 'We judge that it is too early to read the answer from outside.'
    judge += (' It gets worse if the US strikes again, if Russia or Iran sends forces or weapons, or if many people leave by sea. '
              'It gets calmer if talks start and no second strike comes.')

    if age < LEAD_DAYS:
        title = '%s, %s: %s' % (what, day, 'an outside power makes a military move' if acted else
                                'an outside power warns of a military answer' if warned else
                                'outside powers answer with words, not forces' if spoke else 'answers from outside are still coming in')
    else:
        title = '%s, %s: %s' % (what, day, 'an outside power made a military move' if acted else 'no outside power has sent forces')
    return {
        'version': __version__, 'first_reported': first.isoformat(), 'age_days': age,
        'phase': 'lead' if age < LEAD_DAYS else 'week' if age <= FULL_DAYS else 'past',
        'title': title, 'local': local, 'region': region, 'world': world, 'judgment': judge,
        'partners': partners,
        'ripple': 'In Cuba: %s In the region: %s In the world: %s' % (local, region, world),
        'short': 'The %s was first reported on %s.' % (what, day),
        'watch': ['A second US strike, or US troops on land', 'Russian or Iranian ships, troops or weapons on the way to Cuba',
                  'Boats that leave Cuba in large numbers', 'Talks between Washington and Havana, or an offer to mediate'],
        'note': 'Facts are from headlines on two or more outlets. A sentence that starts with "We judge" is our reading, not a report.',
    }


def into_so_what(so_what, m):
    """The page's "So What" card, with the strike first while it is new. Returns a new dict."""
    if not m or not isinstance(so_what, dict):
        return so_what
    out = dict(so_what)
    old = so_what.get('situation') or ''
    if m['phase'] == 'past':
        out['situation'] = (old + ' ' + m['short'] + ' ' + m['world']).strip()
        return out
    out['scenario'] = m['title']
    out['situation'] = m['ripple'] if m['phase'] == 'lead' else (m['ripple'] + ' ' + old).strip()
    out['indicators'] = [{'icon': {'russia': '\U0001F1F7\U0001F1FA', 'china': '\U0001F1E8\U0001F1F3', 'iran': '\U0001F1EE\U0001F1F7'}[p['id']], 'text': p['line']}
                         for p in m['partners']] + list(so_what.get('indicators') or [])
    out['assessment'] = m['judgment']
    out['watch_list'] = (m['watch'] + [w for w in so_what.get('watch_list') or [] if 'power' in w])[:5]
    out['confidence_note'] = (m['note'] + ' ' + (so_what.get('confidence_note') or '')).strip()
    return out
