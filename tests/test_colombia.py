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
        ('national leader', [("Drone attack targets Colombian president's helicopter in Cali, two dead", 'AP'), ('Atentado con dron contra el presidente De la Espriella en Cali', 'Infobae')])):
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

print('UP TO L5 (site owner, Dec 28 2026)')
L5_EVENTS = '''us2|US strikes Colombia a second time without Bogotá's approval
us2|Bogotá condemns second US strike on Colombian soil
us2|EEUU bombardea de nuevo un campamento del ELN en Colombia sin autorización de Bogotá
us2|Another US airstrike hits ELN camp in Colombia; Bogotá protests
land|US troops invade Colombia
land|US Marines land in Colombia without Bogotá's approval
land|Colombia protests after US troops enter Colombian territory
land|Tropas de Estados Unidos entran a Colombia sin autorización del gobierno
hit|Venezuelan airstrikes hit Cúcuta
hit|Venezuelan missiles strike Colombian city of Cúcuta, killing 12
hit|Bombardeo venezolano golpea Cúcuta
hit|Aviones venezolanos bombardean Arauca
hit|Colombian jets bomb Maracaibo
war|Colombian and Venezuelan troops clash at border
war|Colombian and Venezuelan forces fight for second day near Cúcuta
war|Combates entre tropas de Colombia y Venezuela en la frontera por segundo día
coup|Colombian army seizes power
coup|Military coup in Colombia: army removes president De la Espriella
coup|Militares toman el poder en Colombia
coup|Golpe de Estado en Colombia: militares derrocan al presidente De la Espriella
coup|Colombia's military ousts president
coup|President De la Espriella ousted in military coup
coup|Fuerzas Militares de Colombia detienen al presidente De la Espriella
cities|ELN seizes city of Cúcuta
cities|ELN holds Arauca city for third day
cities|ELN toma Ocaña
cities|ELN y disidencias controlan dos ciudades en Colombia
cities|FARC dissidents capture two cities in Colombia
cities|ELN controla Quibdó por tercer día
any|New US airstrike in Colombia without Bogotá's consent, government protests
any|US forces seize Colombian port without approval
any|Venezuelan army shells Cúcuta, killing 8
any|Ataque aéreo de Venezuela contra Cúcuta deja 10 muertos
any|Colombian military takes power, suspends congress
any|Generales derrocan al presidente de Colombia
any|FARC dissidents seize Popayán
any|ELN and dissidents hold three cities in Colombia
land|US troops land in Colombia without government approval
land|US Marines enter Colombia without the approval of the Colombian government
land|American soldiers land in Colombia without Colombian government consent
land|US forces land in Colombia without consulting Bogotá
land|US troops enter Colombia without official permission
land|Tropas de Estados Unidos desembarcan en Colombia sin aprobación del Gobierno
land|Tropas de EE.UU. entran a Colombia sin la debida autorización del Gobierno
land|Marines estadounidenses desembarcan en Colombia sin consentimiento de Bogotá
land|Soldados de Estados Unidos ingresan a Colombia sin informar al Gobierno
us2|US strikes Colombia again without government approval
us2|Estados Unidos bombardea de nuevo campamento del ELN en Colombia sin permiso del Gobierno
cities|ELN holds Arauca for third day
cities|ELN still holds Arauca for a third day, residents say
cities|ELN rebels control Arauca for third straight day
cities|ELN controla Arauca por tercer día
cities|El ELN mantiene el control de Arauca por tercer día consecutivo
cities|ELN ocupa Arauca desde hace tres días
cities|Arauca sigue en manos del ELN por tercer día
cities|Arauca under ELN control for third day
cities|Cúcuta remains in the hands of the ELN for a fourth day
cities|FARC dissidents hold San José del Guaviare for third day
cities|Disidencias controlan Mitú por tercer día
cities|ELN holds city of Arauca for three days
cities|ELN seizes Arauca'''
# Plans, threats, denials, one side's claims, anniversaries, a strike with approval and other subjects.
L5_NO_EVENT = '''US strikes ELN camp in Colombia with Bogotá's approval
US strikes Colombia without Bogotá's approval
US strikes ELN camp in Colombia
US and Colombia carry out second joint strike on ELN in Colombia
Second US strike on ELN in Colombia, with government approval
Trump threatens second strike on Colombia
US could strike Colombia again without approval
Trump says US will send troops to Colombia
US plans to land troops in Colombia
US troops arrive in Colombia for training exercise
US troops deploy to Colombia at Bogotá's request
US denies sending troops to Colombia
Petro dice que tropas de EEUU invadieron Colombia
Maduro claims US troops entered Colombia
US hits boats off Colombia for second time
Second US strike on Venezuela; Colombia protests
US soldiers leave Colombia
Venezuela threatens to bomb Cúcuta
Venezuela accuses Colombia of bombing Maracaibo
Drones hit ELN camp in Apure, Venezuela
Explosion hits police station in Cúcuta
ELN drone attack hits Cúcuta
Venezuela strikes back at Colombia over trade in Cúcuta
Venezuelan troops and Colombian army hold joint patrol
Colombian and Venezuelan troops could clash at border
Colombia niega combates con tropas de Venezuela
Colombian army takes control of town from ELN
Colombian army seizes two tons of cocaine
Colombian army captures ELN commander
Ejército de Colombia toma el control de Tibú
Militares detienen a jefe del ELN en Colombia
Petro denuncia golpe de Estado en Colombia
Coup plot foiled in Colombia
Golpe de Estado blando en Colombia, dice Petro
President De la Espriella removes army chief
Venezuelan military seizes power, Colombia closes border
Military coup in Peru; Colombia condemns
Colombia: 73 years after Rojas Pinilla's coup
Duro golpe al ELN en Colombia: ejército captura cabecillas
ELN threatens to take Cúcuta
ELN could seize Arauca, army warns
ELN blocks road to Cúcuta
ELN attacks police station in Cúcuta
Army retakes Tibú from ELN
ELN claims control of Arauca
ELN dice que controla Arauca
ELN controls neighborhoods in Cúcuta
ELN takes hostages in Arauca
ELN armed strike shuts Arauca for third day
Aniversario de la toma de Mitú por las FARC en 1998
Fears grow that ELN could hold two cities
Colombian army kills 12 dissidents in Cauca
US removes Colombia from drug list again without approval of Congress
US ambassador arrives in Colombia
American soldiers' families visit Colombia
US airstrikes in Venezuela spill over; Colombia protests again
Colombian Senate approves US troops
US troops arrive in Bogotá with government approval
Colombia rejects presence of US troops
Trump invade Colombia con aranceles
Venezuelan migrants arrive in Cúcuta after strikes
Venezuelan soldiers cross into Cúcuta by mistake
Venezuelan gang attacks police in Bogotá
Colombia beats Venezuela, attack strikes twice in Barranquilla
Colombian army takes control of highway in Cauca
Colombian president removes army generals
Army ousts ELN from Tibú
Ejército toma control de la vía a Cúcuta
Colombian military detains president of coca growers' union
Clan del Golfo controls drug trade in Medellín
ELN holds hostages in Cúcuta
ELN captures soldiers near Arauca city
Bogotá taken by protesters
Two cities in Colombia under curfew after ELN attacks
ELN armed strike paralyses two cities
Guerrillas took Mitú in 1998
US troops land in Colombia with government approval
US troops land in Colombia with the approval of the Colombian government for joint operation
US troops arrive in Colombia without incident
US troops arrive in Colombia without approval of Congress
US could land troops in Colombia without government approval
Tropas de Estados Unidos llegan a Colombia con autorización del Senado
Trump threatens to send troops to Colombia without government approval
Petro says US troops landed in Colombia without government approval
US denies troops landed in Colombia without approval
ELN controls Arauca
ELN controls Arauca drug routes
ELN holds Arauca mayor for third day
ELN armed strike in Arauca enters third day
Paro armado del ELN en Arauca completa tres días
ELN claims it holds Arauca for third day
ELN holds three hostages in Arauca for third day
Floods hold Arauca for third day
ELN denies it holds Arauca
Army retakes Arauca from ELN after three days
ELN controla el departamento de Arauca, según informe
Protesters hold Arauca bridge for third day
ELN ataca Arauca por tercer día
Colombian army controls Arauca for third day after ELN attack
Rebels seize Armenia
ELN could seize Arauca within days
Arauca under ELN threat for third day
Arauca under ELN attack for third day'''
for line_ in L5_EVENTS.split('\n'):
    kind, head = line_.split('|', 1)
    got = {x['id'] for x in H.RULES5 if x['says'](head)}
    check('an L5 event: ' + head, bool(got) and (kind == 'any' or kind in got), got)
for head in L5_NO_EVENT.split('\n'):
    got = {x['id'] for x in H.RULES5 if x['says'](head)}
    check('no L5 event: ' + head, not got, got)


def risen(items):
    """The same scan when talk has risen since last week, which is the second sign that L5 needs."""
    was, level_gate._changed_vs_week = level_gate._changed_vs_week, lambda *a, **k: (True, 3)
    try:
        return scan(CT, items)
    finally:
        level_gate._changed_vs_week = was


import level_gate
for name, two, key in (
        ('a second US strike without approval', [("US strikes Colombia a second time without Bogotá's approval", 'Reuters'), ('Bogotá condemns second US strike on Colombian soil', 'AP')], 'us2'),
        ('US troops land', [("US Marines land in Colombia without Bogotá's approval", 'Reuters'), ('Colombia protests after US troops enter Colombian territory', 'AP')], 'land'),
        ('Venezuela hits a city', [('Venezuelan airstrikes hit Cúcuta', 'Reuters'), ('Venezuelan missiles strike Colombian city of Cúcuta, killing 12', 'AP')], 'hit'),
        ('the army takes power', [('Colombian army seizes power', 'Reuters'), ('Militares toman el poder en Colombia', 'AP')], 'coup')):
    STORE.clear()
    r = risen(rows(two[:1], 0.2))
    check('one outlet is not enough: ' + name, r['theatre_level'] <= 4 and not r.get('l5_event'), r['theatre_level'])
    STORE.clear()
    r = risen(rows(two, 0.2))
    check('L5 on two outlets and a second sign: ' + name, r['theatre_level'] == 5 and r['l5_event']['id'] == key and r['l5_gate']['any'], (r['theatre_level'], r.get('l5_event')))
    check('the page says why: ' + name, H.SAYS5[key] in r['level_explainer']['sentence'] and '(Reuters)' in r['level_explainer']['sentence'], r['level_explainer']['sentence'])
    why = B._level_reason('colombia', {'raw': r, 'levels': {'threat': 5}})
    check('the summary names it: ' + name, H.SAYS5[key][:30] in why['text'] and why['level'] == 5, why['text'])
    print('     ', why['text'][:260])
for name, two, key in (
        ('troops without government approval', [('US troops land in Colombia without government approval', 'Reuters'), ('Tropas de Estados Unidos desembarcan en Colombia sin aprobación del Gobierno', 'AP')], 'land'),
        ('a department capital held for three days', [('ELN holds Arauca for third day', 'Reuters'), ('ELN controla Arauca por tercer día', 'AP')], 'cities')):
    STORE.clear()
    r = risen(rows(two, 0.2))
    check('L5 on two outlets and a second sign: ' + name, r['theatre_level'] == 5 and r['l5_event']['id'] == key, (r['theatre_level'], r.get('l5_event')))
    STORE.clear()
    r = risen(rows(two[:1], 0.2))
    check('one outlet is not enough: ' + name, r['theatre_level'] == 3 and not r.get('l5_event'), r['theatre_level'])
STORE.clear()
r = risen(rows([('ELN seizes Arauca', 'Reuters'), ('ELN toma Arauca', 'AP')], 0.2))
check('Arauca taken, first day: L4', r['theatre_level'] == 4 and r['level_hold']['trigger'] == 'city', (r['theatre_level'], r['level_hold'].get('trigger')))
STORE.clear()
r = risen(rows([('ELN controls Arauca', 'Reuters'), ('ELN controla Arauca', 'AP')], 0.2))
check('influence in the department of Arauca is not a city that fell', r['theatre_level'] == 3, r['theatre_level'])
STORE.clear()
check('the first day of a war is L4', risen(rows([('Colombian and Venezuelan troops clash at border', 'Reuters'), ('Combates entre tropas de Colombia y Venezuela en la frontera', 'AP')], 0.2))['theatre_level'] == 4)
STORE.clear()
check('one city is L4 on its first day', risen(rows([('ELN seizes city of Ocaña', 'Reuters'), ('ELN toma Ocaña', 'AP')], 0.2))['theatre_level'] == 4)
for name, two in (
        ('approved strike', [('Second US strike on ELN in Colombia, with government approval', 'Reuters'), ('US and Colombia carry out second joint strike on ELN in Colombia', 'AP')]),
        ('plan', [('US plans to land troops in Colombia', 'Reuters'), ('Trump says US will send troops to Colombia', 'AP')]),
        ('threat', [('Venezuela threatens to bomb Cúcuta', 'Reuters'), ('Trump threatens second strike on Colombia', 'AP')]),
        ('denial', [('US denies sending troops to Colombia', 'Reuters'), ('Colombia niega combates con tropas de Venezuela', 'AP')]),
        ('one side\'s claim', [('Maduro claims US troops entered Colombia', 'Reuters'), ('ELN claims control of Arauca', 'AP')]),
        ('anniversary', [("Colombia: 73 years after Rojas Pinilla's coup", 'Reuters'), ('Aniversario de la toma de Mitú por las FARC en 1998', 'AP')])):
    STORE.clear()
    r = risen(rows(two, 0.2))
    check('no L5 and no L4: ' + name, r['theatre_level'] == 3 and not r.get('l5_event'), r['theatre_level'])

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
('leader',True,["Second drone attack on Colombia's president, a day after the first","Nuevo atentado contra el presidente De la Espriella en Pasto, tras el ataque del martes",
"Colombia's president wounded after attack on convoy","Colombian president killed after bomb attack in Cali","Colombia president escapes unhurt after drone attack on helicopter",
"Presidente de Colombia sale ileso tras atentado en Cali","De la Espriella herido tras ataque con dron","Colombian president survives assassination attempt in Bogota"]),
('leader',False,["Colombia Deploys Troops After Drone Attack Targeting President","Vocero de la Presidencia atribuye a disidencias de las Farc el atentado contra Abelardo de la Espriella en Pasto y responde sobre Pegasus",
"Colombia blames FARC dissidents for drone attack on president in Pasto","Following drone attack on president, Colombia sends 2,000 troops to Pasto",
"US to help hunt culprits behind attack on Colombian president","New details emerge after attack on Colombian president","Colombia offers new reward after drone attack on president"]),
('leader',False,["Fiscalía investiga atentado contra el presidente De la Espriella","De la Espriella condemns attack on soldiers","Four jailed over drone attack on Colombian president","President orders offensive after attack in Colombia","Colombia: presidente visita tropas tras ataque con drones"]),
('truce',True,["Colombian government and ELN sign ceasefire","Gobierno y ELN firman cese al fuego bilateral"]),
('truce',False,["ELN proposes Christmas truce","Government rejects ELN ceasefire","ELN announces unilateral truce to Bogota","Gobierno y ELN podrían acordar tregua","Más de 850 organizaciones piden tregua al Gobierno y al ELN"]),
('mass',True,["Six soldiers killed in drone attack in Colombia","Masacre en Cauca: asesinan a 13 personas en una vivienda","Colombia: un ataque con explosivos en fiesta popular dejó al menos 52 heridos"]),
('mass',False,["Two police officers killed in Cauca attack","Bombardeo en Antioquia deja 20 muertos","20 presuntos guerrilleros mueren en bombardeo en Colombia","Colombia: 20 killed in bus accident"])]
DEC10 = datetime(2026, 12, 10, 12, tzinfo=timezone.utc)     # the day after the Pasto attack: none of these is a retelling yet
for fn, want, titles in CASES:
    f = H.us_strike if fn == 'us' else (lambda t: H.leader(t, DEC10)) if fn == 'leader' else getattr(H, fn)
    wrong = [(t, f(t)) for t in titles if f(t) != want]
    check('%s = %s on %d headlines' % (fn, want, len(titles)), not wrong, wrong)
print('AN OLD LEADER ATTACK TOLD AGAIN')
PASTO = ["De la Espriella survives drone attack on helicopter in Pasto", "Drone attack targets Colombian president's helicopter in Pasto, two dead"]
DEC28 = datetime(2026, 12, 28, 12, tzinfo=timezone.utc)
check('the day after Dec 9, the Pasto attack lights the line', all(H.leader(t, DEC10) for t in PASTO))
check('on Dec 28, the same words about Pasto are a retelling', not any(H.leader(t, DEC28) for t in PASTO))
check('on Dec 28, a new attack in Pasto still lights it', H.leader('New drone attack on Colombian president in Pasto', DEC28))
check('on Dec 28, an attack in Cali lights it', H.leader('Colombian president survives drone attack in Cali', DEC28))
check('after 60 days the place is forgotten', H.leader(PASTO[0], DEC10 + timedelta(days=60)))
saved = {}
g2, p2 = (lambda k: saved.get(k)), (lambda k, v, t=0: saved.__setitem__(k, v) or True)
T0 = datetime(2027, 3, 1, 12, tzinfo=timezone.utc)
CALI = [('Colombian president survives drone attack in Cali', 'AP'), ('Presidente De la Espriella sale ileso de atentado con dron en Cali', 'EFE')]
H.state(rows(CALI, 0.1, T0), g2, p2, T0)
check('a confirmed attack is saved with its place', (saved.get(H.KEY) or {}).get('leader_attacks') == [{'day': '2027-03-01', 'places': ['cali']}], saved.get(H.KEY))
T1 = T0 + timedelta(days=10)
H.state(rows([('Colombia: coffee harvest starts', 'AP')], 0.2, T1), g2, p2, T1)
check('ten days later, the same words about Cali are a retelling', not H.leader(CALI[0][0], T1))
check('ten days later, a new attack in Cali lights it', H.leader('Another drone attack on Colombian president in Cali', T1))
H._saved_attacks[:] = []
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
