"""Large US or Israeli operations against Iran put the US at L4 or higher (rule of December 27, 2026).
Run: python tests/test_iran_war_floor.py"""
import copy
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import level_gate as G  # noqa: E402
import rhetoric_tracker_us as U  # noqa: E402

G._redis_get = lambda key: None
G._redis_set = lambda key, value, ttl: None
NOW = datetime.now(timezone.utc)
fails = []


def check(name, ok, got=''):
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else '  -> %s' % (got,)))
    if not ok:
        fails.append(name)


def fps(state='war', read=0, news=0, version='1.2.0'):
    return {'iran': {'us_iran_state': {'state': state, 'version': version, 'ts': (NOW - timedelta(days=read)).isoformat(),
            'newest': {'title': 'US and Israel launch massive strikes across Iran', 'outlet': 'Outlet A', 'when': (NOW - timedelta(days=news)).isoformat()}}}}


def scan(value, level=1):
    r = {'theatre_level': level, 'theatre_label': 'Active', 'tier': 'L%d' % level, 'tier_name': 'Active', 'tier_band': 'ACTIVE', 'tier_icon': '', 'tier_description': 'x', 'composite_score': 29.6}
    ladder = {k: {'label': v} for k, v in {0: 'Stable', 1: 'Active', 2: 'Active+', 3: 'Volatile', 4: 'Volatile+', 5: 'Crisis'}.items()}
    return U._tier_of_floor(G.apply(copy.deepcopy(r), 'us', ladder=ladder, articles=[], **U._iran_war_floor(value)))


r = scan(fps())
check('war: the US goes from L1 to L4', r['theatre_level'] == 4 and r['tier'] == 'L4' and r['composite_score'] == 29.6, r)
check('the sentence says why, with the report', 'two outlets report that large US or Israeli operations' in r['level_explainer']['sentence'] and 'Outlet A' in r['level_explainer']['sentence'], r['level_explainer'])
for state in ('strikes', 'quiet', 'ceasefire', 'unread'):
    r = scan(fps(state))
    check('%s: the level stays L1' % state, r['theatre_level'] == 1 and r['tier'] == 'L1', r)
check('14 days with no such report end it', scan(fps(news=15))['theatre_level'] == 1)
check('an old answer moves no level', scan(fps(read=4))['theatre_level'] == 1)
check('an answer from the older reading moves no level', scan(fps(version='1.1.0'))['theatre_level'] == 1)
for bad in (None, {}, {'iran': None}, {'iran': {'us_iran_state': 'x'}}, {'iran': {'us_iran_state': {'state': 'war', 'version': '1.2.0', 'newest': {}, 'ts': 'soon'}}}):
    check('bad input moves no level: %s' % str(bad)[:40], U._iran_war_floor(bad) == {})
print('\n%d failed' % len(fails) if fails else '\nall passed')
sys.exit(1 if fails else 0)
