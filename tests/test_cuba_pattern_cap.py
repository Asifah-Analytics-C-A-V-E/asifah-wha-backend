"""Cuba rule, Dec 26 2026: a US strike or a landing is L4; steps, drills, plans and threats stop at L3.
Run: python tests/test_cuba_pattern_cap.py. No network. Made-up headlines."""
import contextlib
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import threading
threading.Thread.start = lambda self: None
with contextlib.redirect_stdout(io.StringIO()):
    import cuba_signal_interpreter as I
    import rhetoric_tracker_cuba as C

bad = 0


def check(name, ok, got=''):
    global bad
    bad += not ok
    print('   [%s] %s %s' % ('PASS' if ok else 'FAIL', name, '' if ok else got))


def art(title, *outlets):
    return [{'title': title, 'description': '', 'outlet': o, 'url': 'https://example.com/%s' % o} for o in outlets]


AIR = art('Cuban airspace closed to US airlines', 'Reuters', 'AP')
EXILE = art('Washington offers exile to Diaz-Canel', 'Reuters', 'AP')
CALL = art('SOUTHCOM deployment order names Cuba', 'Reuters', 'AP')
BOATS = art('US strike near Cuba sinks a boat', 'Reuters', 'AP')
ONCE = art('US strike near Cuba sinks a boat', 'Reuters')


def spoke(vp, pressure=3):
    """The level that the scan writes on the US line to Cuba."""
    kept = {}
    old = C._redis_set
    C._redis_set = lambda k, v, ttl=None: kept.update({k: v}) or True
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            C._write_cuba_spokes({}, {'us_pressure': pressure, 'venezuela_pattern': vp}, [])
    finally:
        C._redis_set = old
    return kept['spoke:us:cuba']['level']


def line(vp):
    return next(s for s in I.build_top_signals({'venezuela_pattern': vp, 'theatre_level': 3}) if s['category'] == 'us_venezuela_pattern')


print('Steps before a raid stop at L3')
for name, rows, n in (('one step', AIR, 1), ('two steps', AIR + EXILE, 2), ('three steps', AIR + EXILE + CALL, 3),
                      ('four steps, a strike near Cuba among them', AIR + EXILE + CALL + BOATS, 4)):
    vp = I.build_venezuela_pattern(rows)
    check('%s: %d confirmed, L3' % (name, n), (len(vp['final_confirmed']), vp['level']) == (n, 3), (vp['final_confirmed'], vp['level']))
    check('%s: the line and the US line to Cuba read L3' % name, line(vp)['level'] == 3 and spoke(vp) == 3, (line(vp)['level'], spoke(vp)))
check('no step: L2', I.build_venezuela_pattern([])['level'] == 2)

print('A strike or a landing is L4')
for rows in ([], AIR + EXILE):
    vp = I.build_venezuela_pattern(rows, struck=True)
    check('struck: L4 on the line and on the US line', vp['level'] == line(vp)['level'] == spoke(vp) == 4, vp['level'])
    check('struck: the strike step reads confirmed', 'kinetic_shaping' in vp['final_confirmed'], vp['final_confirmed'])
    check('struck: the text says so first', vp['read'].startswith('Two or more outlets report a US strike on Cuba or a landing there.'), vp['read'])

print('The words')
vp = I.build_venezuela_pattern(AIR + ONCE)
check('US keeps its capitals', 'US strikes near or on Cuba' in vp['read'] and 'uS' not in vp['read'], vp['read'])
check('a confirmed step is not in the list to watch', 'airspace' not in vp['read'].split('Watch for')[1].lower(), vp['read'])
check('two steps: the text says what makes L4', 'Only a US strike or a landing takes this line to L4.' in I.build_venezuela_pattern(AIR + EXILE)['read'])

print('Outlet names')
P = C._plain_names
for raw, want in (('el nuevo herald (cuba, es)', 'El Nuevo Herald'), ('Infobae (Cuba desk, ES)', 'Infobae'), ('granma (official, en)', 'Granma (Official)'),
                  ('marti noticias (us-funded, es)', 'Marti Noticias (US-funded)'), ('diario de cuba (dissident)', 'Diario de Cuba (Dissident)'),
                  ('cubadebate (state)', 'Cubadebate (State)'), ('dronexl (drone pipeline)', 'DroneXL'),
                  ('topical es (blackout/scarcity/detention)', 'Google News search'), ('Reuters', 'Reuters'), ('La Nacion (Paraguay)', 'La Nacion (Paraguay)')):
    check('%s -> %s' % (raw, want), P(raw) == want, P(raw))
got = P({'why': 'the strongest reporting is "X" (el nuevo herald (cuba, es))', 'outlets': ['el nuevo herald (cuba, es)', 'ap'], 'n': 2, 'x': None})
check('inside a sentence and a list; numbers stay', got == {'why': 'the strongest reporting is "X" (El Nuevo Herald)', 'outlets': ['El Nuevo Herald', 'ap'], 'n': 2, 'x': None}, got)
print('ALL PASS' if not bad else '%d FAILED' % bad)
sys.exit(bool(bad))
