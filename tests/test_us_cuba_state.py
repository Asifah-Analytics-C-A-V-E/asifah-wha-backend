"""A US strike on Cuba leads the US page at L3, a second strike or a landing makes L4, and it steps down by itself
(rule of December 28, 2026). Run: python tests/test_us_cuba_state.py"""
import contextlib
import copy
import io
import os
import sys
import threading
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
threading.Thread.start = lambda self: None
with contextlib.redirect_stdout(io.StringIO()):
    import level_gate as G
    import level_reasons
    import rhetoric_tracker_cuba as C
    import rhetoric_tracker_us as U
    import level_reasons
    import us_cuba_state as S
    import wha_regional_bluf as B

G._redis_get = lambda key: None
G._redis_set = lambda key, value, ttl: None
NOW = datetime(2027, 3, 10, 15, 0, tzinfo=timezone.utc)
fails = []


def check(name, ok, got=''):
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else '  -> %s' % (got,)))
    if not ok:
        fails.append(name)


def item(title, outlet, hours):
    at = (NOW - timedelta(hours=hours)).isoformat()
    return {'title': '%s - %s' % (title, outlet), 'source': {'name': outlet}, 'outlet': outlet, 'publishedAt': at, 'published': at, 'url': 'https://x.example/%s%s' % (outlet[0], hours), 'feed_type': 'rss'}


def state(*items, saved=None, now=NOW):
    return C._us_cuba_state(list(items), saved, now)


A, B2 = item('US launches airstrikes on Cuba', 'Reuters', 40), item('US strikes Havana port, Pentagon says', 'CNN', 38)
print('The state')
check('no report: none', state()['state'] == 'none')
check('one outlet: none', state(A, item('US strikes Cuba', 'Reuters', 5))['state'] == 'none')
one = state(A, B2)
check('two outlets: a strike, dated by the first report', one['state'] == 'strike' and one['first'][:10] == '2027-03-08', one)
check('the outlet keeps its own spelling', one['newest']['outlet'] == 'CNN' and 'Havana port' in one['newest']['title'] and ' - CNN' not in one['newest']['title'], one['newest'])
def quoted(*titles):
    """Two plain outlets first, then the newest ones: which headline does the page quote?"""
    return state(item('EEUU ataca La Habana', 'Diario', 20), *[item(t, 'Outlet %s' % n, 5 - n) for n, t in enumerate(titles)])['newest']['title']


for good, bad in (('US strikes Havana port, Pentagon says', 'Corbyn: US military strikes on Cuba a war crime'),
                  ("Trump says U.S. launched 'precision strike' against Cuba", "'Cuba libre': Cuban Americans celebrate US strike on Cuba in Miami"),
                  ('U.S. strikes Havana to destroy drones', 'UK should condemn US strike on Cuba as illegal, says senior MP'),
                  ('United States attacks military sites in Cuba', 'China condemns US strike on Cuba, urges stop to military operations'),
                  ('US launches airstrikes on Cuba', 'What we know about the US strikes on Cuba'),
                  ('The US military struck a shipyard in Havana, Cuba', 'Fact check: US strikes on Cuba')):
    check('quote the report, not the view: ' + bad, quoted(good, bad) == good, quoted(good, bad))
check('a view is quoted when nothing else is there', bool(state(item('Corbyn: US strikes on Cuba a war crime', 'Outlet A', 3), item('China condemns US strike on Cuba', 'Outlet B', 2))['newest']['title']))
gd = dict(item('x', 'y', 2), title='US strikes Cuba - Shafaqna English | News & More', url='https://en.shafaqna.com/1/a', source={'name': 'GDELT (eng)'}, outlet='')
got = state(A, dict(gd))['newest']
check('no search name and no slogan in the quote', 'GDELT' not in got['outlet'] and '|' not in got['title'], got)
check('plans, threats and denials: none', state(item('US plans strikes on Cuba', 'Reuters', 4), item('Trump threatens to strike Cuba again', 'AP', 3), item('Pentagon denies strike on Cuba', 'BBC', 3))['state'] == 'none')
A2, B3 = item('US strikes Cuba again', 'Reuters', 3), item('US launches second wave of strikes on Cuba', 'AP', 2)
check('a second strike on two outlets', state(A, B2, A2, B3)['state'] == 'second_strike')
check('a second strike on one outlet stays a strike', state(A, B2, A2)['state'] == 'strike')
check('a second wave in the first hours is the same strike', state(item('US launches airstrikes on Cuba', 'Reuters', 8), item('US strikes Havana', 'CNN', 7), A2, B3)['state'] == 'strike')
check('a landing on two outlets', state(A, B2, item('US troops land in Cuba', 'Reuters', 3), item('US Marines land near Havana in Cuba', 'AP', 2))['state'] == 'landing')
for t, again in (('US strikes Cuba for a second time', 1), ('U.S. carries out new strikes on Cuba', 1), ('US strikes Havana for second night', 1), ('EEUU ataca Cuba de nuevo', 1),
                 ('EEUU lanza un segundo ataque contra Cuba', 1), ('US strikes Cuba, warns of more strikes', 0), ('Cuba braces for second US strike', 0),
                 ('US strikes Cuba as Trump threatens again', 0), ('US strikes second site in Cuba', 0), ('Lights out again in Havana after US strikes Cuba', 0),
                 ('Protesters rally again after US strikes Cuba', 0), ('US strikes Cuba, Trump calls it a one-time attack', 0)):
    f = C._fold(t)
    check(('a second strike: ' if again else 'not a second strike: ') + t, bool(C.cuba_us_acts.attack(f, C.is_hedged) and S._AGAIN.search(f)) == bool(again))

print('\nIt steps down by itself')
week = NOW + timedelta(days=5)
check('the first day is kept when the first reports leave the window', state(item('US strikes Cuba', 'BBC', 2), item('US launches airstrikes on Cuba', 'AP', 1), saved=one)['first'] == one['first'])
check('nine days with no report end it', state(A, B2, saved=one, now=NOW + timedelta(days=9))['state'] == 'none')
later = state(A, B2, A2, B3, item('US strikes Cuba: the port is still closed', 'BBC', -96), item('US launches airstrikes on Cuba, and oil prices rise', 'CNN', -97), saved=one, now=NOW + timedelta(days=8, hours=6))
check('a second strike that is no longer news goes back to a strike', later['state'] == 'strike', later)
cuba = {'us_cuba_state': one}
check('current: a fresh answer', S.current(cuba, NOW) == one)
check('an answer older than three days moves nothing', S.current(cuba, NOW + timedelta(days=4)) is None)
for bad in (None, {}, {'us_cuba_state': 'x'}, {'us_cuba_state': {'state': 'strike'}}, {'us_cuba_state': {'state': 'none', 'ts': NOW.isoformat()}}):
    check('bad or empty input moves nothing: %s' % str(bad)[:40], S.current(bad, NOW) is None and S.floor(S.current(bad, NOW)) == {})
old = {'scanned_at': NOW.isoformat(), 'us_forces_near_cuba': {'level': 4, 'outlets': ['reuters', 'cnn'], 'say': 'Two or more outlets report a US strike on Cuba.'},
       'level_act': {'item': {'title': 'US strikes Havana', 'outlet': 'cnn', 'url': 'u'}}}
check('a result saved before this change still counts', S.level_of(S.current(old, NOW)) == 3)
check('US ships near Cuba do not count', S.current(dict(old, us_forces_near_cuba={'level': 3, 'outlets': ['a', 'b']}), NOW) is None)

print('\nThe US page')
LADDER = {k: {'label': v} for k, v in {0: 'Stable', 1: 'Active', 2: 'Active+', 3: 'Volatile', 4: 'Volatile+', 5: 'Crisis'}.items()}
WAR = {'iran': {'us_iran_state': {'state': 'war', 'version': '1.2.0', 'ts': NOW.isoformat(), 'newest': {'title': 'Massive strikes across Iran', 'outlet': 'Outlet A', 'when': NOW.isoformat()}}}}


def page(st, fps=None, level=1, meaning=None, now=NOW):
    r = {'theatre_level': level, 'theatre_label': 'Active', 'tier': 'L%d' % level, 'tier_name': 'Active', 'tier_band': 'ACTIVE', 'tier_icon': '', 'tier_description': 'x', 'composite_score': 29.6,
         'signal_text_short': 'US L1 Active', 'signal_text_long': '', 'so_what': {'factor': 'Post-election window \u00b7 Active / Stable', 'description': "This week's story is the election result. Results are being counted. "
                                                                                 'Day to day, the rhetoric reading below is active / stable: U.S. posture is coherent.',
                                                                                 'bullet_points': ['Senate control decides.', 'No specific country is being heavily rhetoric-targeted by US executive this period.']},
         'top_signals': [{'category': 'us_governance_transition', 'level': 1, 'priority': 9, 'short_text': 'US election'}], 'scanned_at': now.isoformat(), 'article_count': 300}
    r = U._tier_of_floor(G.apply(copy.deepcopy(r), 'us', ladder=LADDER, articles=[], **U._standing_floor(fps, st, now)), st)
    return U._tell_events(r, fps, st, {'strike_meaning': meaning}, now)


p = page(None)
check('no strike: nothing changes', p['theatre_level'] == 1 and p['tier'] == 'L1' and p['so_what']['factor'].startswith('Post-election') and 'level_act' not in p)
p = page(one)
d = p['so_what']['description']
check('one strike: L3, on every field of the page', p['theatre_level'] == 3 and p['tier'] == 'L3' and 'L3' in p['signal_text_short'] and p['composite_score'] == 29.6, p)
check('the strike opens the page, and the election is second', d.startswith('Two or more outlets report a US strike on Cuba.') and 0 < d.find('L3 ends when') < d.find('The second story is the election result. Results are being counted.'), d)
check('the page says what makes L4', 'A second strike, or US troops on land in Cuba, makes it L4' in d)
check('the tone at home is a separate reading', d.endswith('a separate reading: normal this week.') and 'coherent' not in d, d)
check('no line says that no country is a target', not any('No specific country' in b for b in p['so_what']['bullet_points']))
check('the level line names the strike and a report', 'US strike on Cuba' in p['level_explainer']['sentence'] and 'CNN' in p['level_explainer']['sentence'], p['level_explainer'])
check('the strike is the first signal, once', [s['category'] for s in p['top_signals']] == ['us_strike_on_cuba', 'us_governance_transition'] and p['top_signals'][0]['level'] == 3)
check('the regional summary gives the strike as the reason', 'US strike on Cuba' in level_reasons.build('us', p, 3, 'The United States')['text'], level_reasons.build('us', p, 3, 'The United States'))
pool = [item('Hialeah mayor reacts after US launches airstrikes on Cuba', 'Local 10', 41), A, B2]
f = C._us_forces_near_cuba(pool, NOW)
act, s = C._level_act(f, {}), state(*pool)
check('before: the first story of the search was the source', f['level'] == 4 and 'mayor' in act['item']['title'], act)
now_ = S.cite(act, s, f['say'])
check("Cuba's source is the report of the strike, the one that the US page quotes", now_['item']['title'] == s['newest']['title'] and 'mayor' not in now_['item']['title'] and now_['item']['outlet'] == 'CNN', now_)
check('   the level and the reason stay', {k: v for k, v in now_.items() if k != 'item'} == {k: v for k, v in act.items() if k != 'item'})
why = level_reasons.build('cuba', {'level_act': now_}, 4, 'Cuba')
check('   the Americas page shows it', why['source'].startswith('Source: \u201cUS strikes Havana port, Pentagon says\u201d (CNN)') and why['url'].startswith('https://'), why)
for name, a, st, say in (('no act', None, s, f['say']), ('no state', act, None, f['say']), ('another act behind the level', dict(act, say='Cuba\u2019s government fell.'), s, f['say']), ('no strike', act, dict(s, state='none'), f['say']),
                         ('a state with no quote', act, dict(s, newest=None), f['say']), ('nothing said', act, s, '')):
    check('   %s: nothing changes' % name, S.cite(a, st, say) == a)
p = page(state(A, B2, A2, B3))
check('a second strike: L4', p['theatre_level'] == 4 and p['tier'] == 'L4' and 'second US strike' in p['tier_description'] and 'goes back to L3' in p['so_what']['description'], p)
p = page(one, WAR)
check('large operations against Iran keep L4 and the reason', p['theatre_level'] == 4 and 'against Iran' in p['level_explainer']['sentence'] and 'Iran' in p['tier_description'] and 'so the US reads L3' not in p['so_what']['description'], p)
d = p['so_what']['description']
check('Iran opens the page then, and the strike on Cuba is the second story', d.startswith('Two or more outlets report large US or Israeli strikes on Iran.') and
      d.find('The second story is the US strike on Cuba. The first reports are from March 8.') < d.find('The third story is the election result.') and 'Iran' in p['level_act']['say'], d)
check('the strike on Cuba is the second signal then', [s['category'] for s in p['top_signals']][:2] == ['us_strikes_on_iran', 'us_strike_on_cuba'], p['top_signals'])
p = page(one, meaning={'region': 'In the region, Mexico opposes the US strike on Cuba.', 'world': 'In the world, Russia condemns the US strike on Cuba.'})
check("Cuba's reading of the region and the world is used", p['so_what']['bullet_points'][:2] == ['In the region, Mexico opposes the US strike on Cuba.', 'In the world, Russia condemns the US strike on Cuba.'])
late = dict(one, ts=(NOW + timedelta(days=8)).isoformat())
p = page(late, now=NOW + timedelta(days=8))
check('after a week the strike still opens the page while it sets the level', p['theatre_level'] == 3 and p['so_what']['description'].startswith('Two or more outlets report a US strike on Cuba. The first reports are from March 8.'), p['so_what'])
p = page(dict(late, ts=(NOW + timedelta(days=9)).isoformat()), {'iran': {'us_iran_state': dict(WAR['iran']['us_iran_state'], ts=(NOW + timedelta(days=9)).isoformat())}}, now=NOW + timedelta(days=9))
d = p['so_what']['description']
check('after a week, with Iran behind the level, the strike is one sentence below the election', p['theatre_level'] == 4 and 'The second story is the election result.' in d and
      d.find('election result') < d.find('Two or more outlets report a US strike on Cuba. The first reports are from March 8.'), d)
check('no date or outlet is typed in', not any(w in open(S.__file__).read().split('"""', 2)[2] for w in ('Reuters', 'December', '2026')))

print('\nThe US page does not wait 12 hours')
with contextlib.redirect_stdout(io.StringIO()):
    got = [C._tell_us_page(None, one), C._tell_us_page(one, one), C._tell_us_page(one, {'state': 'second_strike'}), C._tell_us_page(one, {'state': 'none'}), C._tell_us_page(None, {'state': 'none'})]
check('one more US scan only when the state changes', got == [True, False, True, True, False], got)
print('\n%d failed' % len(fails) if fails else '\nall passed')
sys.exit(1 if fails else 0)
