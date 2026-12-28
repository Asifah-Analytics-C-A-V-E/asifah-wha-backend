"""Cuba told US diplomats to leave: the checklist says so as a fact, and no level moves (December 28, 2026).
Run: python tests/test_cuba_embassy_line.py. No network."""
import contextlib
import io
import os
import sys
import threading
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
threading.Thread.start = lambda self: None
with contextlib.redirect_stdout(io.StringIO()):
    import cuba_signal_interpreter as I
    import cuba_us_ties as T
    import rhetoric_tracker_cuba as C

NOW = datetime(2026, 12, 28, 20, 0, tzinfo=timezone.utc)
bad = 0


def check(name, ok, got=''):
    global bad
    bad += not ok
    print('   [%s] %s %s' % ('PASS' if ok else 'FAIL', name, '' if ok else got))


def art(title, *outlets, **more):
    return [dict({'title': title, 'description': '', 'outlet': o, 'url': 'https://example.com/' + o.replace(' ', '')}, **more) for o in outlets]


def ties(*titles):
    rows = [{'when': NOW - timedelta(hours=3), 'outlet': 'paper %d' % i, 'text': I._fold(t), 'full': I._fold(t), 'title': t, 'url': '', 'name': 'Paper'} for i, t in enumerate(titles)]
    return T.read(rows, None, NOW)


def step(vp):
    return next(s for s in vp['steps'] if s['id'] == 'embassy_drawdown')


def levels(vp):
    """Everything that a level is read from."""
    kept = {}
    old, C._redis_set = C._redis_set, lambda k, v, ttl=None: kept.update({k: v}) or True
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            C._write_cuba_spokes({}, {'us_pressure': 2, 'venezuela_pattern': vp}, [])
    finally:
        C._redis_set = old
    return vp['level'], vp['in_place'], vp['final_confirmed'], kept['spoke:us:cuba']['level']


HEDGE = art('Senator Chris Coons: if there were an imminent threat, I would have expected the secretary of state to evacuate our embassy in Havana', 'telegram @clashreport', feed_type='telegram')
EXILE = art('The US attacked the port of Havana after the Cuban leadership refused to go into exile in Turkey, Castro said', 'telegram @osintdefender', feed_type='telegram')
AIR = art('Cuban airspace closed to US airlines', 'Reuters', 'AP')
BROKE = ties('Cuba severs diplomatic ties with US after strikes on Havana shipyard', 'Cuba Breaks Off Diplomatic Relations With the U.S. and Says American Diplomats Must Leave',
             'Cuba rompe relaciones con EEUU: diplomáticos estadounidenses tendrán que abandonar la isla')
ONLY_CUT = ties('Cuba severs diplomatic ties with US after strikes on Havana shipyard', 'Cuba breaks relations with the US after the attack')
US_CUT = ties('US cuts diplomatic ties with Cuba', 'Trump breaks off relations with Cuba')

print('Today: the live state and the hedged posts of the 2:54 PM scan')
for struck in (True, False):
    was, now = I.build_venezuela_pattern(HEDGE + EXILE + AIR, struck), I.build_venezuela_pattern(HEDGE + EXILE + AIR, struck, BROKE)
    check('struck=%s: the old line was "Rumoured"' % struck, 'embassy drawdown' in was['read'].split('Rumoured')[1], was['read'])
    check('struck=%s: no level and no count moves' % struck, levels(was) == levels(now), (levels(was), levels(now)))
    check('struck=%s: the line says who gave the order' % struck, now['read'].endswith("Two or more outlets report that Cuba broke off diplomatic ties with the US on December 28, 2026, and told US diplomats to leave. This is Cuba's order, not a US evacuation."), now['read'])
    check('struck=%s: the embassy is no longer in the rumours, the exile offer still is' % struck, now['final_rumour'] == ['ultimatum'], now['final_rumour'])
    check('struck=%s: the step on the page' % struck, step(now)['status'] == 'cuba_order' and "Cuba's order" in step(now)['evidence'] and not step(now)['items'], step(now))
print('   ', now['read'])
top = I.build_top_indicator({'us_forces_near_cuba': {'level': 4, 'say': 'Two or more outlets report a US strike on Cuba.'}, 'venezuela_pattern': I.build_venezuela_pattern(HEDGE + EXILE + AIR, True, BROKE), 'articles_scanned': 500})
check('the top line has it once, with no drawdown rumour', top.count('told US diplomats to leave') == 1 and top.count("This is Cuba's order") == 1 and 'embassy drawdown' not in top, top)
print('   ', top)
check('quiet week: still L2', I.build_venezuela_pattern([], False, BROKE)['level'] == 2)
check('ties cut, no order to diplomats', "ties with the US on December 28, 2026. This is Cuba's act, not a US evacuation." in I.build_venezuela_pattern([], True, ONLY_CUT)['read'])
vp = I.build_venezuela_pattern(HEDGE, True, US_CUT)
check('Washington cuts the ties: no Cuban order is claimed, and the rumour stays', 'the US broke off diplomatic ties with Cuba' in vp['read'] and 'not a US evacuation' not in vp['read'] and step(vp)['status'] == 'rumour', vp['read'])

print('The order alone, before any break in ties')
ORDER = 'Cuba orders U.S. diplomats out of Havana after early morning attack'
check('two outlets: a fact', 'report that Cuba told US diplomats to leave.' in I.build_venezuela_pattern(HEDGE + art(ORDER, 'AP', 'Reuters'))['read'])
check('one outlet: not a fact', 'told US diplomats' not in I.build_venezuela_pattern(HEDGE + art(ORDER, 'AP'))['read'])
check('posts do not count', 'told US diplomats' not in I.build_venezuela_pattern(art(ORDER, 'a', 'b', feed_type='telegram'))['read'])
vp = I.build_venezuela_pattern(art('Cuba orders US embassy in Havana closed after strike', 'AP', 'Reuters'))
check('Cuba closes the embassy: Cuba\'s order, no US step, L2', (vp['level'], step(vp)['status']) == (2, 'cuba_order') and 'Cuba ordered the US embassy to close.' in vp['read'], (vp['level'], vp['read']))

print('A real US evacuation still counts as a step')
EVAC = art('State Department begins evacuation of US embassy in Havana', 'AP', 'Reuters')
for t in (None, BROKE):
    vp = I.build_venezuela_pattern(EVAC, False, t)
    check('confirmed, L3 as before', vp['final_confirmed'] == ['embassy_drawdown'] and vp['level'] == 3 and step(vp)['status'] == 'confirmed', (vp['final_confirmed'], vp['level']))

print('Headlines')
for t, want in ((ORDER, 'out'), ('Cuba Cuts Diplomatic Ties With US After Havana Airstrikes, Says US Diplomats Must Leave', 'out'), ('Cuba expels US diplomats after strike on Havana', 'out'),
                ('Cuba rompe relaciones con Estados Unidos y expulsa a funcionarios de Trump en La Habana: es oficial', 'out'), ('Cuba expulsa a diplomáticos de EEUU', 'out'),
                ('After US strike, Cuba orders American diplomats to leave', 'out'), ('Cuba closes US embassy in Havana', 'shut'), ('Cuba ordena cerrar la embajada de Estados Unidos en La Habana', 'shut'),
                # near misses
                ('Venezuela orders US diplomats out of Caracas', ''), ('Nicaragua expels US diplomats after strike on Cuba', ''), ('Cuba could close the US embassy in Havana', ''),
                ('Cuba threatens to expel US diplomats', ''), ('Will Cuba expel US diplomats?', ''), ('US expels Cuban diplomats after Havana vote', ''),
                ('US orders its diplomats to leave Cuba', ''), ('State Department orders US diplomats to leave Havana', ''), ('State Department closes US embassy in Havana', ''),
                ('US embassy in Havana closed in 1961 after Eisenhower cut ties', ''), ('US closes embassy in Havana to the public until January 1', ''),
                ('Cuba closes embassy in Washington', ''), ('Israel closes embassy in Havana after US strike on Cuba', ''), ('Cuba orders Canadian embassy closed after US strike', ''),
                ('Cuba no expulsa a los diplomáticos de EEUU', ''), ('Cuba says US embassy staff are safe', ''), ('Podría Cuba cerrar la embajada de Estados Unidos', '')):
    check('%s -> %s' % (t, want or 'nothing'), T.cuba_order(I._fold(t)) == want, T.cuba_order(I._fold(t)))
print('ALL PASS' if not bad else '%d FAILED' % bad)
sys.exit(bool(bad))
