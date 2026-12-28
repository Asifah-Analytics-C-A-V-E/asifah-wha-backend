"""Run: python tests/test_strike_signs.py. No network. Real headlines: strike_headlines.tsv, and by day in strike_timeline.tsv."""
import contextlib
import io
import os
import sys
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import threading
threading.Thread.start = lambda self: None
import strike_signs as S
with contextlib.redirect_stdout(io.StringIO()):
    import rhetoric_tracker_cuba as C

bad = 0


def check(name, ok, got=''):
    global bad
    bad += not ok
    print('   [%s] %s %s' % ('PASS' if ok else 'FAIL', name, '' if ok else got))


def lines(name):
    with open(os.path.join(HERE, name), encoding='utf-8') as f:
        return [l.rstrip('\n').split('\t') for l in f if l.strip() and not l.startswith('#')]


# Profiles for the test only. Cuba's is the one that is switched on.
def other(i, name, names, actor='us', bases=None):
    return {'id': i, 'name': name, 'names': names, 'actor': actor, 'bases': bases, 'live': False}


P = {'cuba': S.CUBA,
     'venezuela': other('venezuela', 'Venezuela', r'\bvenezuel\w+|\bcaracas\b', bases=r'\bpuerto rico\b|\bcaribbean\b'),
     'iran': other('iran', 'Iran', r'\biran(?:ian|ians)?\b|\btehran\b', bases=r'\bmiddle east\b|\bdiego garcia\b'),
     'mexico': other('mexico', 'Mexico', r'\bmexic\w+'), 'greenland': other('greenland', 'Greenland', r'\bgreenland\w*'),
     'lebanon': other('lebanon', 'Lebanon', r'\bleban\w+|\bbeirut\b', actor='israel'),
     'iran_il': other('iran_il', 'Iran', r'\biran(?:ian|ians)?\b', actor='israel'), 'colombia': other('colombia', 'Colombia', r'\bcolombia\w*'),
     'taiwan': other('taiwan', 'Taiwan', r'\btaiwan\w*', actor='china'), 'poland': other('poland', 'Poland', r'\bpol(?:and|ish)\b', actor='russia'),
     'moldova': other('moldova', 'Moldova', r'\bmoldov\w+', actor='russia')}

print('1. Real headlines')
KNOWN = {"Pentagon prepares for massive 'final blow' of Iran war",
         'Trump administration planning new mission in Mexico against cartels, U.S. officials say',
         'EEUU y Cuba elevan el pulso con filtraciones sobre un posible plan militar', 'From Lebanon to Iran: Israel weighs coordinated military strikes',
         'NYT: Expanded Iran war plans complicated U.S. preparations', 'U.S. military aircraft remain active near Cuba after strike'}
hits, total, false = 0, 0, []
for country, want, group, _, title in lines('strike_headlines.tsv'):
    t, p = S.fold(title), P[country]
    after = group.startswith('after')
    got = ''.join({'report': k, 'aside': k.lower()}.get(f(t, p), '') for k, f in (('P', lambda t, p: S.planning(t, p, after)), ('A', S.aircraft), ('D', S.diplomats)))
    total += 1
    ok = not got if want == 'Q' else want in got
    hits += ok
    if want == 'Q' and got:
        false.append(title)
    if not ok and title not in KNOWN:
        check(title, False, got or 'nothing')
check('%d of %d read right; the six others are known' % (hits, total), total - hits == len(KNOWN) == 6 and total == 274, (hits, total))
check('one false hit, on Iran, and none on Cuba', false == ['NYT: Expanded Iran war plans complicated U.S. preparations'], false)

print('2. Cuba by day, from the reports that were out')
ROWS = lines('strike_timeline.tsv')
STRIKE = datetime(2026, 12, 28, 6, tzinfo=timezone.utc)


def item(title, outlet, when, i=0):
    return {'title': title, 'outlet': outlet, 'source': {'name': outlet}, 'publishedAt': when, 'url': 'https://example.com/%s' % i, 'feed_type': 'rss'}


def day(d, extra=()):
    now = datetime.fromisoformat('2026-' + d + 'T16:00:00+00:00')
    return S.read([item(t, o, w + 'T15:00:00+00:00') for w, o, t in ROWS if w <= '2026-' + d] + list(extra), S.CUBA, now, struck_at=STRIKE if now > STRIKE else None)


for d, level, on, why in (
    ('04-14', 2, False, 'one newsroom'), ('04-15', 3, False, 'two newsrooms: a false alarm, no strike came'), ('04-23', 0, False, 'faded by itself'),
    ('07-16', 2, False, 'five papers, one newsroom'), ('08-14', 0, False, 'the option fades'), ('09-26', 2, False, 'one newsroom'),
    ('12-17', 2, False, 'one newsroom'), ('12-18', 3, False, 'CNN and ABC'), ('12-24', 3, True, 'planning and ships'),
    ('12-27', 3, True, 'all four'), ('12-28', 0, False, 'after the strike the old signs are spent')):
    r = day(d)
    check('%s L%d, banner %s: %s' % (d, level, 'on' if on else 'off', why), (r['level'], bool(r['banner'])) == (level, on), (r['level'], bool(r['banner'])))
b = day('12-27')['banner']
check('the banner names four signs', b['count'] == 4 and [s['kind'] for s in b['signs']] == list(S.KINDS))
check('it does not predict', 'will strike' not in str(b) and 'can also be pressure alone' in b['text'])
check('it ends by itself', datetime.fromisoformat(b['until']) <= datetime(2027, 1, 3, 16, tzinfo=timezone.utc), b['until'])

print('3. One story counts once')
NOW = datetime(2026, 12, 20, 12, tzinfo=timezone.utc)


def level(*rows, **k):
    p = dict(S.CUBA, **k)
    return S.read([item(t, o, (NOW - timedelta(hours=5)).isoformat(), i) for i, (t, o) in enumerate(rows)], p, NOW)['level']


A = 'US weighs military strikes on Cuba'
check('five papers that cite the New York Times: L2', level(*[(A + ', NYT reports', 'Paper %d' % i) for i in range(5)]) == 2)
check('"- NYT" at the end still names the source', level((A + ' - NYT', 'TASS'), ('U.S. steps up planning for possible Cuba strikes', 'The New York Times')) == 2)
check('two papers with no source named: L2', level((A, 'Paper 1'), ('Pentagon prepares possible attack on Cuba', 'Paper 2')) == 2)
check('two newsrooms: L3', level((A, 'Reuters'), ('Pentagon prepares possible attack on Cuba', 'CNN')) == 3)
check('one newsroom and an official on the record: L3', level((A, 'Reuters'), ('Pentagon says it is preparing military options for Cuba', 'Paper 2')) == 3)
check('asides alone: nothing', level(('US warship filmed off Cuba as Trump weighs strike', 'Reuters'), ('Navy ship seen off Cuba as Trump weighs military options', 'CNN')) == 0)
check('two outlets on tankers: L3', level(('US tankers fly to Florida near Cuba', 'EFE'), ('More refueling planes deploy as Cuba tensions grow in Washington', 'Newsweek')) == 3)
check('a base alone, with no country: nothing', level(('19 US tankers head to Florida', 'EFE'), ('Tankers arrive in Florida, US Air Force confirms', 'DW')) == 0)
check('oil tankers: nothing', level(('US seizes tankers that head to Cuba with oil', 'EFE'), ('Oil tankers arrive in Cuba, US says', 'DW')) == 0)
check('state media do not count', S.read([item(A, 'Granma', NOW.isoformat()), item(A, 'CNN', NOW.isoformat())], S.CUBA, NOW, skip=lambda a, o: o == 'granma')['signs']['planning']['grade'] == 'single_source')
check('switched off: read, no level', level((A, 'Reuters'), ('Pentagon prepares possible attack on Cuba', 'CNN'), live=False) == 0)
check('one ripple missing: no level', level((A, 'Reuters'), ('Pentagon prepares possible attack on Cuba', 'CNN'), ripple=dict(S.CUBA['ripple'], world='')) == 0)
check('a failed search stops nothing', S.feeds(S.CUBA, lambda u: b'<html>no') == [] and S.feeds(S.CUBA, lambda u: None) == [])

print('3b. After a strike')
HOUR = datetime(2026, 12, 28, 16, tzinfo=timezone.utc)


def after(*rows):
    return S.read([item(t, o, '2026-12-28T12:00:00+00:00', i) for i, (t, o) in enumerate(rows)], S.CUBA, HOUR, struck_at=STRIKE)


LOOKS_BACK = (('Trump says Cuba is \u2018ready to talk\u2019 following U.S. military strikes', 'Politico'), ('Trump says no more attacks on Cuba planned', 'The Times of Israel'),
              ('US F-35 fighter jets strike naval shipyard in Cuba, FAA restricts flights', 'AeroTime'),
              ('D\u00edaz-Canel responde a ataque de Estados Unidos y advierte que Cuba est\u00e1 preparada para defenderse', 'R\u00e9cord'))
DEPLOYED = ('As\u00ed es el despliegue de EEUU en torno a Cuba: una fragata de guerra, helic\u00f3pteros, cazas F-35, aviones cisterna... y un buque hospital', '20 Minutos')
r = after(*LOOKS_BACK)
check('news of the strike is no sign of the next one', not r['signs'] and r['banner'] is None, r['signs'])
r = after(DEPLOYED, *LOOKS_BACK)
check('the first scan after the strike: one report on aircraft, L2, no banner', list(r['signs']) == ['aircraft'] and r['level'] == 2 and r['banner'] is None, (r['signs'].keys(), r['level']))
r = after(('Pentagon briefs Congress on Cuba strike', 'Reuters'), ('White House reviews planned Cuba strike, officials say', 'CNN'))
check('a briefing on the strike that was: nothing', not r['signs'], r['signs'])
ORDER = (('Trump orders new strikes on Cuba drone sites', 'Reuters'), ('Trump ordena nuevos ataques contra Cuba', 'EFE'))
r = after(*ORDER)
check('an order for a new strike is planning, L3 at most', r['level'] == 3 and list(r['signs']) == ['planning'], r['signs'])
check('one report of it: L2', after(*ORDER[:1])['level'] == 2)
for t in ('Trump orders US military strike against Cuba after months of pressure', 'Trump orders no more strikes on Cuba', 'Trump cancels order for new strikes on Cuba',
          'Trump denies he ordered new strikes on Cuba', 'Judge orders new hearing on Cuba strike', 'Trump orders new sanctions after Cuba strike',
          "Cuban president condemns 'cowardly' US strike ordered by Trump", 'Trump orders new strikes on Iran, Cuba says it is next'):
    check('no order for another strike on Cuba: ' + t, not after((t, 'Reuters'))['signs'], after((t, 'Reuters'))['signs'])
OUT = (('Cuba orders U.S. diplomats to leave as it severs remaining ties', 'NBC 6 South Florida'), ('Cuba rompe relaciones con Estados Unidos y ordena la salida de sus diplom\u00e1ticos', 'CiberCuba'))
check('Cuba sends the US diplomats home: no sign of a strike', not after(*OUT)['signs'], after(*OUT)['signs'])
check('the US takes its own staff out: a sign', 'diplomats' in after(('US orders embassy staff to leave Cuba', 'Reuters'), ('US evacuates embassy in Havana', 'CNN'))['signs'])
import cuba_scenario_watch as W


def talks(t):
    return bool(W._grade_signals([item(t, 'Reuters', '2026-12-28T12:00:00+00:00')], [W.US_OFFRAMP])[0]['items'])


# Written for this test.
for want, group in ((True, (
    'US ready for talks with Cuba despite severed ties',
    'Mexico offers to mediate between US and Cuba after Havana breaks ties',
    'Trump says he is open to talks with Cuba after Havana severs diplomatic relations',
    'Pope calls for dialogue between US and Cuba after break in ties, as Cuba cuts diplomatic ties',
    'México ofrece mediación entre Cuba y Estados Unidos tras la ruptura de relaciones',
    'Brasil pide diálogo a EEUU y Cuba tras ruptura de relaciones',
    'US-Cuba talks to resume in Mexico after Havana expels diplomats',
    'Cuba rompe relaciones con EEUU pero dice estar dispuesta al diálogo',
    'Trump says Cuba wants talks after US strikes',
)), (False, (
    'Cuba severs ties, ends dialogue with US',
    'Cuba severs ties with US, rejects talks',
    'Cuba severs ties with US and refuses to hold talks',
    'Cuba expels US diplomats, not ready for talks',
    'Cuba rompe relaciones con EEUU y rechaza el diálogo',
    'Cuba orders U.S. diplomats to leave as it severs remaining ties, talks collapse',
    'Cuba announces it is severing diplomatic relations and orders US diplomatic personnel to leave, ending dialogue',
    'Cuba severs ties with US, says no to talks',
    'Cuba severs ties with US after talks fail',
))):
    for t in group:
        check('%s: %s' % ('talks' if want else 'not talks', t), talks(t) == want)
for want, group in ((True, (
    'US orders embassy staff to leave Cuba',
    'State Department orders evacuation of US embassy in Havana',
    'Estados Unidos evacua su embajada en La Habana',
    'US embassy in Cuba orders staff to leave',
    'US diplomats ordered to leave Cuba by State Department',
    'Spain to evacuate embassy staff from Cuba after US strike',
    'Trinidad and Tobago withdraws diplomats from Cuba',
    'Canada tells embassy staff to leave Cuba',
    'US diplomats leave Cuba as State Department shuts embassy',
)), (False, (
    'US diplomats told to leave Cuba by Havana',
    'US embassy staff given 48 hours to leave Cuba',
    'US diplomats ordered to leave Cuba by Havana',
    'American diplomats must leave Cuba, Havana says',
    'US diplomats have 72 hours to leave Havana',
    'Diplomáticos de EEUU tienen 72 horas para salir de Cuba',
    'US embassy staff ordered out of Havana by the Cuban government to leave within days',
    'US diplomats asked to leave Cuba by the Cuban government',
    'Havana gives US embassy staff 48 hours to leave',
    'Cuba closes US embassy in Havana',
    'US diplomats leave Cuba after Havana severs ties',
    'US diplomats given a week to leave Cuba',
    'Personal de la embajada de EEUU debe abandonar Cuba en 72 horas, dice La Habana',
))):
    for t in group:
        check('%s: %s' % ('a sign' if want else 'no sign', t), bool(S.diplomats(S.fold(t), S.CUBA)) == want)
AGAIN = (('Pentagon prepares further strikes on Cuba, officials say', 'Reuters'), ('Trump weighs second strike on Cuba after Havana attack', 'CNN'))
check('a plan for another strike still counts: L3', after(*AGAIN)['level'] == 3, after(*AGAIN)['signs'])
b = after(DEPLOYED, ('US tankers fly to Florida near Cuba after the strike', 'EFE'), *AGAIN)['banner']
check('and with aircraft the banner is on', bool(b) and 'after the strike' in b['title'], b)

print('4. The whole scan of Cuba')
kept = {}


def scan(*event, days=0):
    now = datetime.now(timezone.utc)
    kept.clear()
    C._fetch_all_articles = lambda: [item(t + ' - ' + o, o, (now - timedelta(days=days, hours=3 + i / 10.0)).isoformat(), i) for i, (t, o) in enumerate(event)]
    C._redis_get, C._redis_lpush_trim = kept.get, lambda *a, **k: None
    C._redis_set = lambda k, v, ttl=None: kept.update({k: v}) or True
    C.fetch_scenario_articles, C._fetch_reddit_cuba = (lambda *a, **k: ([], {})), (lambda *a, **k: [])
    C.BUTTERFLY_AVAILABLE = C._CADENCE_AVAILABLE = C._PATRON_AXIS_AVAILABLE = False
    C._feed_bytes = lambda url: None
    with contextlib.redirect_stdout(io.StringIO()):
        return C.run_cuba_rhetoric_scan(force=True)


PLAN = (('US weighs military strikes on Cuba', 'Reuters'), ('Pentagon ramps up planning for possible operation in Cuba', 'CNN'))
AIR = (('Air Force tankers descend on Florida as Cuba tensions mount', 'Newsweek'), ('EE.UU. envía a Florida aviones cisterna en plena tensión por Cuba', 'EFE'))
LEAVE = (('Trinidad and Tobago withdraws diplomats from Cuba', 'Rio Times'), ('Trinidad and Tobago recalls diplomats from Cuba', 'CBS News'))
HIT = (('US launches airstrikes on Cuba', 'Reuters'), ('EEUU bombardea Cuba', 'El Pais'))
# The loudest talk that this tracker knows, from one voice, and a plan beside it.
TALK = (('Trump issues ultimatum to Cuba, threatens military action and naval blockade', 'Paper 1'),)
for name, event, want, on in (
    ('nothing', (), None, False), ('one report', PLAN[:1], 2, False), ('two newsrooms', PLAN, 3, False), ('tankers', AIR, 3, False),
    ('planning and tankers', PLAN + AIR, 3, True), ('diplomats alone lift nothing', LEAVE, 'same as nothing', False),
    ('loud talk and a plan', TALK + PLAN + AIR, 3, True), ('a strike, and the plan from before it', HIT + PLAN + AIR, 4, None)):
    r = scan(*event)
    lv, ban = r.get('theatre_level'), bool(r.get('strike_preparation'))
    if want is None:
        base = want = lv
    want = base if isinstance(want, str) else want
    check('%s: L%s' % (name, want), r.get('success') and lv == want and (on is None or ban == on), (r.get('error'), lv, ban))
r = scan(*PLAN)
check('the page says why', 'Two or more outlets' in str(r['level_act']['say']) and 'In the world' in r['level_act']['say'], r['level_act'])
check('the US line follows to L3, not L4', kept['spoke:us:cuba']['level'] == 3, kept['spoke:us:cuba']['level'])
check('a week later it is gone', scan(*(PLAN + AIR), days=7.5).get('strike_preparation') is None and not kept[C.RHETORIC_CACHE_KEY]['strike_signs']['signs'])
S_READ = S.read
S.read = lambda *a, **k: 1 / 0
check('an error in the module stops no scan', scan(*PLAN).get('success') is True)
S.read = S_READ

print('ALL PASSED' if not bad else '%d FAILED' % bad)
sys.exit(1 if bad else 0)
