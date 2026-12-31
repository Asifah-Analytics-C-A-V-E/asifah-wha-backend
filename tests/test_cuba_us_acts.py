"""Run: python tests/test_cuba_us_acts.py. No network. Headlines from Dec 2026, plus made-up ones for a strike."""
import contextlib
import io
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import threading
threading.Thread.start = lambda self: None
with contextlib.redirect_stdout(io.StringIO()):
    import rhetoric_tracker_cuba as C
import cuba_us_acts as A

NOW = datetime(2026, 12, 26, 16, tzinfo=timezone.utc)
bad = 0


def check(name, ok, got=''):
    global bad
    bad += not ok
    print('   [%s] %s %s' % ('PASS' if ok else 'FAIL', name, '' if ok else got))


def read(rows, days=1, **kw):
    when = (NOW - timedelta(days=days)).strftime('%a, %d %b %Y %H:%M:%S GMT')
    return C._us_forces_near_cuba([dict({'title': t + ' - ' + o, 'outlet': o, 'source': o, 'published': when, 'url': 'https://x/%d' % i}, **kw)
                                   for i, (t, o) in enumerate(rows)], NOW)


MOVES = """US warship spotted off Cuban coast as fears of a strike grow
As US Navy Warship Spotted Off Cuban Coast, Democrats Urged to Block Trump Attack
Cubans spot US Navy warship off coast over Christmas
U.S. Navy sea base with Marine helicopters spotted off Cuba
Diplomats Leave Cuba as U.S. Moves Warships Near Island
US Navy Ship Photographed Off Cuba North Coast on December 25 2026
US Build-Up Near Cuba: Sea Base and Tankers
US warship near Cuba raises invasion fears
Buque de guerra de EEUU avistado frente a las costas de Cuba
Avistan un buque de guerra estadounidense frente a la costa norte de Cuba
Reportan movilización de soldados estadounidenses a Guantánamo
Marines to be sent to Guantanamo Bay for training exercises amid US pressure campaign against Cuba
EEUU realiza ejercicios militares en el Caribe; prevé enviar más tropas a Guantánamo, según reportes
Estados Unidos aumenta la presión militar sobre Cuba; desplegará a cientos de marines en Guantánamo
WSJ узнала о перебросе морпехов США на базу Гуантанамо для учений
数百美军将赴关塔那摩演习，军事行动计划待批
Pentagon confirms warship with troops deployed near Cuba
US Marines land at Guantanamo Bay for drills""".splitlines()
NOTHING = """Pentagon ramps up military planning for a potential operation targeting Cuba
US ramps up planning for possible strikes on Cuba
Ex-US counterterrorism chief warns that attacking Cuba would be a 'huge mistake'
US senator rules out an invasion of Cuba: 'not on the table'
Sheinbaum rechaza intervención militar de EEUU en Cuba
Cuba begins military exercises in anticipation of a possible US invasion
Russian warship arrives off Cuba as US watches
Cuban troops deploy near Guantanamo
Cruise ship passes near Cuba
Trump attacks Cuba policy of Democrats
US strikes deal with Cuba on migrants
US strikes Cuba from terror list
US hits Cuba with new sanctions
Trump orders strikes on Cuba, sources say
Senate votes against US strikes on Cuba
If US strikes Cuba, what happens next?
How the US invaded Cuba in 1898
US strike on drug boat near Cuba kills three
US threatens to strike Cuba
US beats Cuba in World Cup qualifier
Doctors strike in Cuba as US cuts aid
Who are the Boinas Negras and what role would they play in a US intervention in Cuba
US Coast Guard intercepts Cuban migrants off Florida
Трамп заявил, что США нанесут по Кубе еще более мощные удары в случае ответной атаки
США нанесут удары по Кубе
США намерены нанести удар по Кубе
США не нанесли удар по Кубе
США нанесли бы удар по Кубе""".splitlines()
STRIKES = """US launches airstrikes on Cuba
US strikes Cuba, hitting military sites near Havana
U.S. bombs military bases in Cuba
American missiles hit Havana, Cuba says
Cuba says 12 killed in US airstrike
Explosions in Havana after US strikes
US invades Cuba
Trump announces US has begun strikes against Cuba
United States carries out missile strikes on targets in Cuba
EEUU bombardea Cuba
Estados Unidos lanza ataques aéreos contra Cuba
США нанесли удар по Кубе
США нанесли ракетный удар по порту Гаваны
США нанёс удар по Кубе
По данным США, нанесены удары по Кубе
США атаковали Кубу
美军空袭古巴""".splitlines()
LANDINGS = """US troops land in Cuba
US Marines land near Havana
Tropas de EEUU desembarcan en Cuba
American forces seize airport in Cuba""".splitlines()


def kinds(t):
    f = C._fold(t)
    return A.moves(f, C.is_hedged), A.attack(f, C.is_hedged)


print('US forces near Cuba')
for t in MOVES:
    k = kinds(t)
    check(t[:80], k[0] and not k[1], k)
print('Not a move and not an attack')
for t in NOTHING:
    check(t[:80], kinds(t) == ('', ''), kinds(t))
print('A strike or a landing')
for t in STRIKES + LANDINGS:
    check(t[:80], kinds(t)[1] == ('strike' if t in STRIKES else 'landing'), kinds(t))
print('Two outlets, this week')
two = lambda rows: [(t, o) for t, o in zip(rows, ('Reuters', 'AP', 'BBC'))]
check('ship, two outlets: L3', read(two(MOVES[:2]))['level'] == 3, read(two(MOVES[:2])))
check('ship, one outlet twice: L2', read([(MOVES[8], 'El Nuevo Herald'), (MOVES[9], 'El Nuevo Herald')])['level'] == 2)
check('strike, two outlets: L4', read(two(STRIKES[:2]))['level'] == 4)
check('two Russian threat stories are not a strike', read(two(['США нанесут удары по Кубе', 'Трамп заявил, что США нанесут по Кубе новые удары']))['level'] == 0)
check('strike, one outlet: L2', read(two(STRIKES[:1]))['level'] == 2)
check('strike, one outlet, and forces near Cuba on two: L3', read(two(STRIKES[:1]) + two(MOVES[:2]))['level'] == 3)
check('landing, two outlets: L4', read(two(LANDINGS[:2]))['say'].endswith('landed in Cuba.'))
check('social posts do not count', read(two(STRIKES[:2]), feed_type='telegram')['level'] == 0)
check('ten days old does not count', read(two(STRIKES[:2]), days=10)['level'] == 0)
print('ALL PASS' if not bad else '%d FAILED' % bad)
sys.exit(bool(bad))
