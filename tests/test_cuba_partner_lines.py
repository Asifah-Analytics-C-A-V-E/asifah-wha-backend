"""Russia, China and Iran on Cuba: headlines from the scenario searches count on their lines, for
volume only. Also the headlines on the US strike on Havana, 28 December 2026."""
import contextlib, io, os, sys, threading
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
threading.Thread.start = lambda self: None
with contextlib.redirect_stdout(io.StringIO()):
    import rhetoric_tracker_cuba as C
import cuba_us_acts

fails = []


def check(name, ok, got=''):
    print('   [%s] %s %s' % ('PASS' if ok else 'FAIL', name, '' if ok else got))
    if not ok:
        fails.append(name)


def item(title, outlet, hours=5, **k):
    return dict({'title': '%s - %s' % (title, outlet), 'outlet': outlet, 'source': outlet, 'url': title + outlet,
                 'publishedAt': (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()}, **k)


def rows():
    return C._classify_articles([])


def levels(pool, base=None):
    r = C._partner_lines(base or rows(), pool)
    return tuple(r[k]['escalation_level'] for k in ('russia_cuba_axis', 'china_cuba_axis', 'iran_cuba_axis'))


ALL3 = 'China, Rusia e Irán salen en apoyo del régimen de Cuba ante la presión de EEUU'
print('Partner lines')
check('no headline reads 0', levels([]) == (0, 0, 0))
check('one headline that names all three reads L1 on each', levels([item(ALL3, 'Diario de Cuba')]) == (1, 1, 1))
check('the same story twice in one paper stays L1', levels([item(ALL3, 'Diario de Cuba'), item(ALL3 + ' (2)', 'Diario de Cuba')]) == (1, 1, 1))
three = [item('Iran condemns US military strike on Cuba, calls action violation of UN charter', 'ANI'),
         item('Iran condemns US attack on Cuba', 'Times of Israel'),
         item('Iran condemns US military aggression against Cuba', 'Arab News')]
check('three outlets read L2, on that line only', levels(three) == (0, 0, 2), levels(three))
check('forty outlets still read L2', levels([item(ALL3, 'Paper %d' % i) for i in range(40)]) == (2, 2, 2))
check('Russian and Chinese text count', levels([item('МИД России осудил удар США по Кубе', 'Интерфакс'), item('中国外交部回应美国打击古巴', '联合早报')]) == (1, 1, 0))
check('a headline with no Cuba does not count', levels([item('Iran and Russia sign a deal', 'AP')]) == (0, 0, 0))
check('ten days old does not count', levels([item(ALL3, 'AP', hours=240)]) == (0, 0, 0))
check('a social post does not count', levels([item(ALL3, 'AP', feed_type='bluesky')]) == (0, 0, 0))
base = rows()
base['russia_cuba_axis'].update(escalation_level=4, own_level=4, statement_count=2)
check('it never lowers a line', levels([item(ALL3, 'Paper %d' % i) for i in range(5)], base)[0] == 4)
src = open(C.__file__, encoding='utf-8').read()
check("it runs after the level rule, so Cuba's own level cannot move",
      src.index('result = level_gate.apply(') < src.index('actor_results = _partner_lines('))

print('The strike of 28 December 2026')
STRIKE = """Live: US launches 'precision strike' against Cuba, Trump says
Trump Says US Hit Military Targets in Cuba
U.S. military launches strikes against Cuba following weeks of anticipated action
US strikes Cuba live: Trump announces Havana port attack
Live updates: U.S. launches ‘precision’ strike against Cuba, Trump says
Iran condemns US military strike on Cuba, calls action violation of UN charter
Iran condemns US military aggression against Cuba
Estados Unidos ataca Cuba, última hora
Testigos dan cuenta de al menos dos explosiones en La Habana con el ataque de EEUU
“Esas son bombas”: salen a la luz primeras imágenes del ataque de EEUU en La Habana
US strike on Cuba hits Havana port drone sites at 2 a.m. ET
EE.UU. lanza ataque de precisión en La Habana contra drones cubanos"""
NOT = """China condemns U.S. attacks on Cuba
China condemns US sanctions on Cuba
Russia condemns US attack on Cuba's economy
US hits Cuba with new measures on port operator
US hits targets linked to Cuba military with visa bans
Hurricane hits US military base in Cuba
Cuba condemns US strikes on Venezuela
Iran condemns US threats against Cuba
Bombas de agua para La Habana tras ataque verbal de Estados Unidos
US strikes in Caribbean near Cuba kill 4
Explosión en hotel de La Habana deja muertos
Trump weighs strike on Cuba"""
for t in STRIKE.split('\n'):
    check(t, cuba_us_acts.attack(C._fold(t), C.is_hedged) == 'strike')
for t in NOT.split('\n'):
    check('no strike: ' + t, not cuba_us_acts.attack(C._fold(t), C.is_hedged))
print('ALL PASS' if not fails else '%d FAILED' % len(fails))
sys.exit(1 if fails else 0)
