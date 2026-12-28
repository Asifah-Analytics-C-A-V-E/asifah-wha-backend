"""Cuba or the US breaks off diplomatic ties: what the pages say (cuba_us_ties.py, December 28, 2026). No level moves.
Run: python tests/test_cuba_us_ties.py"""
import contextlib
import io
import os
import sys
import threading
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
threading.Thread.start = lambda self: None          # no background scans in a test
with contextlib.redirect_stdout(io.StringIO()):
    import cuba_us_ties as T
    import rhetoric_tracker_cuba as C

NOW = datetime(2027, 3, 10, 15, 0, tzinfo=timezone.utc)
bad = 0


def check(name, ok, got=''):
    global bad
    if not ok:
        bad += 1
        print('  FAIL', name, got)


# Headlines of December 28, 2026, in the words of the outlets, and others in the same form.
CUT = [
    ('Cuba orders U.S. diplomats out of Havana after early morning attack', 'out'),
    ('Cuba severs diplomatic ties with US after strikes on Havana shipyard', 'cut:cuba'),
    ('Cuba announces severance of ties with US after strikes on Havana', 'cut:cuba'),
    ('Cuba breaks relations with the US after the attack', 'cut:cuba'),
    ('Cuba breaks diplomatic ties with US after strike on Havana', 'cut:cuba'),
    ('US strikes on Cuba live: Havana breaks ties with US', 'cut:cuba'),
    ('Cuba severs diplomatic relations with the United States after precision strikes', 'cut:cuba'),
    ('Cuba Severs Diplomatic Relations With US After Havana Attack: who 24 outlets blamed', 'cut:cuba'),
    ('Cuba Cuts Diplomatic Ties With US After Havana Airstrikes, Says US Diplomats Must Leave', 'cut:cuba out'),
    ('Cuba Breaks Off Diplomatic Relations With the U.S. and Says American Diplomats Must Leave', 'cut:cuba out'),
    ('Cuba breaks off diplomatic ties with US: foreign minister', 'cut:cuba'),
    ('Cuba, Foreign Minister: “Break in diplomatic relations with the United States”', 'cut:cuba'),
    ('Cuba cuts diplomatic ties with US after strikes on Havana military facility, foreign minister says', 'cut:cuba'),
    ('Cuba has officially severed diplomatic relations with the United States following American strikes', 'cut:cuba'),
    ('EN VIVO: Cuba rompió relaciones diplomáticas con Estados Unidos tras la operación militar en La Habana', 'cut:cuba'),
    ('Cuba rompe relaciones diplomáticas con Estados Unidos tras ataque militar en La Habana', 'cut:cuba'),
    ('Cuba rompe relaciones diplomáticas con EEUU tras el ataque contra La Habana', 'cut:cuba'),
    ('Cuba rompe relaciones con Estados Unidos y expulsa a funcionarios de Trump en La Habana: es oficial', 'cut:cuba out'),
    ('Cuba rompe relaciones diplomáticas con EU y anuncia expulsión de personal diplomático', 'cut:cuba out'),
    ('Régimen cubano rompe relaciones diplomáticas con Washington tras el bombardeo en La Habana', 'cut:cuba'),
    ('Cuba rompe relaciones con Estados Unidos: qué pasa con las embajadas, los migrantes y los vuelos', 'cut:cuba'),
    ('Cuba rompe relacione diplomáticas con EE.UU. tras el ataque militar en La Habana', 'cut:cuba'),
    ('Cuba anuncia la ruptura de relaciones con EE.UU.', 'cut:cuba'),
    ('Cuba anuncia ruptura de relaciones diplomáticas con Estados Unidos tras ataque militar ordenado por Trump', 'cut:cuba'),
    ('Estados Unidos ataca a Cuba, en vivo: La Habana rompe relaciones diplomáticas con Washington', 'cut:cuba'),
    ('Cuba rompe relaciones con EEUU: diplomáticos estadounidenses tendrán que abandonar la isla', 'cut:cuba out'),
    ('Куба объявила о разрыве дипломатических отношений с США', 'cut:cuba'),
    ('古巴宣布与美国断交', 'cut:cuba'),
    ('US cuts diplomatic ties with Cuba', 'cut:us'),
    ('Trump breaks off relations with Cuba', 'cut:us'),
    ('EEUU rompe relaciones diplomáticas con Cuba', 'cut:us'),
    ('After US strike, Cuba severs ties', 'cut:cuba'),
    ('Cuba severs ties with US, orders embassy staff to leave after Havana strike', 'cut:cuba out'),
    ('Havana cuts all remaining diplomatic ties with Washington', 'cut:cuba'),
    ('Díaz-Canel: Cuba breaks relations with United States, will not surrender', 'cut:cuba'),
    ('Cuba announces break in diplomatic ties with U.S. after strike that hurt one', 'cut:cuba'),
    ('Cuba has cut diplomatic ties with the US. What does it mean for migrants?', 'cut:cuba'),
    ('What to know after Cuba severs ties with US', 'cut:cuba'),
    ('Mexico regrets that Cuba broke ties with US', 'cut:cuba'),
    ("Rubio: Cuba's decision to sever ties with US changes nothing", 'cut:cuba'),
    ("US 'not surprised' as Cuba severs diplomatic relations", 'cut:cuba'),
    ('China calls for calm as Cuba breaks off relations with US', 'cut:cuba'),
    ('Cuba corta relaciones diplomáticas con Estados Unidos', 'cut:cuba'),
    ('El Gobierno de Cuba rompe relaciones diplomáticas con EE UU tras el ataque', 'cut:cuba'),
    ('Cuba rompe con Estados Unidos y ordena salir a sus diplomáticos', 'out'),
    ('Tras el ataque de EEUU, Cuba rompe relaciones diplomáticas', 'cut:cuba'),
    ('Ruptura de relaciones entre Cuba y Estados Unidos: qué cambia', 'cut:cuba'),
    ('México lamenta la ruptura de relaciones entre Cuba y EEUU', 'cut:cuba'),
    ('Bruno Rodríguez declara la ruptura de las relaciones diplomáticas con EEUU', 'cut:cuba'),
    ('US diplomats told to leave Cuba as Havana severs ties', 'cut:cuba out'),
    ('US diplomats leave Havana after Cuba cuts ties', 'cut:cuba'),
    ('МИД Кубы: Гавана разрывает дипотношения с США', 'cut:cuba'),
    ('Cuba rompe relações diplomáticas com os EUA após ataque', 'cut:cuba'),
    ('Cuba and Nicaragua break ties with the US', 'cut:cuba'),
    ('Cuba expels US diplomats', 'out'),
    ('Cuba gives American diplomats 72 hours to leave', 'out'),
    ('Cuba ordena la salida de los diplomáticos de EEUU', 'out'),
]

# Threats, calls, questions, history, other countries, other ties, and orders by Washington to its own staff.
NO = [
    'US breaks diplomatic relations with Cuba: on this day in 1961',
    '65 years ago Eisenhower cut ties with Cuba',
    'Cuba could sever ties with US, analysts say',
    'Cuba threatens to break relations with US',
    'Will Cuba break ties with the US?',
    'Venezuela breaks ties with US after strike on Cuba',
    'Nicaragua rompe relaciones con Estados Unidos tras ataque a Cuba',
    'Ecuador breaks off relations with Cuba, US welcomes move',
    'Cuba breaks ties with Israel after US strike',
    'Obama and Castro restore diplomatic relations between US and Cuba in 2015',
    'Díaz-Canel no descarta romper relaciones con EEUU',
    'Congressman urges Trump to cut ties with Cuba',
    'US orders embassy staff to leave Havana',
    'US expels Cuban diplomats',
    'EEUU expulsa a diplomáticos cubanos',
    'Cuba denies it will cut ties with US',
    'Cuba not severing relations with US, minister says',
    'Russia vows to deepen ties with Cuba after US strike',
    'US strike on Cuba breaks international law, says Mexico',
    'Cuba podría romper relaciones con EEUU',
    'Cuba breaks its silence on US relations',
    'Cubans in US cut ties with families over Trump',
    'American Airlines ends flights to Cuba',
    'US company cuts ties with Cuba',
    'Mexico urges US and Cuba to restore ties',
    'Cuba and US hold talks to restore relations',
    'US ends ties between Cuba and Western Union',
    'Colombia calls on Cuba and US not to break relations',
    'Trump: Cuba relations are over if they retaliate',
    'Honduras rompe relaciones con Cuba, celebra EEUU',
    'EU suspends relations with Cuba',
    'Cuba ends relationship with US baseball league',
    'Cuba warns it will break ties with US if attacked again',
    'Florida lawmakers want Trump to break off relations with Cuba',
    'Russia: US broke ties of trust with strike on Cuba',
    'Panama rompe relaciones diplomáticas con Cuba tras presión de EEUU',
    'Costa Rica breaks ties with Cuba at US request',
    'Cuba-US relations at breaking point after strike',
    'US strike on Cuba ends hopes for better relations',
    'Relaciones entre Cuba y EEUU, rotas desde 1961',
    'How Cuba and US broke ties in 1961',
    "Cuba's strongest ally Russia cuts ties with US",
    'US bank ends relationship with Cuban embassy',
    'Cuba breaks off talks with US',
    'Trump says he will end relations with Cuba',
    'Bolivia analiza romper relaciones con EEUU por Cuba',
    'US embassy in Havana tells Americans to leave Cuba',
    'US diplomats leave Cuba',
    'US evacuates diplomats from Havana',
    'Cuba says US diplomats free to stay',
    'Cuba, US agree to restore diplomatic relations',
    'EEUU ordena la salida de sus diplomáticos de La Habana',
    'Trump orders US diplomats out of Cuba',
    'Lawmaker: US should expel Cuban diplomats',
    'Cuba no romperá relaciones con EEUU',
    'ONU pide a Cuba y EEUU no romper relaciones diplomáticas',
]

BACK = [
    'US and Cuba restore diplomatic relations',
    'Cuba and the United States resume diplomatic ties',
    'Cuba y EEUU restablecen relaciones diplomáticas',
    'US reopens embassy in Havana as Cuba ties resume',
]

# (headline or summary, what it says of the flights that return Cuban migrants from the US)
FLIGHTS = [
    ('Cuba canceled migrant return flights from the US', 'stop'),
    ('Rodríguez anunció la suspensión de los vuelos de devolución de migrantes cubanos conforme a los acuerdos migratorios', 'stop'),
    ('Cuba suspends deportation flights from US', 'stop'),
    ('Cuba rompe relaciones con EEUU y suspende los vuelos de deportación', 'stop'),
    ('Cuba is suspending migratory flights returning Cubans from the U.S.', 'stop'),
    ('Cuba will no longer accept deportation flights from US', 'stop'),
    ('Cuba suspende la recepción de vuelos con deportados desde EEUU', 'stop'),
    ('Cuba halts deportation flights', 'stop'),
    ('Cuba interrumpe los vuelos de migrantes desde Estados Unidos', 'stop'),
    ('Cuba also canceled migrant return flights from the US.', 'stop'),
    ('US suspends deportation flights to Cuba', ''),
    ('American Airlines cancels flights to Cuba', ''),
    ('American Airlines cancela vuelos a Cuba', ''),
    ('Cuba could suspend deportation flights', ''),
    ('Venezuela suspends deportation flights from US, Cuba watches', ''),
    ('FAA bars US airlines from Cuban airspace', ''),
    ('Llega a Cuba vuelo con deportados desde EEUU', ''),
    ('ICE deportation flight lands in Havana', ''),
    ('Cuba resumes deportation flights from US', 'back'),
    ('Cuba reanuda los vuelos de deportación desde EEUU', 'back'),
    ('US judge halts deportation flights to Cuba', ''),
]

SPEAKERS = [
    ('Switzerland to represent US interests in Cuba', [('US', 'Switzerland')]),
    ('Suiza representará los intereses de Estados Unidos en Cuba', [('US', 'Switzerland')]),
    ('Swiss embassy will look after American interests in Havana', [('US', 'Switzerland')]),
    ('Mexico to handle Cuban interests in Washington', [('Cuba', 'Mexico')]),
    ('Switzerland could represent US interests in Cuba', []),
    ('Switzerland represented US interests in Cuba until 2015', []),
    ('Switzerland condemns US strike on Cuba', []),
]

for text, want in CUT:
    check('break: ' + text, T.headline(C._fold(text)) == set(want.split()), T.headline(C._fold(text)))
for text in NO:
    check('no break: ' + text, not T.headline(C._fold(text)), T.headline(C._fold(text)))
for text in BACK:
    check('ties back: ' + text, T.headline(C._fold(text)) == {'back'}, T.headline(C._fold(text)))
for text, want in FLIGHTS:
    check('flights: ' + text, T.flights(C._fold(text)) == want, T.flights(C._fold(text)))
for text, want in SPEAKERS:
    check('speaks for: ' + text, T.speakers(C._fold(text)) == want, T.speakers(C._fold(text)))
print('%d headlines read' % (len(CUT) + len(NO) + len(BACK) + len(FLIGHTS) + len(SPEAKERS)))


def item(title, outlet, hours, now=NOW, **more):
    when = (now - timedelta(hours=hours)).isoformat()
    return dict({'title': '%s - %s' % (title, outlet), 'description': '', 'outlet': outlet, 'source': {'name': outlet}, 'published': when, 'publishedAt': when,
                 'url': 'https://x.example/%s' % hours, 'feed_type': 'rss'}, **more)


store = {}
C._redis_get = lambda k: store.get(k)
C._redis_set = lambda k, v, ttl=None: store.update({k: v}) or True


def scan(*items, now=NOW, fresh=False):
    if fresh:
        store.clear()
    return C._us_ties(list(items), now)


A, B = item('Cuba severs diplomatic ties with US after strikes on Havana shipyard', 'Reuters', 5), item('Cuba rompe relaciones diplom\u00e1ticas con EEUU', 'Infobae', 4)
OUT1, OUT2 = item('Cuba orders U.S. diplomats out of Havana', 'AP', 4), item('Cuba expels US diplomats', 'CNN', 3)
FLY1, FLY2 = item('Cuba suspends deportation flights from US', 'BBC', 3), item('Cuba suspende los vuelos de deportaci\u00f3n desde EEUU', 'El Pais', 2)

print('Two outlets for each part')
check('one outlet: nothing', scan(A, fresh=True) is None)
check('one outlet twice: nothing', scan(A, item('Cuba breaks relations with the US', 'Reuters', 2), fresh=True) is None)
check('Cuban state media does not count', scan(A, item('Cuba rompe relaciones con EEUU', 'Granma', 2, url='https://www.granma.cu/a'), fresh=True) is None)
check('a social post does not count', scan(A, item('Cuba breaks ties with US', 'r/cuba', 2, feed_type='reddit'), fresh=True) is None)
s = scan(A, B, OUT1, FLY1, fresh=True)
check('two outlets: a break, by Cuba, dated by the first report', s and s['by'] == 'cuba' and s['first'][:10] == '2027-03-10', s)
check('the order and the flights wait for a second outlet', 'diplomats_out' not in s and 'flights_stop' not in s)
w = T.words(s, NOW)
check('and the text does not name them', 'told US diplomats' not in w['line'] and w['flights'] == '' and len(w['effects']) == 1)
s = scan(A, B, OUT1, OUT2, FLY1, FLY2, fresh=True)
w = T.words(s, NOW)
check('with two outlets each, the text names them', 'Cuba also told US diplomats to leave.' in w['line'] and 'stopped the flights' in w['flights'] and len(w['effects']) == 2, w)
check('the flights alone make no line', scan(FLY1, FLY2, fresh=True) is None)
s2 = scan(A, B, item('Switzerland to represent US interests in Cuba', 'AP', 2), fresh=True)
check('one outlet on the speaking country: not confirmed', 'no country is confirmed yet' in T.words(s2, NOW)['region'])
s2 = scan(A, B, item('Switzerland to represent US interests in Cuba', 'AP', 2), item('Swiss embassy will look after American interests in Havana', 'BBC', 1), fresh=True)
check('two outlets: it is named', 'Switzerland will speak for the US in Cuba' in T.words(s2, NOW)['region'], s2)
us = scan(item('US cuts diplomatic ties with Cuba', 'Reuters', 5), item('Trump breaks off relations with Cuba', 'CNN', 4), fresh=True)
check('the US does it: the text says so', T.words(us, NOW)['fact'].startswith('Two or more outlets report that the US broke off'), us)

print('It fades, and it ends')
scan(A, B, fresh=True)
kept = scan(now=NOW + timedelta(days=9))
check('it stays when the headlines leave the window', kept and kept['first'][:10] == '2027-03-10')
w = T.words(kept, NOW + timedelta(days=9))
check('after a week: one dated sentence', w['phase'] == 'past' and w['page'] == 'Cuba broke off diplomatic ties with the US on March 10, 2027.' and w['effects'] == [], w)
check('no headline for 61 days: gone', scan(now=NOW + timedelta(days=61)) is None and scan(now=NOW + timedelta(days=62)) is None)
scan(A, B, fresh=True)
later = NOW + timedelta(days=20)
r1, r2 = item('US and Cuba restore diplomatic relations', 'Reuters', 5, later), item('Cuba y EEUU restablecen relaciones diplom\u00e1ticas', 'El Pais', 4, later)
check('one outlet says the ties are back: it stays', scan(r1, now=later) is not None)
check('two outlets: it ends', scan(r1, r2, now=later) is None)
check('and it stays ended', scan(r1, r2, now=later + timedelta(hours=12)) is None and scan(now=later + timedelta(days=9)) is None)
scan(A, B, FLY1, FLY2, fresh=True)
got = scan(item('Cuba resumes deportation flights from US', 'AP', 5, later), item('Cuba reanuda los vuelos de deportaci\u00f3n desde EEUU', 'BBC', 3, later), now=later)
check('the flights are back: only that part ends', got and 'flights_stop' not in got, got)

print('The pages')
s = scan(A, B, OUT1, OUT2, FLY1, FLY2, fresh=True)
w = T.words(s, NOW)
so = {'indicators': [{'icon': 'x', 'text': 'old'}]}
check('Cuba: its own lines, first', [i['text'][:12] for i in T.into_so_what(so, w)['indicators']] == ['Diplomatic t', 'Return fligh', 'old'] and len(so['indicators']) == 1)
check('Cuba: nothing to say changes nothing', T.into_so_what(so, None) is so and T.into_effects(['a'], None) == ['a'])
check('the harm report stays the first effect', T.into_effects(['harm', 'Russia'], w)[0] == 'harm' and T.into_effects(['harm', 'Russia'], w)[-1] == 'Russia')
page = {'theatre_level': 3, 'so_what': {'bullet_points': ['a', 'No specific country is targeted.']}}
got = T.on_us_page(dict(page), s, NOW)
check('US: the break leads the points, and the level stays', got['theatre_level'] == 3 and got['so_what']['bullet_points'][0].startswith('Two or more outlets report that Cuba broke off') and got['so_what']['bullet_points'][1:] == ['a'], got)
check('US: an old answer from Cuba adds nothing', T.on_us_page(dict(page), s, NOW + timedelta(days=4)) == page)
check('US: no break adds nothing', T.on_us_page(dict(page), None, NOW) == page and T.on_us_page(dict(page), {}, NOW) == page)
check('every sentence of judgment is marked', all('we judge' in x.lower() for x in (w['cuba'], w['flights'], w['world'])))
print('The reports go along with the lines')
found = T.effect_reports(s, w)
check('two outlets or more behind each line, with title, link and date', set(found) == set(w['effects']) and len(w['effects']) == 2 and
      all(len({r['outlet'] for r in rows}) >= 2 and all(r['title'] and r['url'] and r['when'] for r in rows) for rows in found.values()), found)
later = scan(now=NOW + timedelta(days=3))
check('they stay when the headlines leave the window', T.effect_reports(later, T.words(later, NOW + timedelta(days=3))) == found)
check('an older saved state has none, and nothing fails', T.effect_reports({k: v for k, v in s.items() if not k.endswith('reports')}, w) == {} and T.effect_reports(None, None) == {})
import wha_regional_bluf as B
act = {'at': 4, 'say': 'The US struck Havana.', 'item': {'title': 'US strikes Havana', 'outlet': 'Reuters', 'url': 'https://example.com/1'}, 'effects': ['No deaths are confirmed.'] + w['effects'], 'effect_reports': found}
why = B._level_reason('cuba', {'levels': {'threat': 4}, 'raw': {'level_act': act}})
check('the regional page passes them on', why['effects'][1:] == w['effects'] and why['effect_reports'] == found, why)
act.pop('effect_reports')
check('and does without them', B._level_reason('cuba', {'levels': {'threat': 4}, 'raw': {'level_act': act}}).get('effect_reports') == {})
started = []
threading.Thread.start = lambda self: started.append(self.name)
with contextlib.redirect_stdout(io.StringIO()):
    same = C._tell_us_page({'state': 'strike'}, {'state': 'strike'})
    news = C._tell_us_page({'state': 'strike'}, {'state': 'strike'}, T.parts(None) != T.parts(s))
check('the break is news for the US page once', not same and news and started == ['us_after_cuba'] and T.parts(s) == T.parts(dict(s, ts='later', seen='later')), started)
for junk in (None, {}, 'x', {'first': 'x'}, {'first': None}):
    check('bad saved state: %s' % str(junk), T.read([], junk, NOW) is None)

print('FAILED %d' % bad if bad else 'ALL PASS')
sys.exit(1 if bad else 0)
