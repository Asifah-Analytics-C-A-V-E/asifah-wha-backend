"""Run: python tests/test_haiti_el_salvador.py. No network. Headlines written in the style of Dec 2026 news,
plus made-up ones for events that have not happened."""
import contextlib
import io
import os
import sys
import threading
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
threading.Thread.start = lambda self: None
import wha_rhetoric_engine as E
import haiti_hold as H
import level_reasons
import us_spokes
import wha_regional_bluf as B
import rhetoric_tracker_haiti as HT
import rhetoric_tracker_el_salvador as SV

NOW = datetime.now(timezone.utc)
bad = 0
STORE = {}


def check(name, ok, got=''):
    global bad
    bad += not ok
    print('   [%s] %s %s' % ('PASS' if ok else 'FAIL', name, '' if ok else got))


def rows(items, days=1, now=None):
    when = ((now or NOW) - timedelta(days=days)).isoformat()
    return [{'title': t, 'source': o, 'url': 'https://%s.example/%d' % (o.lower().replace(' ', ''), i), 'published': when,
             'feed_type': 'google_news', 'language': 'en'} for i, (t, o) in enumerate(items)]


E.redis_get = lambda k: STORE.get(k)
E.redis_set = lambda k, v, ttl_hours=13: STORE.__setitem__(k, v) or True
E.redis_lpush_trim = lambda *a, **k: True


def _fake_cmd(args):
    if args[0] == 'GET':
        return STORE.get(args[1])
    if args[0] == 'SET':
        STORE[args[1]] = args[2]
        return 'OK'


us_spokes._cmd = _fake_cmd


def scan(mod, items):
    t = mod.tracker
    for f in ('fetch_rss', 'fetch_gdelt', 'fetch_newsapi', 'fetch_brave', 'fetch_social'):
        setattr(t, f, lambda *a, **k: [])
    t.fetch_google = lambda: items
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        r = t._scan(7)
    r['_log'] = out.getvalue()
    return r


HAITI_WEEK = rows([
    ('Salvadoran troops launch offensive against 5 Segond gang in Village-de-Dieu, Port-au-Prince', 'Haiti Libre'),
    ('Haiti: Salvadoran soldiers storm gang positions in Martissant', 'Diario Libre'),
    ('Gang attacks killed 297 people in Carrefour, Haiti, UN says', 'UN News'),
    ('Haiti: 297 killed in gang attacks in Carrefour in eight days', 'Reuters'),
    ('Dominican Republic deports 31,000 Haitians in November', 'Listin Diario'),
    ('Haitians expelled from the Dominican Republic say they lost everything', 'AP'),
    ('El Salvador replaces 293 soldiers who chose to leave Haiti', 'EFE'),
    ('293 Salvadoran soldiers leave Haiti, volunteers take their place', 'Latin Times'),
    ('Haiti electoral council publishes list of candidates for July vote', 'Le Nouvelliste'),
    ('US sends C-130 flights with supplies to Haiti police', 'Miami Herald'),
    ('More than 39,000 people displaced by gang violence in Haiti', 'OCHA'),
    ('300 Bangladeshi soldiers arrive in Haiti for the Gang Suppression Force', 'Le Nouvelliste'),
])

print('HAITI')
r = scan(HT, HAITI_WEEK)
check('L4 on the December news', r['theatre_level'] == 4, (r['theatre_level'], r['_log'][-800:]))
check('the rotation of 293 soldiers is not L5', r['level_hold']['floor'] == 4, r['level_hold'])
check('mass killing seen by two outlets', any(t['id'] == 'mass_killing' and t['grade'] == 'corroborated' for t in r['tripwires_global']),
      [(t['id'], t['grade']) for t in r['tripwires_global']])
check('no pull-out trigger', not any(t['id'] == 'salvadoran_pullout' for t in r['tripwires_global']))
check('four lines written', set(r['spokes_written']) == {'el_salvador', 'haiti_gangs', 'us', 'dominican_republic'}, r['spokes_written'])
import json
line = lambda h, c: json.loads(STORE['spoke:%s:%s' % (h, c)])
for hub, lean in (('el_salvador', 'support'), ('haiti_gangs', 'pressure'), ('dominican_republic', 'migration')):
    p = line(hub, 'haiti')
    check('%s line is lit with a headline and an outlet (%s)' % (hub, lean), p['level'] >= 2 and p['lean'] == lean and '"' in p['top_signal'], (p['level'], p['lean'], p['top_signal']))
    check('%s line has a plain sentence' % hub, bool(p['plain']), p)
print('   ', r['level_explainer']['sentence'])

STORE.clear()
r = scan(HT, rows([('Haiti celebrates Christmas mass in Cap-Haïtien', 'AP'), ('Haiti football team wins friendly match', 'BBC')]))
check('L4 holds in a quiet week', r['theatre_level'] == 4, r['theatre_level'])
r = scan(HT, [])
check('L4 holds with no articles', r['theatre_level'] == 4, r['theatre_level'])

for name, two, key in (
        ('government falls', [("Haiti's prime minister resigns as gangs advance", 'AP'), ('Haiti PM Fils-Aimé steps down', 'Reuters')], 'government'),
        ('gangs take the airport', [("Gangs seize Haiti's main airport", 'AP'), ('Haiti airport falls to gangs', 'Reuters')], 'ports')):
    STORE.clear()
    r = scan(HT, rows(two[:1]))
    check('one outlet is not enough: ' + name, r['theatre_level'] == 4, r['theatre_level'])
    STORE.clear()
    r = scan(HT, rows(two))
    check('L5 on two outlets: ' + name, r['theatre_level'] == 5 and r['level_hold']['trigger'] == key, (r['theatre_level'], r['level_hold']))
    data = {'raw': r, 'levels': {'threat': r['theatre_level']}}
    why = B._level_reason('haiti', data)
    check('the summary names it', why['level'] == 5 and H.SAYS_LEAD[key][:20] in why['text'], why['text'])
    r = scan(HT, rows([('Haiti market reopens', 'AP')]))
    check('L5 stays the next day', r['theatre_level'] == 5, r['theatre_level'])
    rec = STORE[H.KEY]
    rec['five_last'] = (NOW - timedelta(days=9)).isoformat()
    r = scan(HT, rows([('Haiti market reopens', 'AP')]))
    check('back to L4 after 7 days', r['theatre_level'] == 4, r['theatre_level'])
    print('     ', why['text'][:260])

print('WHO TAKES OVER')
FELL = [("Haiti's prime minister resigns as gangs advance", 'AP'), ('Haiti PM Fils-Aimé steps down', 'Reuters')]
HEIR = [('Haiti: new prime minister sworn in after Fils-Aimé resignation', 'AP'), ("Haiti's council names interim prime minister", 'Reuters')]
STORE.clear()
r = scan(HT, rows(FELL + HEIR))
check('the government falls and someone takes over: L4', r['theatre_level'] == 4 and 'someone took over' in r['level_hold']['line'], (r['theatre_level'], r['level_hold']))
STORE.clear()
r = scan(HT, rows(FELL))
check('nobody has taken over yet: L5', r['theatre_level'] == 5, r['theatre_level'])
r = scan(HT, rows(FELL + HEIR[:1]))
check('one outlet on a successor is not enough', r['theatre_level'] == 5, r['theatre_level'])
r = scan(HT, rows(FELL + HEIR))
check('two outlets on a successor: back to L4', r['theatre_level'] == 4, r['theatre_level'])
r = scan(HT, rows(FELL))
check('late reports of the same fall do not bring L5 back', r['theatre_level'] == 4, r['theatre_level'])
STORE.clear()
r = scan(HT, rows(HEIR))
check('a successor with no fall changes nothing', r['theatre_level'] == 4 and not STORE[H.KEY].get('heir'), STORE[H.KEY])
for t in ('Haïti : un nouveau premier ministre nommé', 'Haití: nuevo primer ministro asume el cargo', 'Garry Conille sworn in as Haiti prime minister', 'Transitional council takes power in Haiti', 'Haiti appoints Jean as interim prime minister'):
    check('took over: ' + t, H.is_successor(t))
for t in ('Haiti may name a new prime minister', 'Haiti without a prime minister as council fails to name successor', 'New police chief sworn in in Haiti', 'Who will be the new prime minister of Haiti?', 'US calls for new government in Haiti', 'Dominican Republic: new prime minister visits'):
    check('nobody took over: ' + t, not H.is_successor(t))

print('A FORCE THAT LEAVES')
EXIT = [('El Salvador withdraws troops from Haiti', 'AP'), ('Last Salvadoran soldiers leave Haiti', 'Reuters')]
LOST = [('Gangs retake Martissant after Salvadoran troops leave', 'AP'), ('Haiti gangs return to Village-de-Dieu', 'Reuters')]
red = lambda r: next(l['status'] for l in r['red_lines'] if l['id'] == 'vacuum')
STORE.clear()
r = scan(HT, HAITI_WEEK)
check('a normal week: the vacuum line is only watched', red(r) == 'WATCHING', red(r))
STORE.clear()
r = scan(HT, rows(EXIT))
check('an exit alone stays L4', r['theatre_level'] == 4 and not r['level_hold']['trigger'], (r['theatre_level'], r['level_hold']))
check('an exit alone brings the red line near, not across', red(r) == 'APPROACHING', red(r))
check('the page says what would change it', 'If gangs take back ground by' in r['level_hold']['line'], r['level_hold']['line'])
print('     ', r['bluf'])
print('     ', r['level_hold']['line'])
check("El Salvador's own hold ends", bool(STORE[H.KEY].get('sv_left')), STORE[H.KEY])
r = scan(HT, rows(LOST[:1]))
check('one outlet on lost ground is not enough', r['theatre_level'] == 4, r['theatre_level'])
r = scan(HT, rows(LOST))
check('two outlets on lost ground after the exit: L5', r['theatre_level'] == 5 and r['level_hold']['trigger'] == 'vacuum' and red(r) == 'BREACHED', (r['theatre_level'], red(r)))
print('     ', r['bluf'])
why = B._level_reason('haiti', {'raw': r, 'levels': {'threat': 5}})
check('the summary names it', why['level'] == 5 and 'A foreign force left Haiti' in why['text'], why['text'])
print('     ', why['text'][:260])
r = scan(HT, rows([('Haiti market reopens', 'AP')]))
check('L5 stays the next day', r['theatre_level'] == 5, r['theatre_level'])
STORE[H.KEY]['five_last'] = (NOW - timedelta(days=9)).isoformat()
r = scan(HT, rows([('Haiti market reopens', 'AP')]))
check('back to L4 after 7 days', r['theatre_level'] == 4, r['theatre_level'])
STORE.clear()
r = scan(HT, rows(LOST))
check('lost ground with nobody gone stays L4', r['theatre_level'] == 4, r['theatre_level'])
STORE.clear()
scan(HT, rows(EXIT))
STORE[H.KEY]['left_last'] = (NOW - timedelta(days=31)).isoformat()
r = scan(HT, rows(LOST))
check('the watch ends after 30 days', r['theatre_level'] == 4 and 'left_since' not in r['level_hold'], r['level_hold'])
STORE.clear()
r = scan(HT, rows(EXIT + [('Chilean troops replace Salvadoran soldiers in Haiti', 'EFE')]))
check('a named replacement: L4, and the page says so', r['theatre_level'] == 4 and 'name a replacement' in r['level_hold']['line'], r['level_hold']['line'])
r = scan(HT, rows(LOST))
check('a replacement that loses the ground: L5', r['theatre_level'] == 5, r['theatre_level'])
STORE.clear()
scan(HT, rows(EXIT))
r = scan(HT, rows([("Haiti's airport left unguarded after Salvadoran exit", 'AP'), ('Police abandon Varreux terminal in Haiti', 'Reuters')]))
check('a key site with nobody to hold it: L5', r['theatre_level'] == 5, r['theatre_level'])
STORE.clear()
scan(HT, rows(EXIT))
r = scan(HT, rows([("Bukele's exit leaves a security vacuum in Haiti", 'AP'), ('Security vacuum in Haiti after Salvadoran exit', 'CNN')]))
check('comment about a vacuum is not an event', r['theatre_level'] == 4, r['theatre_level'])
STORE.clear()
r = scan(HT, rows([('293 Salvadoran troops choose to leave Haiti', 'Rio Times'), ('293 Salvadoran soldiers leave Haiti', 'Latin Times'), ('Regresan otros 293 militares salvadoreños de Haití', 'Diario Libre')]))
check('a rotation starts no watch', not STORE[H.KEY].get('left_last') and red(r) == 'WATCHING', (STORE[H.KEY], red(r)))
for t in ('Gangs retake Martissant', 'Les gangs reprennent le contrôle de Martissant', 'Pandillas recuperan Martissant', 'Martissant falls back under gang control', 'No force holds Carrefour'):
    check('lost ground: ' + t, H.is_vacuum(t))
for t in ('Salvadoran troops fight gangs, retake Martissant', 'Police retake Solino from gangs in Haiti', 'Port-au-Prince residents reclaim public park', 'Could gangs retake Martissant if Bukele leaves?',
          'Displaced families return to Martissant as gangs retreat', 'Haiti police repel gangs that tried to retake Kenscoff', 'Haiti airport reopens without incident'):
    check('not lost ground: ' + t, not H.is_vacuum(t))
STORE.clear()

print('AFTER THE VOTE')
get, put, mem = (lambda k: mem.get(k)), (lambda k, v, t=0: mem.__setitem__(k, v) or True), {}
day0 = datetime(2027, 7, 19, 12, tzinfo=timezone.utc)
vote = [('Haitians vote for the first time in a decade in Haiti', 'AP'), ('Haïti: les électeurs votent dans le calme', 'Le Nouvelliste')]
s = H.state(rows(vote, 0.5, day0), get, put, day0)
check('L4 on voting day', s['floor'] == 4 and s['info']['vote_held'], s)
d = day0
floors = []
for i in range(1, 33):
    d = day0 + timedelta(days=i)
    floors.append(H.state(rows([('Haiti counts ballots', 'AP')], 0.2, d), get, put, d)['floor'])
check('L4 for 29 days, then L3', floors[28 - 1] == 4 and floors[-1] == 3, floors)
d += timedelta(days=1)
s = H.state(rows([('Gangs kill 40 people in Haiti', 'AP'), ('Haiti: massacre in Kenscoff', 'Reuters')], 0.2, d), get, put, d)
check('a mass killing brings L4 back', s['floor'] == 4, s)
early = H.state(rows(vote, 0.5), lambda k: None, lambda *a: True, NOW)
check('a vote headline before July 2027 does not count', NOW >= H.EARLIEST_VOTE or not early['info']['vote_held'], early['info'])

print('EL SALVADOR')
STORE.clear()
SV_WEEK = rows([
    ('Bukele leads polls two months before El Salvador election', 'AFP'), ('Three Salvadoran soldiers killed in Haiti clash', 'AP'),
    ('Haiti gang kills three Salvadoran soldiers', 'Reuters'), ('Salvadoran troops fight gangs in Port-au-Prince, Haiti', 'BBC'), ('El Salvador replaces 293 soldiers in Haiti', 'EFE'),
    ('El Salvador: Asamblea prorroga régimen de excepción', 'La Prensa Grafica'), ('Remesas a El Salvador suben 2.9%', 'elsalvador.com'),
    ('Dominican Republic helps Salvadoran troops reach Haiti', 'Listin Diario'), ('Trump praises Bukele for Haiti mission', 'Fox News'),
    ('US deports migrants to El Salvador', 'CNN')])
r = scan(SV, SV_WEEK)
check('L2 on the December news', r['theatre_level'] == 2, (r['theatre_level'], [(t['id'], t['grade'], t['severity']) for t in r['tripwires_global']]))
check('three lines written', set(r['spokes_written']) == {'us', 'haiti_gangs', 'dominican_republic'}, r['spokes_written'])
p = line('haiti_gangs', 'el_salvador')
check('the gangs line names El Salvador and Haiti', p['level'] >= 2 and 'Haiti' in p['top_signal'], (p['level'], p['top_signal']))
why = B._level_reason('el_salvador', {'raw': r, 'levels': {'threat': 2}})
print('     ', why['text'][:300])
r = scan(SV, rows([('El Salvador coffee harvest begins', 'AP')]))
check('L2 holds while the army is in Haiti', r['theatre_level'] == 2, r['theatre_level'])
STORE[H.KEY] = {'sv_left': NOW.isoformat()}
r = scan(SV, rows([('El Salvador coffee harvest begins', 'AP')]))
check('no hold after the troops come home', r['theatre_level'] < 2, r['theatre_level'])
r = scan(SV, rows([('Prison riot in El Salvador leaves 30 dead: massacre in El Salvador', 'AP'), ('El Salvador massacre: 30 killed', 'Reuters')]))
check('a massacre at home reads L3', r['theatre_level'] == 3, (r['theatre_level'], r['level_gate']['basis']))
r = scan(SV, rows([('Haiti massacre leaves 40 dead, El Salvador says', 'AP'), ('Massacre in Haiti; El Salvador sends help', 'Reuters')]))
check('a massacre in Haiti is not one in El Salvador', not any(t['id'] == 'massacre_home' for t in r['tripwires_global']))

print('AFTER THE FIRST LIVE SCANS')
r = scan(SV, rows([('Measles cases rise in the United States', 'Diario El Mundo'), ('Estados Unidos: juicio por asesinato en Texas', 'Diario El Mundo'),
                   ('Trump recibe a Sam Altman en la Casa Blanca', 'Diario El Mundo'), ('Estados Unidos deporta a salvadorenos a El Salvador', 'La Prensa Grafica')]))
n = r['actor_summaries']['us_el_salvador']['article_count'] if 'us_el_salvador' in r.get('actor_summaries', {}) else -1
check('a story on the US alone is not on the US line', n == 1, (n, list(r)[:60]))
r = scan(HT, rows([('293 Salvadoran soldiers deployed in Haiti choose to return to their country, announces Nayib Bukele', 'Le Nouvelliste'),
                   ('More than 300 Bangladeshi police arrive in Haiti to join anti-gang force', 'AP')]))
g = [t for t in r['tripwires_global'] if t['id'] == 'force_grows']
check('soldiers who go home do not make the UN-backed force bigger', len(g) == 1 and g[0]['grade'] == 'single_source', g)
check('Haiti names its own path to L5', 'after a foreign force leaves' in r['l5_gate']['reason'], r['l5_gate'])
r = scan(HT, rows([('More than 300 Bangladeshi police arrive in Haiti to join anti-gang force', 'AP'), ('Chadian soldiers arrive in Haiti for the Gang Suppression Force', 'Reuters')]))
check('UN stays in capitals', 'the UN-backed force grows' in json.dumps(r, default=str), '')

print('A HELD LEVEL IS NOT A CALM WEEK')
r = scan(HT, rows([('Haiti celebrates Christmas mass in Cap-Haïtien', 'AP'), ('Haiti football team wins friendly match', 'BBC')]))
check('the bottom line never says "not a crisis" while Haiti rests at L4', 'not a crisis' not in r['bluf'] and 'reads quiet' not in r['bluf']
      and 'does not mean calm' in r['bluf'], r['bluf'])
r = scan(HT, rows([('Gang patrols a street in Port-au-Prince, Haiti (%d)' % i, 'Outlet %d' % i) for i in range(40)]))
check('a busy week with no new event says so', 'Reporting is busier than usual on' in r['bluf'] and 'not a crisis' not in r['bluf'], r['bluf'])
print('     ', r['bluf'])
import wha_hazard_watch as HZ
check('a saved hazard read with no Haiti row is read again', not HZ.has_every_country({'countries': {'bolivia': {}, 'honduras': {}}}))
check('a full hazard read is kept', HZ.has_every_country({'countries': {k: {} for k in HZ.COUNTRIES}}))

print('PAGE TEXT')
for m in (HT, SV):
    c = m.CONFIG
    txt = json.dumps({k: c[k] for k in ('meanings', 'red_lines', 'green_lines', 'so_what_rules', 'standing_so_what', 'ripples')}, ensure_ascii=False)
    check('%s: no unknown trigger, actor or meaning' % c['name'],
          {t for l in c['red_lines'] + c['green_lines'] + c['so_what_rules'] for t in l['tripwires']} <= set(c['tripwire_plain'])
          and {t[0] for a in c['actors'].values() for t in a['tripwires']} <= set(c['tripwire_plain'])
          and set(c['tripwire_meaning'].values()) <= set(c['meanings']) and set(c['ripples']) <= set(c['actors'])
          and {a for v in c['vectors'].values() for a in v['actors']} == set(c['actors']))
    check('%s: no double dash or Hezbollah spelling' % c['name'], ' -- ' not in txt.replace('"--"', '') and 'Hezbollah' not in txt)

print('%d failed' % bad if bad else 'ALL PASS')
sys.exit(1 if bad else 0)
