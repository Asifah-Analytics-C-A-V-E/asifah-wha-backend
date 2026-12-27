"""One paper counts once, whichever feed carried its story.
Run: python tests/test_one_paper_once.py. No network. Made-up headlines."""
import contextlib
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import threading
threading.Thread.start = lambda self: None
with contextlib.redirect_stdout(io.StringIO()):
    import evidence_gate as E
    import rhetoric_tracker_cuba as C
    import rhetoric_tracker_venezuela as V

bad = 0


def check(name, ok, got=''):
    global bad
    bad += not ok
    print('   [%s] %s %s' % ('PASS' if ok else 'FAIL', name, '' if ok else got))


def item(source, title='Un buque de guerra cerca de Cuba', **more):
    return dict({'title': title, 'description': '', 'source': {'name': source}, 'url': 'https://news.google.com/x'}, **more)


def grade(*items):
    led = E.TripwireLedger()
    for i in items:
        led.add('t', i)
    return led.result('t')['grade']


print('One paper does not confirm itself')
for a, b in (('El Nuevo Herald (Cuba, ES)', 'El Nuevo Herald'), ('El Nuevo Herald (Cuba, ES)', 'elnuevoherald.com'),
             ('Marti Noticias (US-funded, ES)', 'Mart\u00ed Noticias'), ('Infobae (Cuba desk, ES)', 'infobae'),
             ('Granma (Official, EN)', 'Granma'), ('14ymedio (Dissident)', 'www.14ymedio.com'), ('Tal Cual (Indie)', 'TalCual'),
             ('Reuters Americas', 'Reuters'), ('NewsAPI (Reuters)', 'Reuters World'), ('El Mercurio (Emol)', 'Emol')):
    check('%s + %s' % (a, b), grade(item(a), item(b)) == 'single_source', (E.outlet_of(item(a)), E.outlet_of(item(b))))

print('Two papers still confirm')
for a, b in (('El Nuevo Herald (Cuba, ES)', 'Infobae (Cuba desk, ES)'), ('Reuters Americas', 'AP News'), ('Granma (Official, EN)', '14ymedio (Dissident)'),
             ('La Naci\u00f3n (Paraguay)', 'La Naci\u00f3n')):
    check('%s + %s' % (a, b), grade(item(a), item(b)) == 'corroborated', (E.outlet_of(item(a)), E.outlet_of(item(b))))

print('Our own search is not a paper')
TOPIC = 'Topical ES (blackout/scarcity/detention)'
one, two = item(TOPIC, 'Cuba entre apagones - Univision'), item(TOPIC, 'Apagones en La Habana - DIARIO DE CUBA')
check('the search names the paper behind it', (E.outlet_of(one), E.outlet_of(two)) == ('univision', 'diario de cuba'), (E.outlet_of(one), E.outlet_of(two)))
check('the search and the paper itself are one outlet', grade(two, item('Diario de Cuba (Dissident)')) == 'single_source')

print('Venezuela counts the same way')
check('Tal Cual', V._outlet_of(item('Tal Cual (Indie)')) == V._outlet_of(item('Google News \u2014 Delcy', 'Elecciones - TalCual')) == 'tal cual')

print('No feed label of ours is left')
labels = [f['name'] for f in C.RHETORIC_RSS_FEEDS] + [f[1] for f in V.RSS_SOURCES]
left = [n for n in labels if re.search(r'\((?!human)', E.outlet_of(item(n, 'A headline - A Paper')))]
check('%d labels read' % len(labels), not left, left)

print('ALL PASS' if not bad else '%d FAILED' % bad)
sys.exit(bool(bad))
