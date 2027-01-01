"""Run: python tests/test_nicaragua.py. No network. Real headlines of December 2026, and made-up ones for
events that have not happened."""
import ast
import contextlib
import io
import json
import os
import sys
import threading
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
threading.Thread.start = lambda self: None
import wha_rhetoric_engine as E
import hub_spokes
import level_reasons
import nicaragua_hold as H
import nicaragua_watch as W
import us_spokes
import wha_actor_matrix as M
import wha_regional_bluf as B
import rhetoric_tracker_nicaragua as N

NOW = datetime.now(timezone.utc)
bad = 0
STORE = {}


def check(name, ok, got=''):
    global bad
    bad += not ok
    print('   [%s] %s %s' % ('PASS' if ok else 'FAIL', name, '' if ok else got))


def rows(items, days=0.5, now=None, desc=''):
    when = ((now or NOW) - timedelta(days=days)).isoformat()
    return [{'title': t, 'source': o, 'url': 'https://%s.example/%d/%s' % (''.join(c for c in o.lower() if c.isalnum()), i, days), 'published': when, 'description': desc,
             'feed_type': 'google_news', 'language': 'es' if any(c in t for c in '\u00e1\u00e9\u00ed\u00f3\u00fa\u00f1\u00bf') else 'en'} for i, (t, o) in enumerate(items)]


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


def scan(items):
    t = N.tracker
    for f in ('fetch_rss', 'fetch_gdelt', 'fetch_newsapi', 'fetch_brave', 'fetch_social'):
        setattr(t, f, lambda *a, **k: [])
    t.fetch_google = lambda: [dict(x) for x in items]
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        r = t._scan(7)
    r['_log'] = out.getvalue()
    return r


def spoke(h):
    p = STORE['spoke:%s:nicaragua' % h]
    return json.loads(p) if isinstance(p, str) else p


WEEK = [
    ('Nicaragua avoids naming US in response to Cuba strike', 'IntelliNews'), ('Ortega y Murillo bajan el tono frente a Washington mientras Estados Unidos golpea a sus aliados', 'Infobae'),
    ('Sorprendente reacci\u00f3n de Nicaragua al ataque militar de EE.UU. a Cuba', 'CiberCuba'), ('Nicaragua habr\u00eda tomado una estricta medida tras ataques de EE. UU. a Cuba', 'Semana'),
    ('M\u00e1s all\u00e1 de la sucesi\u00f3n dictatorial: la batalla entre Murillo y los mandos militares por el control de Nicaragua', 'Infobae'),
    ('La exclusi\u00f3n de Halleslevens del relato oficial y lo que revela sobre la lucha por la sucesi\u00f3n en Nicaragua', 'Infobae'),
    ('Ej\u00e9rcito de Nicaragua ya tiene su candidato para suplir a Daniel Ortega', 'El Universo'), ('Subsecretario de Estado de EE UU reclama la liberaci\u00f3n de los presos pol\u00edticos en Cuba y Nicaragua', 'Infobae'),
    ('Nicaragua: Countdown to the Crisis of Murillo\u2019s Rule in 2027', 'Havana Times'), ('Ocho hechos que marcaron 2026 en Nicaragua', 'La Prensa'), ('Senator Rick Scott says Nicaragua is number three', 'La Prensa'),
    ('China, Rusia e Ir\u00e1n financian y protegen al r\u00e9gimen de Ortega en Nicaragua, seg\u00fan el Instituto George W. Bush', 'Infobae'), ('Nicaragua and China mark five years of ties', 'Rio Times'),
    ('La red de persecuci\u00f3n del r\u00e9gimen de Ortega que sigui\u00f3 a los exiliados nicarag\u00fcenses hasta Costa Rica', 'Infobae'), ('30 nicarag\u00fcenses son deportados de suelo tico tras cumplir penas por robo y amenazas', 'Infobae'),
    ('Casi siete de cada diez hogares nicarag\u00fcenses tienen familiares en el extranjero', 'Infobae'), ('Nuevos aranceles golpean exportaciones de Nicaragua a Estados Unidos', 'La Prensa'),
    ('Ortega y Murillo firman mensaje de A\u00f1o Nuevo que llama a la paz en Nicaragua', 'La Prensa'), ('Will Trump focus on Nicaragua next, after Venezuela and Cuba?', 'Atlantic Council')]


def spread(items):
    out = []
    for i, x in enumerate(items):
        out += rows([x], days=0.3 + (i % 6) * 0.9)
    for i, a in enumerate(out):
        a['url'] += '/%d' % i
    return out


print('THE NEWS OF THE LAST WEEK OF 2026')
r = scan(spread(WEEK))
check('L2', r['theatre_level'] == 2, (r['theatre_level'], r['level_hold'], r['_log'][-600:]))
check('no event is on record', not r['level_hold']['events'], r['level_hold']['events'])
check('three wheel lines are written', set(r['spokes_written']) == {'us', 'china', 'russia'}, r['spokes_written'])
for h in ('us', 'china', 'russia'):
    p = spoke(h)
    print('      %s L%d %s | %s | %s' % (h, p['level'], p.get('lean', ''), p.get('plain', ''), p['top_signal'][:150]))
check('the US line reads a headline with both names', spoke('us')['level'] >= 1 and '"' in spoke('us')['top_signal'], spoke('us'))
print('     ', r['level_explainer']['sentence'])
check('the sentence gives the standing reason', 'US emergency measures' in r['level_explainer']['sentence'], r['level_explainer']['sentence'])
why = B._level_reason('nicaragua', {'raw': r, 'levels': {'threat': 2}})
print('     ', why['text'][:300])
print('     ', r['top_indicator'][:300])
for b in r['so_what'][:5]:
    print('      -', b['bullet'][:170])
x = r['extras']
check('the succession watch is on step 2, and Ortega is missing', x['succession']['step'] == 2 and x['succession']['missing'] and x['succession']['last_seen'] == '2026-11-09', x.get('succession'))
check('Managua is quiet about Washington', x['words']['state'] in ('missing', 'hinted'), x['words']['state'])
check('US officials are on the step of prisoners', x['words']['us_step'] == 1, (x['words']['us_step'], x['words']['examples']))
check('the strike signs are in test mode', x['strike_signs']['live'] is False and x['strike_signs']['level'] == 0, x['strike_signs'])
for a in ('honduras_nicaragua', 'venezuela_nicaragua'):
    s = r['actor_summaries'][a]
    check('%s is dark, with one quiet line' % a, s['level'] == 'low' and s['dark_until_event'] and not s['lit'] and 'quiet' in s['quiet_line'], s['level'])
print('     ', x['succession']['line'])
print('     ', x['words']['say'], x['words']['note'])

print('THE TWO DARK LINES')
STORE.clear()
loud = [('Honduras y Nicaragua: noticia n\u00famero %d de la frontera' % i, o) for i, o in enumerate(['AP', 'EFE', 'La Prensa', 'El Heraldo', 'Infobae', 'AFP'] * 6)]
loud += [('Venezuela y Nicaragua: nota n\u00famero %d de la semana' % i, o) for i, o in enumerate(['AP', 'EFE', 'La Prensa', 'El Nacional', 'Infobae', 'AFP'] * 6)]
r = scan(spread(loud))
check('busy news alone lights neither', all(r['actor_summaries'][a]['level'] == 'low' for a in ('honduras_nicaragua', 'venezuela_nicaragua')), [(a, r['actor_summaries'][a]['level'], r['actor_summaries'][a]['article_count']) for a in ('honduras_nicaragua', 'venezuela_nicaragua')])
check('and the country stays at L2', r['theatre_level'] == 2, r['theatre_level'])
for a, two in (('honduras_nicaragua', [('Honduras closes border with Nicaragua', 'Reuters'), ('Honduras cierra la frontera con Nicaragua', 'El Heraldo')]),
               ('honduras_nicaragua', [('Se dispara el ingreso de migrantes desde Nicaragua a Honduras', 'La Prensa'), ('Record number of migrants cross from Nicaragua into Honduras', 'AP')]),
               ('honduras_nicaragua', [('US moves aircraft to Soto Cano base as pressure on Nicaragua grows', 'AP'), ('Estados Unidos usa Palmerola para vigilar Nicaragua', 'El Heraldo')]),
               ('venezuela_nicaragua', [('Venezuelan oil cargo arrives in Nicaragua', 'Reuters'), ('Llega a Managua cargamento de petr\u00f3leo de Venezuela para Nicaragua', 'Confidencial')]),
               ('venezuela_nicaragua', [('Former Maduro generals flee to Nicaragua', 'AP'), ('Generales chavistas huyen a Nicaragua', 'Infobae')])):
    STORE.clear()
    r = scan(rows(two))
    s = r['actor_summaries'][a]
    check('%s lights: %s' % (a, two[0][0]), s['lit'] and s['level'] == 'elevated' and not s['quiet_line'] and r['theatre_level'] == 2, (s['level'], [(t['id'], t['grade']) for t in r['tripwires_global']]))

print('EACH EVENT, ON ONE OUTLET AND ON TWO')
PAIRS = {
    'strike': [('US strikes Nicaragua, hits air base near Managua', 'AP'), ('EE.UU. ataca una base militar en Nicaragua', 'EFE')],
    'shooting': [('Nicaraguan army and police exchange fire in Managua', 'Reuters'), ('Balacera entre militares y polic\u00edas en Managua', 'Confidencial')],
    'crackdown': [('Nicaraguan police kill 14 protesters in Masaya', 'AP'), ('Represi\u00f3n en Nicaragua deja 14 muertos', 'La Prensa')],
    'border': [('Nicaraguan soldiers kill Costa Rican police officer in border clash', 'Reuters'), ('Soldados de Nicaragua matan a polic\u00eda de Costa Rica en la frontera', 'La Naci\u00f3n')],
    'flight': [('12,000 flee Nicaragua into Costa Rica in a week', 'Reuters'), ('M\u00e1s de 12 mil nicarag\u00fcenses cruzaron a Costa Rica en la \u00faltima semana', 'CRHoy')],
    'unlisted': [('Costa Rica closes border after explosion at Corinto port in Nicaragua', 'Reuters'), ('Honduras env\u00eda rescatistas tras explosi\u00f3n en Corinto, Nicaragua', 'El Heraldo')],
    'force': [('Trump threatens military action against Nicaragua', 'Reuters'), ('Trump amenaza con atacar Nicaragua', 'Infobae')],
    'contested': [('Nicaragua army refuses to recognize Murillo as president', 'Reuters'), ('Ej\u00e9rcito de Nicaragua desconoce a Rosario Murillo como sucesora', 'Confidencial')],
    'arrests': [('Nicaragua arrests top army general', 'AP'), ('Detienen a dos generales del Ej\u00e9rcito de Nicaragua', 'Divergentes')],
    'street': [('Protests spread across several cities in Nicaragua', 'AP'), ('Protestas en varias ciudades de Nicaragua', 'Confidencial')],
    'exile': [('Costa Rican prosecutors link killing of Nicaraguan exile Roberto Samcam to Managua', 'AP'), ('Fiscal\u00eda de Costa Rica vincula al Ej\u00e9rcito de Nicaragua con el asesinato del exiliado Samcam', 'La Naci\u00f3n')],
    'trade': [('US suspends Nicaragua from CAFTA-DR trade agreement', 'Reuters'), ('Estados Unidos expulsa a Nicaragua del CAFTA', 'La Prensa')],
    'bases': [('Russia deploys bombers to Nicaragua', 'Reuters'), ('Bombarderos rusos aterrizan en Nicaragua', 'Infobae')],
    'fallen': [('Nicaragua military ousts Murillo', 'AP'), ('Ej\u00e9rcito de Nicaragua toma el poder', 'EFE')],
    'ground': [('US troops remain in Managua a day after landing', 'AP'), ('Tropas de Estados Unidos controlan Corinto, Nicaragua', 'EFE')],
    'civil': [('Fighting between army and police spreads to several cities in Nicaragua', 'Reuters'), ('Nicaragua: combates entre ej\u00e9rcito y polic\u00eda en cinco ciudades', 'EFE')],
    'dead': [('More than 120 killed in clashes in Nicaragua', 'AP'), ('Violencia en Nicaragua deja 130 muertos', 'EFE')],
}
check('every rule is tried', set(PAIRS) == set(H.LEVEL_OF), set(H.LEVEL_OF) ^ set(PAIRS))
for key, two in PAIRS.items():
    lv = H.LEVEL_OF[key]
    STORE.clear()
    r = scan(rows(two[:1]))
    check('one outlet stays at L2: ' + key, r['theatre_level'] == 2, (r['theatre_level'], r['level_hold']['events']))
    STORE.clear()
    r = scan(rows(two))
    check('L%d on two outlets: %s' % (lv, key), r['theatre_level'] == lv and r['level_hold']['trigger'] == key, (r['theatre_level'], r['level_hold']))
    why = B._level_reason('nicaragua', {'raw': r, 'levels': {'threat': lv}})
    check('   the summary gives the reason, and the ripple', H.SAYS_LEAD[key][:30] in why['text'][:200] and why['level'] == lv and 'In Nicaragua,' in r['level_act']['say'], why['text'][:200])
    if key != 'unlisted':
        check('   its red line is crossed', any(l['status'] == 'BREACHED' for l in r['red_lines']), [(l['id'], l['status']) for l in r['red_lines']])
    STORE.clear()
    check('   old news does not count', scan(rows(two, days=8.5))['theatre_level'] == 2)
STORE.clear()
r = scan(rows([('Trump threatens military action against Nicaragua', 'El 19 Digital'), ('Trump amenaza con atacar Nicaragua', 'TeleSUR')]))
check('the state\'s own outlets and friends do not confirm', r['theatre_level'] == 2, r['level_hold']['events'])

print('THE CLOCKS')
get, put = (lambda k: mem.get(k)), (lambda k, v, t=0: mem.__setitem__(k, v) or True)
mem, day0 = {}, datetime(2027, 3, 1, 12, tzinfo=timezone.utc)


def run(items, d, ago=0.2):
    return H.state(rows(items, ago, d), get, put, d)


quiet = [('Nicaragua: coffee harvest starts', 'AP')]
run(PAIRS['strike'], day0)
look_back = [('US strikes Nicaragua: the first week in maps', 'AP'), ('EE.UU. ataca Nicaragua: cronolog\u00eda', 'EFE')]
floors = {i: run(look_back if i < 20 else quiet, day0 + timedelta(days=i))['floor'] for i in range(1, 33)}
check('after a US strike: L4 for 7 days, then L3 to day 30, then L2, and look-backs add nothing', floors[6] == 4 and floors[8] == 3 and floors[29] == 3 and floors[30] == 2, floors)
mem.clear()
run(PAIRS['strike'], day0)
run([('US launches second strike on Nicaragua', 'AP'), ('EE.UU. ataca de nuevo una base en Nicaragua', 'EFE')], day0 + timedelta(days=10))
check('a second strike starts the clock again', run(quiet, day0 + timedelta(days=16))['floor'] == 4 and run(quiet, day0 + timedelta(days=19))['floor'] == 3, mem)
mem.clear()
run(PAIRS['contested'], day0)
check('a contested succession: L3 on day 6, L2 on day 8', run(quiet, day0 + timedelta(days=6))['floor'] == 3 and run(quiet, day0 + timedelta(days=8))['floor'] == 2)
mem.clear()
free = [('US lifts tariffs on Nicaragua', 'AP'), ('Estados Unidos elimina los aranceles a Nicaragua', 'EFE')]
run(free, day0)
for i in range(1, 36):
    s = run(quiet, day0 + timedelta(days=i))
check('no tariffs, but prisoners still held: L2', s['floor'] == 2, s)
d1 = day0 + timedelta(days=36)
run([('Nicaragua frees all political prisoners', 'AP'), ('Nicaragua libera a todos los presos pol\u00edticos', 'EFE')], d1)
floors = [run(quiet, d1 + timedelta(days=i))['floor'] for i in range(1, 33)]
check('both, then 30 quiet days: L1', floors[27] == 2 and floors[-1] == 1, floors)
check('an error holds the resting level', H.state([{'title': 'x'}], lambda k: 1 / 0, put, day0)['floor'] == 2)

print('IF ORTEGA DIES')
STORE.clear()
r = scan(rows([('Daniel Ortega has died, sources say', 'X Daily'), ('Muri\u00f3 Daniel Ortega en Nicaragua', 'Blog Nica'), ('Muere Daniel Ortega, dictador de Nicaragua', 'Diario Tal')]))
check('three small outlets are a rumor: shown, and nothing moves', r['theatre_level'] == 2 and not r['level_hold']['handover'] and r['level_hold']['unconfirmed'] and r['extras']['succession']['step'] == 2, r['level_hold'])
STORE.clear()
r = scan(rows([('Nicaragua\u2019s Daniel Ortega dies at 81', 'Reuters')]))
check('one agency is not enough', not r['level_hold']['handover'], r['level_hold'])
STORE.clear()
r = scan(rows([('Nicaragua\u2019s Daniel Ortega dies at 81', 'Reuters'), ('Muere Daniel Ortega, presidente de Nicaragua', 'EFE')]))
check('two agencies: the handover stands, step 3, and L2 by itself', r['theatre_level'] == 2 and r['level_hold']['handover']['kind'] == 'died' and r['extras']['succession']['step'] == 3, (r['theatre_level'], r['level_hold'], r['extras']['succession']['step']))
print('     ', r['level_explainer']['sentence'], '|', r['extras']['succession']['line'])
STORE.clear()
r = scan(rows([('Murillo anuncia la muerte de Daniel Ortega en Nicaragua', 'Infobae'), ('Nicaragua government confirms death of Daniel Ortega', 'BBC')]))
check('an official word in two outlets counts', bool(r['level_hold']['handover']), r['level_hold'])
r = scan(spread(WEEK) + rows(PAIRS['contested']))
check('the headline beside the level is the event, not the loudest story', r['level_explainer']['headline'] in [t for t, _ in PAIRS['contested']], r['level_explainer'])
r = scan(rows(PAIRS['contested'] + [('Muere Daniel Ortega, presidente de Nicaragua', 'EFE')]))
check('contested after the handover: L3, step 4', r['theatre_level'] == 3 and r['extras']['succession']['step'] == 4, (r['theatre_level'], r['extras']['succession']['step']))
r = scan(rows(PAIRS['shooting']))
check('shooting after the handover: L4, step 5', r['theatre_level'] == 4 and r['extras']['succession']['step'] == 5, (r['theatre_level'], r['extras']['succession']['step']))
for t, want in (('Muere Humberto Ortega, hermano de Daniel Ortega, en Nicaragua', None), ('\u00bfMuri\u00f3 Daniel Ortega? Lo que se sabe en Nicaragua', 'rumor'), ('Nicaragua after Ortega dies: who rules?', 'rumor'),
                ('Nicaragua: Ortega steps down, Murillo takes over as sole president', 'out'), ('Gobierno de Nicaragua desmiente que muri\u00f3 Daniel Ortega', None), ('Sandinista comandante dies in Nicaragua', None)):
    t2 = H._headline({'title': t})
    got = H.handover(t2)
    got = 'rumor' if got and H._RUMOR.search(H._clean(t2)) else got
    check('handover reader: %r for "%s"' % (want, t), got == want, got)

print('THE SUCCESSION WATCH AND THE WORDS')
for t, want in (('Daniel Ortega reaparece en p\u00fablico en Nicaragua', True), ('Ortega reaparece tras 68 d\u00edas de ausencia en acto en Managua', True), ('Nicaragua\u2019s Ortega makes public appearance after two months', True),
                ('Ortega lleva 53 d\u00edas sin aparecer en p\u00fablico', False), ('Ortega y Murillo firman mensaje de A\u00f1o Nuevo', False), ('\u00bfReaparecer\u00e1 Ortega?', False), ('Rosario Murillo encabeza acto sin Ortega', False), ('Jenna Ortega attends premiere', False)):
    check('seen in public %s: %s' % (want, t), W.seen(H._headline({'title': t})) == want)
for t, want in (('R\u00e9gimen de Nicaragua resta poder al Ej\u00e9rcito en plena incertidumbre por la salud del dictador Ortega', True), ('Murillo destituye a jefe militar en Nicaragua', True), ('Laureano Ortega nombrado vicepresidente de Nicaragua', True), ('Nicaragua despide a maestro', False)):
    check('a move inside the circle %s: %s' % (want, t), W.moves(H._headline({'title': t})) == want)
for t, want in (('Nicaragua condemns US strike on Cuba as an act of war', 'named'), ('Nicaragua acusa a EE.UU. de agresi\u00f3n', 'named'), ('Nicaragua condena a \u201cpotencias ofensivas y agresoras\u201d tras ataque a Cuba', 'hinted'),
                ('Nicaragua avoids naming US in response to Cuba strike', None), ('Murillo anuncia nuevas ferias en Managua, Nicaragua', None), ('Subsecretario de Estado de EE UU reclama la liberaci\u00f3n de los presos pol\u00edticos en Cuba y Nicaragua', 'us_prisoners'),
                ('EEUU advierte que est\u00e1n \u201ctodas las opciones sobre la mesa\u201d para exigir cuentas a Nicaragua', 'us_force'), ('Trump amenaza con atacar Nicaragua', 'us_force')):
    got = W.kinds(H._headline({'title': t}))
    check('words: %s in "%s"' % (want, t), (want in got) if want else not got & {'named', 'hinted'}, got)
mem = {}
s = W.succession(rows([('Daniel Ortega reaparece en p\u00fablico en Nicaragua', 'EFE'), ('Ortega makes public appearance in Managua, Nicaragua', 'AP')], 1, day0), {}, get, put, day0)
check('he is seen: the count starts again', s['days_unseen'] <= 1 and s['last_seen'] == (day0 - timedelta(days=1)).date().isoformat() and s['step'] == 0, s)
mem = {}
s = W.succession([], {}, get, put, datetime(2027, 1, 20, tzinfo=timezone.utc))
check('72 days: past the record of 68', s['past_record'] and s['days_unseen'] == 72, s)
mem = {}
check('no reports is unread, not silence', W.words([], get, put, day0)['state'] == 'unread')
for i in range(12):
    d = day0 + timedelta(days=i)
    w = W.words(rows([('Murillo anuncia feria n\u00famero %d en Managua, Nicaragua' % j, 'El 19') for j in range(6)], 0.1, d), get, put, d)
check('a usual pace after ten days', w['ready'] and w['usual_week']['speaks'] > 0 and w['state'] == 'missing', (w['days_read'], w['usual_week']))
w = W.words(rows([('Murillo acusa a Estados Unidos de agresi\u00f3n contra Nicaragua', 'Infobae')] + [('Nicaragua: nota %d' % j, 'AP') for j in range(6)], 0.1, d), get, put, d)
check('Managua names Washington: that is news', w['state'] == 'named' and w['days_since_named'] == 0, (w['state'], w['days_since_named']))

print('HEADLINES, ONE BY ONE')
CASES = {
    'strike': [
        'US strikes Nicaragua, hits air base near Managua',
        'US warplanes bomb Managua airport',
        'EE.UU. ataca una base militar en Nicaragua',
        'Ataque de Estados Unidos en Nicaragua deja tres muertos',
        'Explosions in Managua as US launches strikes on Nicaragua',
        'US forces seize ship in Nicaraguan port of Corinto',
        'Punta Huete air base bombed by US aircraft',
        'Estados Unidos bombardea el aeropuerto de Punta Huete',
        'US raid in Nicaragua targets Ortega compound',
        'Trump says US struck military targets in Nicaragua',
        'U.S. airstrike hits Ortega residence in Managua, Nicaragua',
        'Aviones de EE.UU. bombardean Punta Huete',
        'US attacks Nicaragua: what we know',
        'Nicaragua: EEUU ataca aeropuerto de Managua',
        'EE. UU. lanza ataques sobre Nicaragua',
        'American commandos raid Nicaraguan port',
        'Ataque estadounidense contra base de Nicaragua',
        'Bombardeos de EE UU en Managua',
    ],
    'force': [
        'Trump threatens military action against Nicaragua',
        'Rubio: all options are on the table for Nicaragua',
        'EEUU advierte que están “todas las opciones sobre la mesa” para exigir cuentas a Nicaragua',
        'Trump says Nicaragua is next after Cuba',
        'Hegseth does not rule out strikes on Nicaragua',
        'Trump amenaza con atacar Nicaragua',
        'Pentagon prepares options for strikes on Nicaragua, officials say',
        'Estados Unidos evalúa una operación militar contra Nicaragua',
        'White House weighs military strikes against Nicaragua',
        'Trump warns of strikes on Nicaragua if Ortega does not free prisoners',
        'Trump vows to bomb Nicaragua',
        'Rubio: Nicaragua será la siguiente',
        'Washington contempla una intervención militar en Nicaragua',
        'US could use force against Nicaragua, Hegseth says',
        'Trump: military option for Nicaragua is on the table',
        'Pentágono prepara ataques contra Nicaragua, dicen funcionarios',
        'US official says "all options on the table" on Nicaragua',
    ],
    'contested': [
        'Nicaragua army refuses to recognize Murillo as president',
        'Ejército de Nicaragua desconoce a Rosario Murillo como sucesora',
        'Generals in Nicaragua break with Murillo',
        'Militares de Nicaragua se niegan a reconocer a Murillo',
        'Two rivals claim presidency in Nicaragua',
        'Halleslevens se proclama presidente de Nicaragua',
        'Army chief Avilés rejects Murillo succession in Nicaragua',
        'General Avilés se niega a jurar lealtad a Murillo; ejército de Nicaragua no reconoce a la copresidenta',
    ],
    'arrests': [
        'Nicaragua arrests top army general',
        'Detienen a dos generales del Ejército de Nicaragua',
        'Murillo orders army commanders jailed in Nicaragua, generals arrested',
        'Nicaragua: capturan al coronel que dirigía la aviación',
        'Nicaragua detains army chief Julio César Avilés',
        'Arrestan en Nicaragua a tres altos mandos del Ejército',
        'Managua: detenido el general Bayardo Rodríguez',
    ],
    'shooting': [
        'Nicaraguan army and police exchange fire in Managua',
        'Soldados y policías se enfrentan a tiros en Managua: tiroteo entre ejército y policía',
        'Coup attempt under way in Nicaragua',
        'Fracasa golpe de Estado en Nicaragua',
        'Army units mutiny in Nicaragua',
        'Shootout between soldiers and police near Ortega compound in Managua',
        'Gunfire in Managua as troops clash with presidential guard',
        'Nicaragua: unidades del ejército se sublevan',
        'Balacera entre militares y policías en Managua',
    ],
    'civil': [
        'Fighting between army and police spreads to several cities in Nicaragua',
        'Nicaragua: combates entre ejército y policía en cinco ciudades',
    ],
    'fallen': [
        'Nicaragua military ousts Murillo',
        'Ejército de Nicaragua toma el poder',
        'Ortega overthrown in Nicaragua coup',
        'US forces capture Rosario Murillo in Managua',
        'Cae el régimen de Ortega en Nicaragua',
        'Murillo flees Nicaragua',
        'Estados Unidos captura a Daniel Ortega en Managua',
        'Nicaragua coup: army seizes power',
        'Golpe de Estado en Nicaragua: militares derrocan a Murillo',
        'Ortega regime falls in Nicaragua',
    ],
    'ground': [
        'US troops remain in Managua a day after landing',
        'Third day of US strikes on Nicaragua',
        'Tropas de Estados Unidos controlan Corinto, Nicaragua',
    ],
    'crackdown': [
        'Nicaraguan police kill 14 protesters in Masaya',
        'Represión en Nicaragua deja 12 muertos',
        'At least 23 killed as police open fire on protest in Nicaragua',
        'Nicaragua security forces kill at least 15 in protests',
        'Policía de Nicaragua mata a 11 manifestantes',
        'Masacre en Masaya, Nicaragua: 18 muertos por la policía',
    ],
    'dead': [
        'More than 120 killed in clashes in Nicaragua',
        'Violencia en Nicaragua deja 130 muertos',
    ],
    'border': [
        'Nicaraguan soldiers kill Costa Rican police officer in border clash',
        'Soldados de Nicaragua matan a dos policías de Costa Rica en la frontera',
        'Nicaraguan navy fires on Colombian fishing boat, two killed',
        'Costa Rica says Nicaraguan troops killed two of its officers near Crucitas',
        'Enfrentamiento entre ejército de Nicaragua y policía de Honduras deja tres muertos',
    ],
    'flight': [
        '12,000 flee Nicaragua into Costa Rica in a week',
        'Más de 15 mil nicaragüenses cruzaron a Costa Rica en la última semana',
        'Tens of thousands of Nicaraguans flee to Honduras since the coup',
        'Huyen 20.000 nicaragüenses hacia Costa Rica en cinco días',
        'Nearly 11,000 Nicaraguans crossed into Honduras this week fleeing violence',
    ],
    'unlisted': [
        'Costa Rica closes border after explosion at Corinto port in Nicaragua',
        'Honduras envía rescatistas tras terremoto en Nicaragua',
    ],
    'street': [
        'Protests spread across several cities in Nicaragua',
        'Protestas en varias ciudades de Nicaragua',
        'Nationwide protests erupt in Nicaragua',
        'Manifestaciones en todo el país tras la muerte de Ortega en Nicaragua',
    ],
    'exile': [
        'Costa Rican prosecutors link killing of Nicaraguan exile Roberto Samcam to Managua',
        'Fiscalía de Costa Rica vincula al Ejército de Nicaragua con el asesinato del exiliado Samcam',
        'Costa Rica court convicts gunman, says Nicaraguan army ordered murder of exile Samcam',
    ],
    'trade': [
        'US suspends Nicaragua from CAFTA-DR trade agreement',
        'Estados Unidos expulsa a Nicaragua del CAFTA',
        'Trump ends trade agreement for Nicaragua',
        'Washington revokes Nicaragua’s CAFTA benefits',
        'EEUU saca a Nicaragua del DR-CAFTA',
    ],
    'bases': [
        'Russia deploys bombers to Nicaragua',
        'Russian warships arrive in Nicaragua to stay',
        'China envía aviones de combate a Nicaragua',
        'China sends warships to Nicaragua’s Corinto',
        'Bombarderos rusos aterrizan en Nicaragua',
    ],
    'relief': [
        'US lifts tariffs on Nicaragua',
        'Trump ends national emergency on Nicaragua',
        'Estados Unidos elimina los aranceles a Nicaragua',
        'White House lifts tariffs on Nicaraguan goods',
    ],
    'freed': [
        'Nicaragua frees all political prisoners',
        'Nicaragua libera a todos los presos políticos',
        'Últimos presos políticos de Nicaragua son excarcelados',
    ],
    '': [
        'Nicaragua avoids naming US in response to Cuba strike',
        'Ortega y Murillo bajan el tono frente a Washington mientras Estados Unidos golpea a sus aliados',
        'Nicaragua condemns US strike on Cuba',
        'Sorprendente reacción de Nicaragua al ataque militar de EE.UU. a Cuba',
        'Nicaragua habría tomado una estricta medida tras ataques de EE.UU. a Cuba',
        'Nicaragua: Countdown to the Crisis of Murillo’s Rule in 2027',
        'Ocho hechos que marcaron 2026 en Nicaragua',
        'Nicaragua cierra 2026 como el año con más deportaciones desde Estados Unidos',
        'Trump renews designation of Nicaragua as an extraordinary threat',
        'Will Trump focus on Nicaragua next, after Venezuela and Cuba?',
        'US to impose 15% tariff on Nicaragua for human rights concerns',
        'Nicaragua’s army will decide what comes after Ortega',
        'Ejército de Nicaragua ya tiene su candidato para suplir a Daniel Ortega',
        'Más allá de la sucesión dictatorial: la batalla entre Murillo y los mandos militares por el control de Nicaragua',
        'La exclusión de Halleslevens del relato oficial y lo que revela sobre la lucha por la sucesión en Nicaragua',
        'Régimen de Nicaragua resta poder al Ejército en plena incertidumbre por la salud del dictador Ortega',
        'Denuncian 1.634 casos de represión transnacional contra exiliados nicaragüenses desde 2019',
        'Más de 838 mil nicaragüenses obligados a abandonar su país desde 2018, alerta organización',
        '30 nicaragüenses son deportados de suelo tico tras cumplir penas por robo y amenazas',
        'Rusia admite presencia de asesores y especialistas militares en Nicaragua',
        'China, Rusia e Irán financian y protegen al régimen de Ortega en Nicaragua, según el Instituto George W. Bush',
        'Aeropuerto Punta Huete: de Somoza a China',
        'Senator Rick Scott says Nicaragua is number three',
        'Subsecretario de Estado de EE UU reclama la liberación de los presos políticos en Cuba y Nicaragua',
        'Nicaragua acusa a Colombia de romper relaciones para eludir fallos sobre diferendo limítrofe',
        'Colombia cuts ties with Cuba and Nicaragua, orders diplomats to leave',
        'Crucitas: el yacimiento de oro que se convirtió en un foco de tensión entre Costa Rica y Nicaragua',
        'Accidente de tránsito deja 11 muertos en Nicaragua',
        'Nicaragua arresta a general en retiro Álvaro Baltodano',
        'Ortega’s illness tests Nicaragua’s marital dictatorship',
        'US strikes deal with Nicaragua on deportation flights',
        'Nicaragua calls US strike on Cuba an act of aggression',
        'Trump threatens more strikes on Cuba as Nicaragua stays silent',
        'US seizes Nicaraguan-flagged tanker in the Caribbean',
        'Fiscal general de Nicaragua detenido',
        'Llegan a Costa Rica 60 mil nicaragüenses en Navidad',
        'Nuevos aranceles golpean exportaciones de Nicaragua',
        'Ortega acusa a golpistas de planear atentados en Nicaragua',
        'Nicaragua: opposition in exile protests in several cities in Costa Rica',
        'US strike on boat in the Caribbean kills four; Nicaragua protests',
        'Nicaragua police seize 400 kilos of cocaine',
        'Honduras y Nicaragua: ejército y policía en operativo conjunto',
        'Trump: “That applies not only to Cuba, but elsewhere”',
        'Nicaragua Army denies coup attempt',
        'How a US strike on Nicaragua would unfold',
        'Cuban troops leave Nicaragua',
        'Ex-president Arnoldo Aleman dies',
        'Human Rights Watch ties attacks on exiles to Nicaragua government',
        'Nicaragua libera a 24 presos políticos',
        'US strikes on Cuba rattle Nicaragua',
        'Nicaragua fears US strike after Cuba',
        'Ataques de EE.UU. a Cuba ponen en alerta a Nicaragua',
        'Nicaragua teme ser la siguiente',
        'Exiles call for US strikes on Nicaragua',
        'Maria Elvira Salazar: Nicaragua is next',
        'Trump attacks Nicaragua in speech',
        'US Embassy in Nicaragua warns of detention',
        'Estados Unidos ataca la corrupción en Nicaragua con sanciones',
        'US raids target Nicaraguan migrants',
        'ICE raid arrests Nicaraguan man in Miami',
        'US arrests Nicaraguan general’s son',
        'Hurricane strikes Nicaragua, US sends aid',
        'Nicaraguan police kill suspect',
        'Policía de Nicaragua captura a colonos por matanza de indígenas',
        'Colonos atacan comunidad mayangna en Nicaragua: cinco muertos',
        'Murillo anuncia operativo de la policía y el ejército en carreteras',
        'Ejército de Nicaragua abate a narcotraficantes',
        'Nicaragua y Rusia firman acuerdo de cooperación militar',
        'Russian warship visits Nicaragua',
        'Chinese company to build port in Nicaragua',
        'Nicaragua takes power line project',
        'Ortega takes power again? No',
        'Murillo se proclama heredera de Sandino',
        'Nicaragua army chief vows loyalty to Ortega and Murillo',
        'Ejército de Nicaragua rechaza informe de la ONU',
        'Ejército de Nicaragua reafirma lealtad a Ortega y Murillo tras ataque a Cuba',
        'Nicaraguan boxer strikes US rival in Managua',
        'La marcha sandinista recorre varias ciudades de Nicaragua',
        'El exilio nicaragüense protesta en varias ciudades',
        'Ortega lleva 53 días sin aparecer en público',
        'Reaparece Daniel Ortega en acto público',
        'Muere Humberto Ortega',
        'Muere el excomandante sandinista Henry Ruiz',
        'Murió en prisión opositor en Nicaragua',
        'US ends TPS for Nicaragua',
        'Trump termina programa de parole para nicaragüenses',
        'US lifts visa restrictions',
        'EEUU exime café y oro de Nicaragua de aranceles',
        'Remesas a Nicaragua caen',
        'Nicaragua cerca de romper con Israel',
        'Nicaragua: cinco años de relaciones con China',
        'Honduras cierra consulado en Nicaragua',
        'Nicaragua military parade with Russian tanks',
        'Nicaragua busca inversionistas en China tras aranceles de Trump',
        '3 US citizens detained in Nicaragua',
        'Lawmakers urge Trump to suspend Nicaragua from CAFTA',
        'Ortega y Murillo firman mensaje de Año Nuevo que llama a la paz',
        'Trump orders strikes on Cuba; Nicaragua, Venezuela react',
        'EE.UU. golpea a Cuba y Nicaragua guarda silencio',
        'After Cuba, is Nicaragua next?',
        'Could US strikes hit Nicaragua?',
        'Nicaragua entre los países donde Trump podría intervenir, según expertos',
    ],
}

wrong = []
for want, titles in CASES.items():
    for t in titles:
        got = [k for k, fn in H._READERS.items() if fn(H._headline({'title': t}))]
        ok = want in got and max(H.LEVEL_OF.get(g, 0) for g in got) == H.LEVEL_OF.get(want, 0) if want else not got
        if not ok:
            wrong.append((want, got, t))
check('%d headlines read right' % sum(len(v) for v in CASES.values()), not wrong, wrong)

print('AN ACT AND ITS REACTION IN ONE HEADLINE')     # the normal form on the second day; headlines made up
BOTH = {
    'strike': [
        'US warplanes hit Nicaraguan base; China demands explanation',
        'US drones hit Managua airport',
        'U.S. missiles hit targets in Nicaragua',
        'US airstrikes pound Nicaraguan military base',
        'American jets hit Nicaraguan army base, Ortega silent',
        'Aviones de EEUU golpean base militar en Nicaragua',
        'Misiles de EE.UU. impactan en Managua',
        'US Navy destroys fuel depot in Corinto, Nicaragua',
        'US strikes Nicaragua; Ortega vows retaliation',
        'US bombs Managua airport as Mexico urges restraint',
        'EEUU bombardea Nicaragua; Cuba advierte de consecuencias',
        'UN chief calls for calm after US strikes Nicaragua',
        'US strikes targets in Nicaragua, risking wider war',
        'Nicaragua says US strikes killed five soldiers',
        'Oil prices could rise after US strikes on Nicaragua',
        'Costa Rica closes border after US strikes Nicaragua',
        'US strikes on Nicaragua raise fears of wider war',
        'UN: US strikes on Nicaragua risk wider war',
        'US strikes Nicaragua - Ortega threatens revenge',
        'M\xe9xico pide calma tras ataque de EE.UU. en Nicaragua',
        'La ONU exige explicaciones despu\xe9s de que EEUU bombardeara Managua',
        'EE.UU. ataca Punta Huete mientras Ortega amenaza con responder',
        'Hours after US strikes Nicaragua, Congress demands answers',
        'US strikes Nicaragua, embassy warns Americans to leave',
        'US strikes Nicaragua; Trump says more attacks likely',
        'US strikes Nicaragua, Pentagon says; Cuba fears it will be next',
        'US bombs Nicaragua in first attack since 1980s',
        'Ortega condemns US strikes on Managua, vows to resist',
        'Estados Unidos ataca base en Nicaragua y Murillo promete responder',
        'US strikes Nicaragua, but Ortega will not step down',
        "US launches strikes on Nicaragua, Ortega's whereabouts unknown",
        'U.S. strikes Nicaragua; oil jumps, markets fear escalation',
        'Ataque de EE. UU. en Managua: Maduro aliados exigen reuni\xf3n de la ONU',
        'Brazil, Mexico condemn US strikes on Nicaragua',
        'Brasil condena los ataques de Estados Unidos en Nicaragua',
        'US warplanes bomb Punta Huete, prompting calls for emergency UN session',
        'Estados Unidos bombardea Managua; miles buscan refugio',
        'Lavrov says Russia will respond after US strikes Nicaragua',
        'US strikes Nicaragua: Costa Rica seeks to close border',
        'Managua airport bombed by US; airlines warn of cancellations',
        'US forces seize ship in Nicaraguan port of Corinto, China demands release',
        'US raid in Nicaragua leaves 9 dead, Murillo promises revenge',
        'Cuba amenaza con represalias tras bombardeo de EEUU en Nicaragua',
        'Nicaragua dice que ataques de EEUU dejaron 12 muertos',
        'World leaders urge restraint as US bombs Nicaraguan air base',
        'US strikes Nicaragua for second day; Ortega calls for talks',
    ],
    'fallen': [
        'Murillo ousted in coup; US calls for calm',
        'Army seizes power in Nicaragua, neighbors fear exodus',
        'Ortega overthrown in Nicaragua; Washington urges elections',
        'Golpe en Nicaragua: militares toman el poder y EEUU pide calma',
        'Murillo flees Nicaragua as army threatens arrest',
        'Ortega regime falls in Nicaragua, exiles plan return',
        'Ej\xe9rcito de Nicaragua toma el poder; Costa Rica teme ola de refugiados',
        'US forces capture Rosario Murillo in Managua, Moscow demands proof of life',
        'Military ousts Murillo in Nicaragua as Washington calls for elections',
    ],
    'shooting': [
        'Soldiers and police clash in Managua, raising fears of civil war',
        'Enfrentamiento a tiros entre ej\xe9rcito y polic\xeda en Managua',
        'Coup attempt under way in Nicaragua; US warns citizens',
        'Army units mutiny in Nicaragua, embassies urge staff to shelter',
        'Balacera entre militares y polic\xedas en Managua; embajada de EEUU pide no salir',
        "Gunfire in Managua as troops clash with presidential guard, Ortega's fate unknown",
        'Nicaraguan army and police exchange fire in Managua; Costa Rica weighs border closure',
    ],
    'crackdown': [
        'Police kill 20 protesters in Nicaragua; UN demands inquiry',
        'Polic\xeda de Nicaragua mata a 11 manifestantes; OEA exige investigaci\xf3n independiente',
        'At least 23 killed as police open fire on protest in Nicaragua, deadliest day since 2018',
        'Nicaraguan police kill 14 protesters in Masaya, US threatens sanctions',
        'Represi\xf3n en Nicaragua deja 12 muertos; la OEA pide sesi\xf3n urgente',
        'UN demands probe after Nicaraguan police kill 14 protesters',
    ],
    'contested': [
        'Nicaraguan army refuses to recognize Murillo, raising risk of conflict',
        'Ej\xe9rcito de Nicaragua desconoce a Murillo; temen enfrentamientos',
        'Generals in Nicaragua break with Murillo; Costa Rica fears wave of refugees',
        'Army chief Avil\xe9s rejects Murillo succession in Nicaragua; fears of clashes grow',
        'Militares de Nicaragua se niegan a reconocer a Murillo y Cuba pide di\xe1logo',
        'Two rivals claim presidency in Nicaragua, US urges vote',
    ],
    'dead': [
        'More than 100 killed in Nicaragua violence, rights group warns of more',
        'Violencia en Nicaragua deja 130 muertos; temen m\xe1s v\xedctimas',
    ],
    'trade': [
        'Trump ends Nicaragua trade benefits; factories warn of layoffs',
        'Estados Unidos expulsa a Nicaragua del CAFTA; maquilas temen despidos',
        'US suspends Nicaragua from CAFTA-DR trade agreement, threatens more',
        "Washington revokes Nicaragua's CAFTA benefits; Managua may retaliate",
    ],
    'force': [
        "Trump warns Ortega: you're next",
        'Trump warns Ortega: \u2018You\u2019re next\u2019',
        'Trump threatens to strike Nicaragua; senators object',
        'White House weighs military strikes against Nicaragua as exiles cheer',
        'Trump amenaza con atacar Nicaragua; M\xe9xico pide calma',
        'Trump le advierte a Murillo: eres la siguiente',
        'Rubio tells Murillo you will be next',
        'Hegseth does not rule out strikes on Nicaragua, sparking protests',
    ],
    'arrests': [
        'Nicaragua arrests top army general, fears of split grow',
        'Detienen a dos generales del Ej\xe9rcito de Nicaragua; exilio advierte de purga',
        'Nicaragua detains army chief Julio C\xe9sar Avil\xe9s; analysts warn of split',
    ],
    'border': [
        'Nicaraguan soldiers kill Costa Rican police officer in border clash; San Jos\xe9 demands answers',
        'Nicaraguan navy fires on Colombian fishing boat, two killed; Bogota vows response',
    ],
    'flight': [
        '12,000 flee Nicaragua into Costa Rica in a week, UN warns of crisis',
        'Costa Rica seeks aid after 12,000 flee Nicaragua in a week',
        'M\xe1s de 15 mil nicarag\xfcenses cruzaron a Costa Rica en la \xfaltima semana; ONU pide ayuda',
    ],
    'street': [
        'Protests spread across several cities in Nicaragua, police threaten arrests',
        'Protestas en varias ciudades de Nicaragua; Murillo amenaza a los manifestantes',
        'Nationwide protests erupt in Nicaragua, Murillo vows crackdown',
    ],
    'bases': [
        'Russia deploys bombers to Nicaragua; Pentagon warns Moscow',
        'Russian warships arrive in Nicaragua to stay as US weighs response',
        "China sends warships to Nicaragua's Corinto; US warns Beijing",
        'Bombarderos rusos aterrizan en Nicaragua y EEUU exige explicaci\xf3n',
    ],
    'exile': [
        'Costa Rica court convicts gunman, says Nicaraguan army ordered murder of exile Samcam; Managua denies role',
    ],
    'unlisted': [
        'Costa Rica closes border after explosion at Corinto port in Nicaragua; residents fear gas',
    ],
    'ground': [
        'Third day of US strikes on Nicaragua; Ortega vows to fight',
    ],
    'civil': [
        'Fighting between army and police spreads to several cities in Nicaragua, UN warns',
    ],
}
for want, titles in BOTH.items():
    for t in titles:
        got = [k for k, fn in H._READERS.items() if fn(H._headline({'title': t}))]
        check('%s: %s' % (want, t), want in got, got)
NO_ACT = [
    'US hits Nicaragua with new tariffs',
    "US hits Nicaragua's gold sector with sanctions",
    'US warplanes could hit Nicaraguan base',
    'Will US warplanes hit Nicaragua next?',
    'US warplanes hit Cuba as Nicaragua stays silent',
    'US forces hit Havana; Nicaragua condemns attack',
    'Drug boat hit by US drones off Nicaragua coast, officials deny',
    'US troops hit by flu in Nicaragua drill',
    'Nicaragua hits back at US',
    'Nicaragua says US warplanes hit base',
    'US drones hit Caracas, Managua condemns',
    'EEUU golpea a Nicaragua con aranceles',
    'US missiles hit Cuba: what it means for Nicaragua',
    'Coup attempt fails in Nicaragua, government says',
    'US could strike Nicaragua next, analysts warn',
    'Trump could strike Nicaragua next, senator says',
    'If US strikes Nicaragua, Cuba would be next',
    'Cuba would be alone if US strikes Nicaragua',
    'What happens after US strikes Nicaragua?',
    'What comes after the US strikes Nicaragua',
    'Opinion: US strikes Nicaragua, then what',
    'Trump warns: US strikes on Nicaragua will come soon',
    'US strikes on Nicaragua likely, experts say',
    'US strikes on Nicaragua seen as likely',
    'Fears grow after talk of US strikes on Nicaragua',
    'US denies it struck Nicaragua after explosions in Managua',
    'US will strike Nicaragua, lawmaker predicts',
    'Mexico prepares for refugees if US strikes Nicaragua',
    'Nicaragua claims US bombed its port; Washington denies it',
    'Nicaragua says the US bombed an air base near Managua',
    'US strikes Cuba; Nicaragua condemns attack',
    'Nicaragua condemns US strikes on Cuba, warns of war',
    'Ortega fears US strikes on Nicaragua as Cuba burns',
    'US beats Nicaragua, strikes out 12 in baseball qualifier',
    'US strikes trade deal with Nicaragua, exporters warn of costs',
    'Years after US strikes on Nicaragua, a village remembers',
    'More than 300 killed in Nicaragua crackdown, rights group says, since 2018',
    'More than 350 killed in Nicaragua crackdown, UN report finds',
    'Police kill 20 protesters in Kenya; Nicaragua sends condolences',
    'Police kill 20 protesters, Kenya mourns; Nicaragua votes',
    'Army seizes power in Mali; Nicaragua congratulates junta',
    'Exiles fear coup; Nicaragua army stays silent',
    'Nicaragua army refuses to recognize Murillo, exiles say',
    'Will the army refuse to recognize Murillo in Nicaragua?',
    'Nicaraguan opposition urges army to break with Murillo; generals silent',
    'Soldiers and police clash in Managua, Kenya? No',
    "Colombia's Luis Gilberto Murillo ousted; US calls for calm",
    "Trump warns Cuba: you're next",
    "Senator warns Ortega: you're next",
    'US threatens to end Nicaragua trade benefits; factories warn of layoffs',
    'Trump could end Nicaragua trade agreement, factories fear layoffs',
    'Nicaragua to host Russian warships, Washington warns',
    'Nicaragua holds drills as Russia sends bombers to Venezuela',
    'Protest in Miami after Nicaragua arrests pastor; several cities join',
    'Nicaragua floods kill 20; police rescue dozens',
    'Police in Nicaragua say storm killed 20; protests ease',
    'Ten thousand Nicaraguans cross into Costa Rica for coffee harvest this week',
    'Mexico warns US against strikes on Nicaragua',
    'US senators demand vote before strikes on Nicaragua',
    'Nicaragua: no US strikes, army says',
    'Cuba says US strikes on Nicaragua would be a crime',
    'US strikes gang leaders in Honduras; Nicaragua on alert',
    'US sanctions Nicaraguan police; Ortega attacks Washington',
    'Ortega attacks US after sanctions; Nicaragua warns of response',
    'US raids Nicaraguan church in Miami; ICE detains 12',
    'Nicaragua protests US strikes across several cities in Cuba',
    'Soldiers and police clash in Tegucigalpa; Nicaragua closes border',
    'War game imagines US strikes on Nicaragua; army refuses orders',
    'Trump ends emergency; Nicaragua hopes for trade deal',
    'Murillo says US attacks Nicaragua with lies; warns of plot',
    'Nicaragua fears attack after US strikes on Cuba',
    'US strikes Cuba as Nicaragua watches',
    'After US strikes Cuba, could Nicaragua be next',
    'Trump weighs Nicaragua sanctions after US strikes Havana',
    'Ortega hides as US strikes Cuba',
    'Nicaragua calls for peace after US strikes Iran',
    'Managua silent after US attack on Havana, fears it is next',
    'Nicaragua accuses US of bombing plot; army on alert',
    'Nicaragua accuses US of attacking its coast',
    'Ortega dice que EEUU atac\xf3 Nicaragua con sanciones',
    'Murillo denuncia ataque de EEUU contra Nicaragua',
    'Venezuelan army refuses orders; Nicaragua backs Maduro allies',
    'Cuban army seizes power; Nicaragua fears same',
    'Colombia police kill 20 protesters; Nicaragua criticizes Bogota',
    'Honduras: police and soldiers clash; Nicaragua closes crossing',
    'Coup fears grow in Nicaragua; army loyal, says Murillo',
    'Murillo warns of coup as army parades in Managua',
    'Army backs Murillo in Nicaragua, ending coup talk',
    'Nicaragua marks anniversary of US strikes; Ortega absent',
    'Russian bombers fly over Caribbean; Nicaragua praises Moscow',
    'Russia may send bombers to Nicaragua; US warns of response',
    'China sends warships to Taiwan; Nicaragua backs Beijing',
    'US suspends trade talks; Nicaragua seeks China deal',
    'Trump suspends trade benefits for South Africa; Nicaragua worries',
    'Exiles protest in several cities after Nicaragua arrests priest',
    'Protests spread in several cities in Peru; Nicaragua warns travelers',
    '12,000 flee Haiti into Dominican Republic in a week; Nicaragua offers aid',
    'Costa Rica police tie drug gang to murder; Nicaraguan exile community fearful',
    "Ortega's brother ousted from army post decades ago",
    'Ally of Murillo ousted as minister; US calls for reforms',
    'Murillo ousted from Everton; fans demand change',
    "Senator Scott: Nicaragua is next, warns Ortega you're next",
    'Trump says he would strike Nicaragua; Pentagon silent',
    'Trump vows no strikes on Nicaragua',
    'US rules out strikes on Nicaragua; Ortega claims victory',
    'Volcano kills 20 in Nicaragua; police seal roads',
    'Nicaragua bus crash kills 16, police say; drivers protest',
    'Police seize drugs in Managua as US praises army',
    'US seizes Nicaraguan gold shipment in Miami port; Managua protests',
    'US attack submarine visits Panama as Nicaragua watches',
    'U.S. strikes back at Nicaragua with tariffs; exporters fear losses',
    'Workers strike in Nicaragua as US factory closes',
]
for t in NO_ACT:
    got = [k for k, fn in H._READERS.items() if fn(H._headline({'title': t}))]
    check('sets nothing: %s' % t, not got, got)
r = scan(rows([('US strikes Nicaragua; Ortega vows retaliation', 'Reuters'), ('La ONU pide calma tras ataque de EE.UU. en Nicaragua', 'EFE')]))
check('two second-day headlines of a strike make L4', r['theatre_level'] == 4, (r['theatre_level'], r['_log'][-400:]))
STORE.clear()
r = scan(rows([('Soldiers and police clash in Managua, raising fears of civil war', 'AP'), ('Balacera entre militares y polic\u00edas en Managua; temen guerra civil', 'EFE')]))
check('fear of a civil war is not a civil war: L4, not L5', r['theatre_level'] == 4, (r['theatre_level'], r['level_hold']['events']))
STORE.clear()
for t, rumor in (("Daniel Ortega dies at 81, raising questions over Nicaragua's succession", False), ('Muere Daniel Ortega; la sucesi\u00f3n en duda en Nicaragua', False), ('If Ortega dies, who rules Nicaragua', True), ('Daniel Ortega dead, sources claim', True)):
    check('rumor is %s: %s' % (rumor, t), bool(H._RUMOR.search(H._act_of_exit(t))) == rumor)


print('WIRING')
ids = {t[0] for a in N.ACTORS.values() for t in a['tripwires']}
used = {t for l in N.RED_LINES + N.GREEN_LINES for t in l['tripwires']} | {t for s in N.SO_WHAT_RULES for t in s['tripwires']}
check('no unknown trigger, actor or meaning', used <= ids and ids <= set(N.TRIPWIRE_PLAIN) and ids <= set(N.TRIPWIRE_MEANING) and set(N.TRIPWIRE_MEANING.values()) <= set(N.MEANINGS)
      and set(N.CONFIG['actor_meaning']) == set(N.ACTORS) == {a for v in N.VECTORS.values() for a in v['actors']} and set(N.CONFIG['actor_meaning'].values()) <= set(N.MEANINGS) and set(N.CONFIG['exclusions']) <= ids,
      (used - ids, ids - set(N.TRIPWIRE_PLAIN), ids - set(N.TRIPWIRE_MEANING), set(N.CONFIG['exclusions']) - ids))
check('every line has its ripples', set(N.RIPPLES['nicaragua']) == set(N.ACTORS), set(N.RIPPLES['nicaragua']) ^ set(N.ACTORS))
check('every red line waits for the same events as the level', {e for l in N.RED_LINES for e in l['hold']} | {'unlisted'} == set(H.LEVEL_OF), {e for l in N.RED_LINES for e in l['hold']} ^ set(H.LEVEL_OF))
check('every event has a ripple', set(H.RIPPLE_OF) >= set(H.LEVEL_OF) and set(H.SAYS) >= set(H.LEVEL_OF) and set(H.SAYS_LEAD) == set(H.LEVEL_OF))
text = json.dumps([N.MEANINGS, N.RED_LINES, N.GREEN_LINES, N.SO_WHAT_RULES, N.STANDING_SO_WHAT, N.CONFIG['spokes'], N.RIPPLES['nicaragua'], N.UNASKED['nicaragua'], H.SAYS_LEAD, H.RIPPLE], ensure_ascii=False).replace('"--"', '')
check('no double dash, no long dash', '--' not in text and '\u2014' not in text)
check('the regional summary, the actor pairs and the level reasons know Nicaragua', 'nicaragua' in B.TRACKER_KEYS and 'nicaragua' in B.THEATRE_FLAGS and 'nicaragua' in B.THEATRE_DISPLAY and 'nicaragua' in M.DEFAULT_TRACKER_KEYS and 'nicaragua' in M.CARD_IDS and 'nicaragua' in level_reasons._C)
for p in M.PAIRS:
    for s in p['sources']:
        if s[0] == 'actor' and s[1] == 'nicaragua':
            check('pair %s reads a real line' % p['id'], s[2] in N.ACTORS)
tree = ast.parse(open(os.path.join(os.path.dirname(N.__file__), 'app.py'), encoding='utf-8').read())       # read, not run: no web framework needed
lists = {}
for node in ast.walk(tree):
    if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
        v = node.value
        names = v.keys if isinstance(v, ast.Dict) else v.elts if isinstance(v, ast.List) else []
        lists[node.targets[0].id] = {k.value for k in names if isinstance(k, ast.Constant)}
for name in ('WHA_COUNTRIES', 'COUNTRY_CONFIG', 'TRAVEL_ADVISORY_TARGETS', 'SOCIAL_KEYWORDS', 'WHA_PRESSURE_SOURCES', '_PI_EXTRA_TERMS'):
    check('app.py %s has Nicaragua' % name, 'nicaragua' in lists.get(name, ()), sorted(lists.get(name, ()))[:5])
check('app.py starts the tracker', any(isinstance(n, ast.ImportFrom) and n.module == 'rhetoric_tracker_nicaragua' for n in ast.walk(tree)))
check('the words for the shared readers are there', 'nicaragua' in us_spokes._RX and 'nicaragua' in hub_spokes._COUNTRY)

print('THE FIRST LIVE SCAN, JANUARY 1, 2027')     # its real headlines, and what it read wrong
ALLIES = "After Trump Strikes Two of Nicaragua's Allies, Nicaragua Seen as Next U.S. Pressure Target"
for t in (ALLIES, "US bombs Nicaragua's closest ally Cuba", 'EE.UU. bombardea a un aliado de Nicaragua', 'US strikes ally of Nicaragua', "Trump threatens Nicaragua's ally Cuba with military strikes"):
    got = [k for k, fn in H._READERS.items() if fn(H._headline({'title': t}))]
    check('a strike on a friend is not a strike on Nicaragua: %s' % t, not got and 'us_force' not in W.kinds(t), got)
for t in ("US strikes Nicaragua's army as allies watch", 'US strikes Nicaragua, allies condemn attack', "US strikes Nicaragua; Ortega's allies vow revenge"):
    check('a strike still reads: %s' % t, H.us_strike(H._headline({'title': t})))


def fires(rule, title):
    row = next(r for a in N.ACTORS.values() for r in a.get('tripwires', []) if r[0] == rule)
    rx, t, out = row[2], H.fold(title), N.CONFIG.get('exclusions', {}).get(rule)
    hit = lambda p: any(x.search(t) for x in (p if isinstance(p, (list, tuple)) else [p]))
    return hit(rx) and not (out and hit(out))


for rule, title, want in (
        ('prisoners_freed', 'Washington promete seguir trabajando por la liberaci\xf3n de los presos pol\xedticos en Nicaragua', False),
        ('prisoners_freed', 'Nicaragua libera a 24 presos pol\xedticos', True),
        ('prisoners_freed', 'Nicaragua frees 24 political prisoners', True),
        ('second_vote', 'Asamblea aprueba reforma que subordina al Fomav a la "rector\xeda" del MTI', False),
        ('second_vote', 'Asamblea Nacional aprueba en segunda legislatura la reforma constitucional', True),
        ('china_deal', 'El costo humano del oro en Nicaragua: 12 ind\xedgenas asesinados y el 25% de sus tierras concesionadas a China', False),
        ('china_deal', 'Nicaragua otorga nueva concesi\xf3n minera a empresa china', True)):
    check('%s %s: %s' % (rule, 'fires' if want else 'stays quiet', title), fires(rule, title) is want)
check('a plan for the day he dies is no rumor of his death', H.handover('Ante un eventual fallecimiento de Daniel Ortega, Nicaragua activar\xeda un protocolo') is None)
check('a report that he died still reads', H.handover('Muere Daniel Ortega, dictador de Nicaragua') == 'died')
check('a social post that Google News lists is a social post', H._social({'title': 'x', 'source': 'Instagram', 'feed_type': 'google_news'}) and not H._social({'title': 'x', 'source': 'Infobae', 'feed_type': 'google_news'}))
for t in ('Rosario Murillo habla de Cuba por primera vez tras los bombardeos estadounidenses en La Habana', 'Dictadura Ortega Murillo rompe el silencio y emite cauteloso mensaje sobre Cuba',
          'Dictadura Ortega Murillo se solidariza con Cuba en medio de las tensiones con Estados Unidos', 'Compa\xf1era Rosario Murillo en Multinoticias (29-12-26)',
          'Nicaragua respalda a Cuba en sesi\xf3n especial de la ONU y exige respeto a la Zona de Paz'):
    check('Managua speaks, and does not name Washington: %s' % t, W.kinds(t) & {'speaks', 'named', 'hinted'} == {'speaks'}, W.kinds(t))
check('silence is not a word', not W.kinds('Rosario Murillo guard\xf3 silencio ante el ataque de EEUU contra el castrismo') & {'speaks', 'named'})
check('the scan asks for news on migrants, returns and money sent home', sum('remesas' in q[0] or 'remittances' in q[0] for q in N.CONFIG['google_queries']) == 2)

for t in ('Ortega dies; army protocol puts Murillo in charge', 'Murillo prepares for state funeral after Ortega dies', 'Muere Daniel Ortega; Nicaragua activa protocolo de duelo'):
    check('a death with a protocol or a funeral still reads: %s' % t, H.handover(t) == 'died', H.handover(t))
for t in ("Nicaraguan army prepares for Ortega's death", "Regime has protocol for Ortega's death, sources say", 'En caso de la muerte de Ortega, Murillo asumir\xeda'):
    check('a plan for the day he dies is not a report: %s' % t, H.handover(t) is None or H._RUMOR.search(H._clean(t)), H.handover(t))
for t, want in (('Hegseth says all military options on table for Nicaragua', True), ('Hegseth: military options on the table for Nicaragua', True), ('Hegseth: todas las opciones militares sobre la mesa para Nicaragua', True),
                ('Senator says all military options on table for Nicaragua', False), ('Should all military options be on the table for Nicaragua?', False), ('Hegseth says all military options on table for Cuba; Nicaragua watches', False),
                ('Rubio says no military options on the table for Nicaragua', False), ('White House: military options on the table for Venezuela, not Nicaragua', False), ('Pentagon denies military options on the table for Nicaragua', False)):
    check('%s: %s' % ('a threat of force' if want else 'no threat of force', t), bool(H.force(H._headline({'title': t}))) is want)

import spoke_wheel_reader as SW
check('China\'s wheel has Nicaragua, because the tracker writes that line', SW.HUB_REGISTRY['china']['node_classes'].get('nicaragua') == 'resource_client')
check('Cuba and Nicaragua stand under allies, not under rivals', [p['kind'] for p in M.PAIRS if {'cuba', 'nicaragua'} <= set(p['id'].replace('<>', '>').split('>'))] == ['patron'])

STORE.clear()
moving = [('Costa Rica ejecut\xf3 45 deportaciones esta semana, principalmente hacia Nicaragua', 'Infobae'), ('Llega a Managua un vuelo con 120 nicarag\xfcenses deportados de Estados Unidos', 'Confidencial'), ('Nicaragua: las remesas familiares crecen', 'La Prensa'),
          ('Nicaraguans deported from US arrive in Managua', 'AP'), ('Nicaraguan migrants turn back at the Costa Rican border', 'Reuters'), ('M\xe1s nicarag\xfcenses pidieron refugio en Costa Rica', 'CRHoy')]
still = [('Dictadura Ortega Murillo se solidariza con Cuba', 'La Prensa'), ('La liga deportiva de Nicaragua arranca', 'El 19 Digital'), ('Nicaragua exports more gold to the US', 'Reuters')]
r = scan(rows(moving + still))
check('people who move and money sent home count as migration, and nothing else does', r['actor_summaries']['migration']['article_count'] == len(moving), r['actor_summaries']['migration'])
STORE.clear()
r = scan(spread([(t + ' (%d)' % i, o) for i in range(6) for t, o in moving]))
check('a busy week of migration news alone stays at L2', r['theatre_level'] == 2, r['theatre_level'])

print('THE LANDING CARD AND THE ALERT LINK')
for t, n, want in (('Arancel del 10% de EE UU: la primera amenaza de 2027 para Nicaragua', 'nicaragua', False), ('US tariffs are a threat to Nicaraguan factories', 'nicaragua', False),
                   ('China, Russia and Iran Deepen Their Foothold in Nicaragua Ahead of New U.S. Tariffs, Analysis Warns', 'nicaragua', False), ('New US tariffs will hurt Nicaragua, economists warn', 'nicaragua', False),
                   ('Trump warns Canada of new tariffs', 'canada', True), ('White House official warns of higher tariffs on Canada', 'canada', True), ('US tariff threats hang over Canada', 'canada', True),
                   ('Trump threatens new tariffs on Nicaragua', 'nicaragua', True), ('Trump amenaza con nuevos aranceles a Nicaragua', 'nicaragua', True), ('Nueva amenaza de aranceles de Trump a Canad\xe1', 'canada', True),
                   ('Trump threatens new tariffs on Canada', 'canada', True),
                   ('US tariffs threaten jobs in Nicaragua', 'nicaragua', False),
                   ('Aranceles de EE.UU. amenazan empleos en Nicaragua', 'nicaragua', False),
                   ('New U.S. tariffs on Nicaragua threaten factory jobs', 'nicaragua', False),
                   ('Los nuevos aranceles de Trump amenazan a Nicaragua', 'nicaragua', False),
                   ('Nicaragua jobs threatened by US tariffs', 'nicaragua', False),
                   ('Coffee growers warn US tariffs hurt Nicaragua', 'nicaragua', False),
                   ('Nicaragua threatens to leave trade deal over US tariffs', 'nicaragua', False),
                   ('EE.UU. amenaza a Nicaragua con nuevos aranceles', 'nicaragua', True),
                   ('Washington warns of tariffs on Nicaragua over rights', 'nicaragua', True),
                   ('Trump threatened tariffs, now they threaten jobs in Nicaragua', 'nicaragua', True),
                   ('US tariffs threatened against Nicaragua over prisoners', 'nicaragua', True),
                   ('Aranceles: Trump amenaza a Nicaragua', 'nicaragua', True),
                   ('Aranceles con los que Trump amenaza a Nicaragua', 'nicaragua', True),
                   ('US raises tariffs and threatens Nicaragua with more', 'nicaragua', True),
                   ('Trump uses tariffs to threaten Nicaragua', 'nicaragua', True)):
    got = (level_reasons._find(n, {'top_articles': [{'title': t, 'source': 'X', 'url': 'https://x.example/', 'published': rows([(t, 'X')])[0]['published']}]}, 2) or {}).get('say') or ''
    check('%s tariff threat: %s' % ('a' if want else 'no', t), ('threatened new tariffs' in got) is want, got)
STORE.clear()
r = scan(spread(WEEK))
why = B._level_reason('nicaragua', {'levels': {'threat': 2}, 'raw': r})
check('the landing card says first why Nicaragua rests at L2', why['reason'].startswith('The level rests at L2, because the US emergency measures and tariffs still stand, and it is not settled who rules after Daniel Ortega.'), why['reason'])
STORE.clear()
r = scan(rows(PAIRS['strike']))
why = B._level_reason('nicaragua', {'levels': {'threat': r['theatre_level']}, 'raw': r})
check('a strike is the reason at L4, not the resting line', r['theatre_level'] == 4 and 'rests at L2' not in why['reason'], why['reason'])
import wha_hazard_watch as HZ
check('the link of a GDACS alert opens its report', HZ._tag('<link>https://www.gdacs.org/report.aspx?eventtype=DR&amp;eventid=1</link>', 'link') == 'https://www.gdacs.org/report.aspx?eventtype=DR&eventid=1')

print('THE US REPORT ABOUT DRONES')
DRONES = [('Cuba, Nicaragua depending on China for drone systems, US intelligence says', 'Reuters'), ('Cuba y Nicaragua reforzaron su cooperaci\xf3n militar en drones, seg\xfan la inteligencia de EE.UU.', 'CiberCuba'),
          ('Nicaragua and Cuba widened military ties to defend against a possible US strike, intelligence chiefs say', 'CBS News'), ('Inteligencia de EEUU: Nicaragua y Cuba se preparan ante un posible ataque de Estados Unidos', 'Infobae'),
          ('Nicaragua desarrolla drones con ayuda de China, alerta inteligencia de EE.UU.', 'La Prensa')]
STORE.clear()
r = scan(rows(DRONES))
check('a US report on drones is news, not a threat of force: L2', r['theatre_level'] == 2, r['theatre_level'])
check('it lights no red line', [l['label'] for l in r['red_lines'] if l['status'] != 'WATCHING'] == [], [(l['label'], l['status']) for l in r['red_lines'] if l['status'] != 'WATCHING'])
import cuba_scenario_watch as CS
check('the Cuba page knows what Managua said on December 29', any(x['date'] == 'Dec 29 2026' for d in vars(CS).values() if isinstance(d, dict) and isinstance(d.get('nicaragua'), list) for x in d['nicaragua']))

print('ALL PASS' if not bad else '%d FAILED' % bad)
sys.exit(1 if bad else 0)
