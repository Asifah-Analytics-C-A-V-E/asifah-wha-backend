"""Texts on Cuba's page that did not match the reports on the day of a US strike (December 28, 2026).
Run: python tests/test_cuba_page_texts.py"""
import contextlib
import io
import os
import subprocess
import sys
import threading
import types
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
threading.Thread.start = lambda self: None
with contextlib.redirect_stdout(io.StringIO()):
    import cuba_scenario_watch as W
    import cuba_signal_interpreter as I
    import rhetoric_tracker_cuba as C
NOW = datetime.now(timezone.utc)
fails = []


def check(name, ok, got=''):
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else '  -> %s' % (got,)))
    if not ok:
        fails.append(name)


def item(title, outlet, hours=4, url='', body='', source=None, lang='en'):
    at = (NOW - timedelta(hours=hours)).isoformat()
    return {'title': '%s - %s' % (title, outlet), 'description': body, 'source': {'name': source or outlet}, 'outlet': outlet, 'publishedAt': at, 'published': at,
            'url': url or 'https://x.example/%s/%s' % (abs(hash(title)) % 9999, hours), 'feed_type': 'rss', 'language': lang}


def step(sid, *items, struck=False):
    return next(s for s in I.build_venezuela_pattern(list(items), struck=struck)['steps'] if s['id'] == sid)


print('Forces massing')
for t in ('Trump dice que el ataque contra Cuba no implica el despliegue de tropas terrestres', "Trump says Cuba attack doesn't involve ground troops, no deployment planned",
          'US rules out ground troops to deploy in Cuba', 'Pentagon: no troops deploy to Cuba', 'US withdraws Marines from Guantanamo'):
    s = step('force_massing', item(t, 'Reuters'), item(t, 'AP'))
    check('not a build-up: ' + t, s['status'] == 'not_seen', s)
for t in ('US troops arrive at Guantanamo Bay', 'Pentagon to deploy Marines near Cuba', 'EEUU envia mas soldados a Guantanamo', 'Aircraft carrier heads toward Cuba'):
    s = step('force_massing', item(t, 'Reuters'), item(t, 'AP'))
    check('a build-up: ' + t, s['status'] == 'confirmed', s)
s = step('force_massing', *[item('Hundreds of US troops gather at Guantanamo', o, body='No deployment orders were given, an official said.') for o in ('Reuters', 'AP')])
check('a denial below the headline does not hide the build-up', s['status'] == 'confirmed', s)

print('\nWhy Washington cares')
base = ' '.join(x['label'] + ' ' + x['text'] for x in I._purpose([]))
check('no text says "not attack"', 'not attack' not in base and 'SPYING' not in base and 'spying' in base, base)
drones = [item('US strikes Havana to destroy drones', 'Reuters'), item('Pentagon says strike hit drone warehouses in Cuba', 'AP')]
p = I._purpose(drones, True)
check('two outlets: the drones come first, as a US claim', p[0]['label'] == 'Stated: drones in Cuba' and 'This is a US claim' in p[0]['text'] and 'reason for the strike' in p[0]['text'], p[0])
check('and no text says that nothing is reported', not any('Nothing reported' in x['text'] or x['label'].startswith('What it is NOT') for x in p), p)
check('one outlet changes nothing', I._purpose(drones[:1]) == I.VZ_PURPOSE)
check('US surveillance drones do not count', I._purpose([item('US surveillance drone flies near Cuba', 'Reuters'), item('US MQ-9 Reaper drone seen off Havana', 'AP')]) == I.VZ_PURPOSE)

print("\nCuba's state media")
latina = item('US launches airstrikes on Cuba', 'Prensa Latina')
check('Prensa Latina and one outlet are one independent outlet', C._us_forces_near_cuba([latina, item('US strikes Cuba', 'Reuters')])['level'] == 2)
check('two independent outlets still make L4', C._us_forces_near_cuba([latina, item('US strikes Cuba', 'Reuters'), item('US bombs Cuba', 'AP')])['level'] == 4)
for o, u in (('Granma', ''), ('Cubadebate', ''), ('Prensa Latina English', ''), ('someone', 'https://www.cubadebate.cu/noticias/x'), ('ACN', '')):
    check("Cuba's state media: %s %s" % (o, u), W.is_havana_media(item('x', o, url=u)))
for o, u in (('14ymedio', 'https://www.14ymedio.com/x'), ('CubaNet', 'https://www.cubanet.org/x'), ('Diario de Cuba', 'https://diariodecuba.com/x'), ('Reuters', 'https://www.reuters.com/world/americas/cuba')):
    check('independent: ' + o, not W.is_havana_media(item('x', o, url=u)))
said = [item('Russia condemns US military action against Cuba', 'Prensa Latina'), item('Russia condemns US military action against Cuba', 'Reuters')]
r = W._partner_read(said)['russia']
check("what Moscow says needs two independent outlets too", r['status'] == 'reported_once' and 'prensa latina' in r['state_media_outlets'], r)
alert = W._grade_signals([item('Cuba raises combat readiness of its armed forces', 'Granma')], W.CUBA_ALERT)
check("Havana's own alert is still read from its media", isinstance(alert, list) and W.build_cuba_scenario([item('Cuba warns US', 'Granma')]) is not None)

print('\nVoices of Moscow, Beijing and Tehran')
for t, keep in (("Fire continues to spread in Jakarta's Benhil area", 0), ('Saudi Arabia launched fresh airstrikes across Yemen', 0), ('Digital rial enters targeted credit cycle', 0),
                ('Araghchi slams US aggression against Cuba', 1), ('Кремль осудил удар США по Кубе', 1), ('Macron on the strike on Havana', 1)):
    check(('kept: ' if keep else 'left out: ') + t, C._names_cuba({'title': t}) == bool(keep))

print('\nThe top line')
forces = {'level': 4, 'say': 'Two or more outlets report a US strike on Cuba.'}
line = I.build_top_indicator({'us_forces_near_cuba': forces, 'venezuela_pattern': I.build_venezuela_pattern(drones + [item('FAA warns airlines on Cuba airspace', o) for o in ('Reuters', 'AP')], struck=True), 'articles_scanned': 500})
check('the strike is said once, then the steps', line.count('report a US strike') == 1 and 'Final steps confirmed' in line, line)

print('\nThe backup news search')
code = "import sys, types; sys.path.insert(0, %r); a = types.ModuleType('app'); sys.modules['app'] = a\nimport rhetoric_tracker_cuba as C\na.fetch_brave_news = lambda q, **k: [q, k['count']]\nprint('GOT', C._fetch_brave('cuba', count=5), C._BRAVE_AVAILABLE)" % ROOT
out = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, env=dict(os.environ, BRAVE_API_KEY='x', PYTHONDONTWRITEBYTECODE='1')).stdout
check('it loads although app.py is still loading at the import', "GOT ['cuba', 5] True" in out and 'not available from app' not in out, out[-300:])
print('\n%d failed' % len(fails) if fails else '\nall passed')
sys.exit(1 if fails else 0)
