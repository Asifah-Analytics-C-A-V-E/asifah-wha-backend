"""The "So What" box on the US page opens with the event behind the level, and at one level the newer event comes first
(rule of January 1, 2027). Run: python tests/test_us_lead_story.py"""
import contextlib
import copy
import io
import json
import os
import sys
import threading
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
threading.Thread.start = lambda self: None
with contextlib.redirect_stdout(io.StringIO()):
    import level_gate as G
    import level_reasons
    import rhetoric_tracker_us as U
    import us_lead_story as L
    import wha_regional_bluf as B

G._redis_get = lambda key: None
G._redis_set = lambda key, value, ttl: None
SAVED = json.load(open(os.path.join(HERE, 'us_scan_2027_01_02.json'), encoding='utf-8'))      # the parts of a real scan that this box reads
NOW = datetime.fromisoformat(SAVED['scanned_at'])
LADDER = {k: {'label': v} for k, v in {0: 'Stable', 1: 'Active', 2: 'Active+', 3: 'Volatile', 4: 'Volatile+', 5: 'Crisis'}.items()}
fails = []


def check(name, ok, got=''):
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else '  -> %s' % (got,)))
    if not ok:
        fails.append(name)


def page(iran=True, cuba='strike', cuba_at=None, iran_at=None, now=NOW, level=1, **extra):
    """The saved scan, before the level rule and the event text, then through both as the tracker does it."""
    fps = copy.deepcopy(SAVED['cross_theater_fps']) if iran else {}
    if iran and iran_at:
        fps['iran']['us_iran_state']['newest']['when'] = iran_at.isoformat()
    if iran:
        fps['iran'].update(extra)
    cuba_now = copy.deepcopy(SAVED['cuba'])
    state = dict(cuba_now['us_cuba_state'], state=cuba, ts=now.isoformat()) if cuba else None
    if cuba_at:
        state['newest'] = dict(state['newest'], when=cuba_at.isoformat())
    if not cuba:
        cuba_now = {}
    r = dict(copy.deepcopy(SAVED['before']), theatre_level=level, scanned_at=now.isoformat())
    r = U._tier_of_floor(G.apply(r, 'us', ladder=LADDER, articles=[], **U._standing_floor(fps, state, now)), state)
    was = r['theatre_level'], r['tier'], r['composite_score']
    r = U._tell_events(r, fps, state, cuba_now, now)
    check('   the text moves no level', (r['theatre_level'], r['tier'], r['composite_score']) == was)
    return r


print('The scan of the evening of January 1, 2027: L4 from the strikes on Iran')
p = page()
d, b = p['so_what']['description'], p['so_what']['bullet_points']
print('     %s\n     %s\n     - %s' % (p['so_what']['factor'], d, '\n     - '.join(b)))
check('L4', p['theatre_level'] == 4 and 'against Iran' in p['level_explainer']['sentence'])
check('the box opens with Iran', p['so_what']['factor'] == 'US and Israeli strikes on Iran' and d.startswith('Two or more outlets report large US and Israeli strikes on Iran. This puts the US at L4.'), d)
check('Cuba is second and the election is third', 0 < d.find('The second story is the US strike on Cuba. The first reports are from December 28.') < d.find('The third story is the election result. Recounts'), d)
check('no sentence explains L4 with Cuba', 'makes it L4' not in d and 'so the US reads' not in d)
got = level_reasons.build('us', dict(p, actors={'us_civil_mobilization': {'sample_articles': [{'title': 'No Kings protesters rally against Trump', 'source': 'rss/Outlet B', 'link': 'https://x.example/1', 'published': SAVED['scanned_at']}]}}), 4, 'The United States')
check('the Americas page gives the same reason', got['text'].startswith('The United States is at L4, a coercion posture. Two or more outlets report large US and Israeli strikes on Iran.') and got['outlet'] == 'Axios' and 'L4' in p['signal_text_short'], got)
check('the newest report on Iran is the first point', b[0] == 'The newest report: \u201cU.S. and Israel launch major strikes against Iran\u201d (Axios).', b[0])
check('the ships in the Strait of Hormuz come with their date', 'In the world' in b[1] and 'in the week to Dec 27' in b[1] and '19 outlets' not in b[1], b[1])
check('Cuba\u2019s ties to the US come after the points on Iran', 'broke off diplomatic ties' in b[3] and b[4].startswith('On Cuba, watch for:'), b)
check('eight points at most', len(b) <= 8)


print('\nTop Signals')
names = lambda p: [s['category'] for s in p['top_signals']]
s = p['top_signals'][0]
print('     %s\n     %s' % (s['short_text'], s['long_text']))
check('Iran is first and Cuba is second', names(p) == ['us_strikes_on_iran', 'us_strike_on_cuba', 'us_election_certification', 'civil_social'], names(p))
check('the card has the report, its link, and when L4 ends', 'Axios' in s['long_text'] and s['source_link'].startswith('https://www.axios.com/') and 'L4 ends after 14 days' in s['long_text'], s)


def sent(p):
    """Everything the Americas page hands to the Global Pressure Index for the US."""
    return B._build_signals({'theatres_at_l3plus': 0}, {'us': {'top_signals': copy.deepcopy(p['top_signals']), 'levels': {'threat': p['theatre_level']}}})


without = dict(p, top_signals=p['top_signals'][1:])
check('the Global Pressure Index gets the same list as before, so Iran counts once', sent(p) == sent(without) and len(sent(p)) == 3 and not any('iran' in x['category'] for x in sent(p)), sent(p))

print('\nOnly Cuba holds the level')
p = page(iran=False)
so, live = p['so_what'], SAVED['cuba_only_before_this_rule']
check('L3, and the box opens with Cuba', p['theatre_level'] == 3 and so['factor'] == 'US strike on Cuba' and so['description'].startswith('Two or more outlets report a US strike on Cuba. The first reports are from December 28. One strike is an act of force'), so)
check('word for word the text of the code before this rule', {k: so[k] for k in live} == live, so)
check('the reason for the level is the strike', p['level_act']['at'] == 3 and 'L3' in p['signal_text_short'])
p = page(iran=False, now=NOW + timedelta(days=10))
check('it still opens with Cuba after ten days at L3', p['theatre_level'] == 3 and p['so_what']['factor'] == 'US strike on Cuba')

print('\nOnly Iran')
p = page(cuba=None)
check('the election is the second story', 'The second story is the election result.' in p['so_what']['description'] and 'Cuba' not in p['so_what']['description'], p['so_what'])

print('\nTwo events at one level: the newer one leads, and the level line agrees')
at = datetime.fromisoformat(SAVED['cross_theater_fps']['iran']['us_iran_state']['newest']['when'])
for hours, first, second in ((3, 'Cuba', 'the US and Israeli strikes on Iran'), (-3, 'Iran', 'the second US strike on Cuba'), (0, 'Iran', 'the second US strike on Cuba')):
    p = page(cuba='second_strike', cuba_at=at + timedelta(hours=hours), now=NOW + timedelta(hours=4))
    d = p['so_what']['description']
    check('Cuba %+d hours: %s first' % (hours, first), p['theatre_level'] == 4 and first in p['so_what']['factor'] and 'The second story is %s.' % second in d, d)
    check('   Top Signals use the same order', names(p)[:2] == (['us_strike_on_cuba', 'us_strikes_on_iran'] if first == 'Cuba' else ['us_strikes_on_iran', 'us_strike_on_cuba']), names(p))
    check('   the level line gives the same reason', first in p['level_explainer']['sentence'].split('\u201c')[0] and first in p['tier_description'] and first in p['level_act']['say'], p['level_explainer'])

print('\nNo event, or another reason for the level')
p = page(iran=False, cuba=None)
check('no event: nothing changes', p['so_what'] == SAVED['before']['so_what'] and p['theatre_level'] == 1)
for what, fps in (('quiet', {'state': 'strikes'}), ('an old answer', {'ts': (NOW - timedelta(days=4)).isoformat()}), ('no news for 15 days', {'newest': {'title': 'x', 'when': (NOW - timedelta(days=15)).isoformat()}}), ('broken', {'newest': 7})):
    p = page(us_iran_state=dict(SAVED['cross_theater_fps']['iran']['us_iran_state'], **fps))
    check('Iran, %s: Cuba opens at L3, and the Iran signal is gone' % what, 'us_strikes_on_iran' not in names(p) and p['theatre_level'] == 3 and p['so_what']['factor'] == 'US strike on Cuba')
p = page(hormuz={})
check('no count of ships: no line about it', not any('In the world, the strikes add' in x for x in p['so_what']['bullet_points']))
p = page(now=NOW + timedelta(days=2, hours=12))
check('a report older than two days gets its date', 'from January 1:' in p['so_what']['bullet_points'][0], p['so_what']['bullet_points'][0])
for title, who in (('US launches massive strikes across Iran', 'US strikes on Iran'), ('Israel strikes Iran in major operation', 'Israeli strikes on Iran'), ('Massive strikes across Iran', 'US or Israeli strikes on Iran'),
                   ('Tell us: how large are the strikes on Iran?', 'US or Israeli strikes on Iran')):
    got = L.iran({'iran': {'us_iran_state': {'newest': {'title': title, 'when': NOW.isoformat()}}}}, {'floor': 4}, NOW)['what']
    check('who struck: ' + title, got == who, got)
print('\nThe day is the day in Washington')
p = page()
check('the line under the header dates the report of 7:26 PM ET, January 1', 'The newest report, from January 1:' in p['level_explainer']['sentence'] and 'January 2' not in json.dumps(p['level_explainer']), p['level_explainer'])
for when, want in (('2027-01-02T00:26:52+00:00', 'January 1'), ('2027-01-02T05:00:01Z', 'January 2'), ('2026-07-04T03:59:00+00:00', 'July 3'), ('2027-01-02T00:00:00+00:00', 'January 2'),
                   ('2027-01-02', 'January 2'), ('2027-01-02T01:26:52+01:00', 'January 1'), ('', ''), (None, ''), ('soon', '')):
    check('%s is %s' % (when, want or 'no day'), L.day(when) == want, L.day(when))
check('the year follows the day', L.day('2027-01-01T02:00:00Z', year=True) == 'December 31, 2026', L.day('2027-01-01T02:00:00Z', year=True))

check('no date and no outlet is typed in', not any(w in open(L.__file__).read().split('"""', 2)[2] for w in ('Axios', 'January', 'December', '2026', '2027')))
print('\n%d failed' % len(fails) if fails else '\nall passed')
sys.exit(1 if fails else 0)
