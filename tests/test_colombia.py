"""Run: python tests/test_colombia.py. No network. Headlines written in the style of Dec 2026 news,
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
import colombia_hold as H
import armed_groups as G
import level_reasons
import us_spokes
import wha_regional_bluf as B
import rhetoric_tracker_colombia as CT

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



import json
line = lambda h, c: json.loads(STORE['spoke:%s:%s' % (h, c)])
tw = lambda r: {t['id']: t['grade'] for t in r['tripwires_global']}


def spread(items, now=None):
    """Each headline on its own day, newest first."""
    out = []
    for i, x in enumerate(items):
        out += rows([x], days=0.3 + (i % 7) * 0.9, now=now)
    for i, a in enumerate(out):
        a['url'] += '/%d' % i
    return out


# Headlines in the style of Dec 19 to 26 2026.
WEEK = spread([
    ('Ataque con drones contra subestación de Policía en Campo Dos, Catatumbo', 'La Opinion'),
    ('Two police officers killed in attack on station in El Tambo, Cauca, Colombia', 'Rio Times'),
    ('Dos patrulleros muertos tras ataque contra estación de Policía en el Cauca', 'El Universal'),
    ('Bombardeo en Guainía deja cinco integrantes de la Segunda Marquetalia muertos', 'Cambio'),
    ('Un soldado murió en ataque con explosivos en Arauca, Colombia', 'El Colombiano'),
    ('Ataque con drones contra estación de Policía de Arenal, Bolívar, Colombia', 'Infobae'),
    ('Catorce explosiones por drones sacuden Campo Dos, en el Catatumbo', 'Semana'),
    ('Autoridades atribuyen al ELN el ataque con drones en Campo Dos, Catatumbo', 'Agencia PI'),
    ('ELN proposes national dialogue in Catatumbo, Colombia', 'Chicanoticias'),
    ('ELN leaders in Cuba may move to Nicaragua, Colombian media say', 'ColombiaOne'),
    ('ONU: conflicto armado afectó a 2,6 millones de personas en Colombia', 'Minuto30'),
    ('Más de 700 desplazados en Ocaña por combates en el Catatumbo', 'El Tiempo'),
    ('Colombia seeks drone shield with Ukraine and Israel', 'El Pais'),
    ('US and Colombia trade framework cuts tariffs on flowers', 'Political'),
    ('Colombia: US help was key in Pasto attack arrests, FBI says', 'AP'),
])

print('TODAY')
r = scan(CT, WEEK)
check('L3 on the December news', r['theatre_level'] == 3, (r['theatre_level'], r['_log'][-600:]))
check('attack days are counted', r['level_hold']['attack_days'] >= 5, r['level_hold'])
check('the week alone would read L3', any(e['id'] == 'week' for e in r['level_hold']['l3_events']), r['level_hold']['l3_events'])
check('soldiers killed or police killed, two outlets', tw(r).get('forces_killed') == 'corroborated', tw(r))
check('no US strike', r['level_hold']['us_strike'] == '' and not [t for t in tw(r) if t.startswith('us_strike')], tw(r))
check('all four lines written', set(r['spokes_written']) == {'us', 'colombia_groups', 'china', 'israel'}, r['spokes_written'])
p = line('colombia_groups', 'colombia')
check('the armed-groups line is lit with a headline and an outlet', p['level'] >= 2 and p['lean'] == 'pressure' and '"' in p['top_signal'], (p['level'], p['lean'], p['top_signal']))
why = B._level_reason('colombia', {'raw': r, 'levels': {'threat': r['theatre_level']}})
print('     ', r['level_explainer']['sentence'])
print('     ', why['text'][:420])

print('WHEN THE NEWS IS QUIET')
STORE.clear()
r = scan(CT, rows([('Colombia coffee exports fall in November', 'AP'), ('Bogota opens Christmas lights', 'BBC')]))
check('L3 holds in a quiet week', r['theatre_level'] == 3, r['theatre_level'])
r = scan(CT, [])
check('L3 holds with no articles', r['theatre_level'] == 3, r['theatre_level'])
H.RESTING_LEVEL = 2
STORE.clear()
r = scan(CT, rows([('Colombia coffee exports fall in November', 'AP'), ('Bogota opens Christmas lights', 'BBC')]))
check('with a resting level of 2, a quiet week reads L2 in a real war', r['theatre_level'] == 2, r['theatre_level'])
r = scan(CT, WEEK)
check('with a resting level of 2, the December week still reads L3', r['theatre_level'] == 3, (r['theatre_level'], r['level_gate']['basis']))
for name, two in (
        ('mass casualty', [('Six soldiers killed in drone attack in Colombia', 'AP'), ('Ataque del ELN con drones deja seis militares muertos en Colombia', 'La Nacion')]),
        ('national leader', [("Drone attack targets Colombian president's helicopter in Pasto, two dead", 'AP'), ('Atentado con dron contra el presidente De la Espriella en Pasto', 'Infobae')])):
    STORE.clear()
    check('one outlet does not make L3: ' + name, scan(CT, rows(two[:1]))['theatre_level'] == 2)
    STORE.clear()
    check('L3 on two outlets: ' + name, scan(CT, rows(two))['theatre_level'] == 3)
H.RESTING_LEVEL = 3

print('UP TO L4')
for name, two, key in (
        ('a city falls', [('ELN rebels seize city of Ocaña in Colombia', 'AP'), ('Guerrilla se toma la ciudad de Ocaña, Colombia', 'El Tiempo')], 'city'),
        ('the two armies fight', [('Colombian and Venezuelan troops clash at the border in Arauca', 'AP'), ('Enfrentamiento entre militares de Colombia y Venezuela deja tres muertos', 'EFE')], 'border'),
        ('a US strike without approval', [("US strikes ELN camp in Colombia without Bogota's approval", 'AP'), ('Colombia condemns US strike in Catatumbo', 'Reuters')], 'us')):
    STORE.clear()
    r = scan(CT, rows(two[:1]))
    check('one outlet is not enough: ' + name, r['theatre_level'] == 3, r['theatre_level'])
    STORE.clear()
    r = scan(CT, rows(two))
    check('L4 on two outlets: ' + name, r['theatre_level'] == 4 and r['level_hold']['trigger'] == key, (r['theatre_level'], r['level_hold']))
    check('its red line is crossed: ' + name, any(x['status'] == 'BREACHED' and x['id'] == {'city': 'city', 'border': 'border', 'us': 'us_against'}[key] for x in r['red_lines']), [(x['id'], x['status']) for x in r['red_lines']])
    why = B._level_reason('colombia', {'raw': r, 'levels': {'threat': 4}})
    check('the summary names it', H.SAYS_LEAD[key][:24] in why['text'][:120] and why['level'] == 4, why['text'])
    print('     ', why['text'][:260])
    if key == 'us':
        p = line('us', 'colombia')
        check('the US line reads pressure', p['lean'] == 'pressure' and p['level'] >= 2, (p['lean'], p['level'], p['plain']))
    r = scan(CT, rows([('Colombia market reopens', 'AP')]))
    check('L4 stays the next day', r['theatre_level'] == 4, r['theatre_level'])
    STORE[H.KEY]['four_last'] = (NOW - timedelta(days=9)).isoformat()
    r = scan(CT, rows([('Colombia market reopens', 'AP')]))
    check('back to L3 after 7 days', r['theatre_level'] == 3, r['theatre_level'])

print('A US STRIKE WITH APPROVAL IS SUPPORT (site owner, Dec 26 2026)')
STORE.clear()
r = scan(CT, rows([("US airstrike kills ELN commander in Colombia with Bogota's approval", 'AP'), ('US and Colombian forces strike ELN camp in Catatumbo, Colombia, in joint raid', 'Reuters'),
                   ('EE. UU. bombardea campamento del ELN en Arauca con autorización del Gobierno de Colombia', 'El Tiempo')]))
p = line('us', 'colombia')
check('Colombia stays at L3, not L4', r['theatre_level'] == 3 and r['level_hold']['trigger'] == '', (r['theatre_level'], r['level_hold']))
check('the US line reads support', p['lean'] == 'support' and 'support' in p['plain'], (p['lean'], p['level'], p['plain']))
check('the violence counts for Colombia', tw(r).get('us_strike_ok') == 'corroborated' and r['vector_levels']['state'] == 'high', (tw(r), r['vector_levels']))
check('the US card on the page is not raised by it', r['vector_levels']['us'] in ('low', 'normal', 'elevated'), r['vector_levels'])
print('     ', p['plain'], '|', p['top_signal'])
STORE.clear()
r = scan(CT, rows([('US drone strike hits rebel camp in Colombia', 'AP'), ('EE. UU. bombardea campamento del ELN en Catatumbo, Colombia', 'EFE')]))
p = line('us', 'colombia')
check('approval not stated: not L4, and the line says so', r['theatre_level'] == 3 and p['lean'] == 'mixed' and 'do not say yet' in p['plain'], (r['theatre_level'], p['lean'], p['plain']))
STORE.clear()
r = scan(CT, rows([('US strikes boat off Colombia Pacific coast, killing four', 'AP'), ("US hits boat near Colombia's coast", 'Reuters'), ('U.S. drones hit ELN camp in Apure, Venezuela, near Colombia', 'NYT'),
                   ('US helped Venezuela bomb an ELN camp near Colombia', 'AP')]))
check('a strike at sea or in Venezuela is not a strike in Colombia', r['level_hold']['us_strike'] == '' and r['theatre_level'] == 3 and line('us', 'colombia')['lean'] != 'pressure',
      (r['level_hold']['us_strike'], line('us', 'colombia')['lean']))
p = line('colombia_groups', 'venezuela')
check('the armed-groups line to Venezuela is lit', p['level'] >= 1 and 'Venezuela' in p['top_signal'], (p['level'], p['top_signal']))

print('AFTER A TRUCE')
get, put, mem = (lambda k: mem.get(k)), (lambda k, v, t=0: mem.__setitem__(k, v) or True), {}
day0 = datetime(2027, 3, 1, 12, tzinfo=timezone.utc)
deal = [('Colombian government and ELN sign ceasefire', 'AP'), ('Gobierno y ELN firman cese al fuego bilateral', 'El Tiempo')]
s = H.state(rows(deal, 0.5, day0), get, put, day0)
check('L3 on the day of the truce', s['floor'] == 3 and s['info']['truce'], s)
floors, d = [], day0
for i in range(1, 33):
    d = day0 + timedelta(days=i)
    floors.append(H.state(rows([('Colombia: coffee harvest starts', 'AP')], 0.2, d), get, put, d)['floor'])
check('L3 for 29 days, then L2', floors[27] == 3 and floors[-1] == 2, floors)
d += timedelta(days=1)
s = H.state(rows([('Attack kills nine people in Cauca, Colombia', 'AP'), ('Ataque deja nueve muertos en Cauca', 'EFE')], 0.2, d), get, put, d)
check('a mass-casualty attack brings L3 back', s['floor'] == 3, s)
check('an error holds the resting level', H.state([{'title': 'x'}], lambda k: 1 / 0, put, d)['floor'] == 3)

print('HEADLINES, ONE BY ONE')
CASES = [('us','approved',["US airstrike kills ELN commander in Colombia with Bogota's approval","US and Colombian forces strike ELN camp in Catatumbo in joint raid","EE. UU. bombardea campamento del ELN en Arauca con autorización del Gobierno","De la Espriella thanks Trump after US strike in Norte de Santander, Colombia","Fuerzas de EE.UU. atacan campamento en el Catatumbo en operación conjunta"]),
('us','against',["US strikes ELN camp in Colombia without Bogota's approval","Colombia condemns US strike in Catatumbo","Estados Unidos bombardea el Catatumbo sin autorización de Colombia","Colombian government denounces US airstrike as violation of sovereignty"]),
('us','unclear',["US drone strike hits rebel camp in Colombia","US forces attack ELN camp in Arauca, Colombia","EE. UU. bombardea campamento del ELN en Catatumbo","Petro condemns US strike in Colombia"]),
('us',None,["US strikes boat off Colombia's Pacific coast, killing 4","US helped Venezuela bomb an ELN camp","U.S. drones hit ELN camp in Apure, Venezuela, near Colombia","De la Espriella denies rejecting US plan for joint strikes in Colombia","Colombia may ask Senate to allow US strikes","US hits Colombia with 12.5% tariff","Six soldiers killed in drone attack in Colombia","Army strike in Colombia kills 20 rebels with US intelligence","US and Colombia strike trade deal in Bogota","Trump attacks Petro in Colombia speech","US officials visit Colombia after attack kills six","FBI helps Colombia after attack on president in Pasto","Colombia: ataque con drones contra embajada de Estados Unidos en Bogotá","American killed in Medellin, Colombia","US tourist killed in Cali, Colombia by armed men","Two US soldiers killed in Colombia attack","US hits Colombian rebels with sanctions","Workers strike at US company in Colombia"]),
('city',True,["ELN rebels seize city of Ocaña in Colombia","Guerrilla se toma la ciudad de Tumaco, Colombia","FARC dissidents take control of Tumaco"]),
('city',False,["Colombian army retakes Tumaco from rebels","ELN se toma vía en Cúcuta","Armed men seize truck in Cali","ELN rebels could take city of Ocaña","Clan del Golfo captures headlines in Medellin","Rebels attack police station in Cali"]),
('border',True,["Colombian and Venezuelan troops clash at border in Arauca","Venezuelan soldiers open fire on Colombian army patrol near Arauca","Enfrentamiento entre militares de Colombia y Venezuela deja tres muertos"]),
('border',False,["Venezuelan and Colombian forces strike ELN together","Venezuela deploys troops to Colombian border","Colombian and Venezuelan troops could clash, analysts say","ELN kills Colombian soldiers near Venezuelan border","Colombian army kills three Venezuelan ELN fighters"]),
('leader',True,["Drone attack targets Colombian president's helicopter in Pasto, two dead","Atentado con dron contra el presidente De la Espriella en Pasto deja dos muertos","De la Espriella survives drone attack in Colombia","Colombia's defence minister escapes bomb attack"]),
('leader',False,["Fiscalía investiga atentado contra el presidente De la Espriella","De la Espriella condemns attack on soldiers","Four jailed over drone attack on Colombian president","President orders offensive after attack in Colombia","Colombia: presidente visita tropas tras ataque con drones"]),
('truce',True,["Colombian government and ELN sign ceasefire","Gobierno y ELN firman cese al fuego bilateral"]),
('truce',False,["ELN proposes Christmas truce","Government rejects ELN ceasefire","ELN announces unilateral truce to Bogota","Gobierno y ELN podrían acordar tregua","Más de 850 organizaciones piden tregua al Gobierno y al ELN"]),
('mass',True,["Six soldiers killed in drone attack in Colombia","Masacre en Cauca: asesinan a 13 personas en una vivienda","Colombia: un ataque con explosivos en fiesta popular dejó al menos 52 heridos"]),
('mass',False,["Two police officers killed in Cauca attack","Bombardeo en Antioquia deja 20 muertos","20 presuntos guerrilleros mueren en bombardeo en Colombia","Colombia: 20 killed in bus accident"])]
for fn, want, titles in CASES:
    f = H.us_strike if fn == 'us' else getattr(H, fn)
    wrong = [(t, f(t)) for t in titles if f(t) != want]
    check('%s = %s on %d headlines' % (fn, want, len(titles)), not wrong, wrong)
check('counts', [G.people(t) for t in ('Six soldiers killed in Colombia', 'asesinan a 13 personas', 'kill 6 soldiers and wound 9 others', 'Van 64 uniformados asesinados')] == [6, 13, 6, 64])
print('FOUND IN THE FIRST LIVE SCAN')
for want, titles in ((False, ["Colombia's 10 deadliest attacks of 2026: 15 killed in Cali", "Los 10 ataques más mortales de 2026 en Colombia: 15 muertos en Cali",
                              "Los diez peores atentados del año en Colombia: 20 muertos en Cajibío", "Los atentados que marcaron el 2026 en Colombia: 20 muertos en Cajibío"]),
                     (True, ["The deadliest attack of 2026 kills 25 in Colombia", "Peor masacre de 2026 en Colombia: 14 muertos", "Six killed in one of the worst attacks in Cauca, Colombia"])):
    check('a year-end list is not an attack, one attack is (%s)' % want, all(G.mass_casualty(t) == want for t in titles), titles)
STORE.clear()
r = scan(CT, rows([('Crisis económica en Irán: inflación y costo de vida se agravan', 'El Tiempo'), ('Capturado Cogollo, señalado de enviar cocaína desde Urabá', 'Caracol Radio'),
                   ('Two Venezuelan soldiers killed by mine near Colombian border', 'Yeni Safak'), ('Mueren dos militares venezolanos en la frontera con Colombia', 'El Universal')]))
act = {a: v.get('article_count', 0) for a, v in r['actor_summaries'].items()}
check('inflation in Iran is not a Colombian trade story, cocaine in Uraba is', act['coca_trade'] == 1, act)
check('Venezuelan soldiers are not Colombian forces', 'forces_killed' not in tw(r), tw(r))
print('US PRESSURE OVER DRUGS')
STORE.clear()
scan(CT, rows([('US decertifies Colombia in drug war', 'AP'), ('Estados Unidos descertifica a Colombia', 'El Tiempo')]))
check('a decertification lights the US line as pressure', line('us', 'colombia')['lean'] == 'pressure' and line('us', 'colombia')['level'] >= 1, line('us', 'colombia'))
print('PAGE TEXT')
for m in (CT,):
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
