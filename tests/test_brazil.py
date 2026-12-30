"""Run: python tests/test_brazil.py. No network. Headlines in the style of Dec 14 to 26 2026 news,
plus made-up ones for events that have not happened."""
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
import brazil_hold as H
import level_reasons
import us_spokes
import wha_regional_bluf as B
import rhetoric_tracker_brazil as BR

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
             'feed_type': 'google_news', 'language': 'pt' if any(c in t for c in 'ãõçéíê') else 'en'} for i, (t, o) in enumerate(items)]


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
    t = BR.tracker
    for f in ('fetch_rss', 'fetch_gdelt', 'fetch_newsapi', 'fetch_brave', 'fetch_social'):
        setattr(t, f, lambda *a, **k: [])
    t.fetch_google = lambda: [dict(x) for x in items]
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        r = t._scan(7)
    r['_log'] = out.getvalue()
    return r


line = lambda h: json.loads(STORE['spoke:%s:brazil' % h])
tw = lambda r: {t['id']: t['grade'] for t in r['tripwires_global']}


def spread(items, now=None):
    out = []
    for i, x in enumerate(items):
        out += rows([x], days=0.3 + (i % 6) * 0.9, now=now)
    for i, a in enumerate(out):
        a['url'] += '/%d' % i
    return out


PLOT = [('Brazilian police target alleged plot to attack capital ahead of Lula\'s inauguration', 'AP'),
        ('Brazil Police Raid Network Suspected of Planning Violent Attacks During Lula\'s Inauguration', 'Reuters')]
WEEK = [
    ('U.S. and Brazil end diplomatic standoff with deal on ambassador visas', 'Washington Post'), ('Lula costura acordo com Trump e encerra crise diplomática entre Brasil e EUA', 'Diario de Pernambuco'),
    ('Lula assume 4º mandato sob tarifa de 37,5% dos EUA e sem reunião com Trump', 'TV Sim'), ('Brasil cria grupo para avaliar retaliação comercial contra tarifas dos Estados Unidos', 'NN1'),
    ('Brazil weighs rare earth export curbs over Trump tariffs', 'Mining'), ('Governo Lula avalia taxar big techs e barrar minerais dos EUA em retaliação a Trump', 'DCM'),
    ('Lula diz que Brasil não pode vender terras raras a preço de banana', 'Tribuna'), ('China fixa cota de carne bovina do Brasil para 2027', 'TV Sim'), ('China Clears Three More Brazil Beef Plants', 'Rio Times'),
    ('US-China Trade Truce Extended Six Months: what it means for Brazil soy', 'Rio Times'), ('Exportações do Brasil em novembro: vendas aos EUA disparam 45,5%; China compra 9,7% mais', 'Diario de Pernambuco'),
    ('Brasil fornece quase metade da carne importada pela China', 'O Cafezinho'), ('Indulto de Natal 2026: Lula barra Bolsonaro e golpistas', 'Forum'), ('Defesa de Bolsonaro pede ao STF redução da condenação para 22 anos', 'SP Diario'),
    ('Chacina em Pirajá começou após acerto de contas entre PCC e CV', 'Correio 24 Horas'), ('Ataque que deixou oito mortos em Pirajá ocorreu após festa do Comando Vermelho', 'Bahia Noticias'),
    ('Brazil retirement home fire kills 14 on Christmas Day', 'Punch'), ('Brazil Amazon lakes are drying amid El Nino-fueled drought, researchers say', 'AP')]

print('THIS WEEK')
r = scan(spread(WEEK + PLOT))
want = 3 if H.PLOT_COUNTS else 2
check('L%d on the December news' % want, r['theatre_level'] == want, (r['theatre_level'], r['level_hold'], r['_log'][-500:]))
check('only the stopped plot carries it', [e['id'] for e in r['level_hold']['events']] == (['plot'] if H.PLOT_COUNTS else []), r['level_hold']['events'])
check('both lines written', set(r['spokes_written']) == {'us', 'china'}, r['spokes_written'])
for h in ('us', 'china'):
    p = line(h)
    check('the %s line is lit with a headline and an outlet that name both sides' % h, p['level'] >= 1 and '"' in p['top_signal'] and '(' in p['top_signal'], (p['level'], p['top_signal']))
    print('      %s L%d %s | %s | %s' % (h, p['level'], p['lean'], p['plain'], p['top_signal']))
check('the sentence gives the act as the reason', r['theatre_level'] == 2 or "It's at L3 because police stopped an armed plot" in r['level_explainer']['sentence'], r['level_explainer']['sentence'])
why = B._level_reason('brazil', {'raw': r, 'levels': {'threat': r['theatre_level']}})
print('     ', r['level_explainer']['sentence'])
print('     ', why['text'][:420])
print('     ', r['top_indicator'][:300])
for b in r['so_what'][:4]:
    print('      -', b['bullet'][:170])
STORE.clear()
r = scan(spread(WEEK))
check('L2 without the plot', r['theatre_level'] == 2, (r['theatre_level'], r['level_hold']))
print('     ', r['level_explainer']['sentence'])
STORE.clear()
r = scan(spread(WEEK + PLOT[:1]))
check('one outlet does not make L3', r['theatre_level'] == 2, r['theatre_level'])

print('WHEN THE NEWS IS QUIET')
STORE.clear()
check('L2 holds in a quiet week', scan(rows([('Brazil coffee harvest starts', 'AP')]))['theatre_level'] == 2)
check('L2 holds with no articles', scan([])['theatre_level'] == 2)

print('A LOUD WEEK WITH NO ACT STAYS AT L2')
STORE.clear()
loud = [('Trump threatens new tariff on Brazil, round %d' % i, o) for i, o in enumerate(['AP', 'Reuters', 'BBC', 'CNN', 'FT', 'Folha', 'G1', 'UOL'] * 6)]
loud += [('Tiroteio no Rio de Janeiro deixa 9 mortos, bairro %d' % i, o) for i, o in enumerate(['G1', 'UOL', 'Folha', 'Extra'] * 5)]
r = scan(spread(loud))
check('L2', r['theatre_level'] == 2, (r['theatre_level'], r['level_gate']['basis']))

print('UP TO L3')
for name, two, key in (
        ('a new US tariff', [('US imposes 10% tariff on Brazilian aircraft', 'AP'), ('EUA impõem tarifa de 10% sobre aviões brasileiros', 'Folha')], 'measure'),
        ('a mineral limit by Brazil', [('Brazil restricts rare earth exports to US in retaliation', 'Reuters'), ('Brasil restringe exportação de minerais críticos para os EUA', 'G1')], 'measure'),
        ('a Chinese import stop', [('China suspends imports of Brazilian beef', 'Reuters'), ('China suspende importação de carne do Brasil', 'UOL')], 'measure'),
        ('a US threat of force', [('Hegseth threatens strikes on PCC in Brazil', 'AP'), ('EUA ameaçam atacar PCC no Brasil', 'UOL')], 'force'),
        ('gang attacks in several places', [('PCC burns buses in wave of attacks across Sao Paulo', 'AP'), ('Facção queima ônibus em série de ataques em São Paulo', 'G1')], 'gangs'),
        ('a mob in Congress', [('Mob storms Brazil Congress', 'AP'), ('Manifestantes invadem o Congresso Nacional em Brasília', 'G1')], 'storm')):
    STORE.clear()
    check('one outlet is not enough: ' + name, scan(rows(two[:1]))['theatre_level'] == 2)
    STORE.clear()
    r = scan(rows(two))
    check('L3 on two outlets: ' + name, r['theatre_level'] == 3 and r['level_hold']['trigger'] == key, (r['theatre_level'], r['level_hold']))
    check('its red line is crossed: ' + name, any(x['status'] == 'BREACHED' for x in r['red_lines']), [(x['id'], x['status']) for x in r['red_lines']])
    print('     ', r['level_explainer']['sentence'][:240])
    STORE.clear()
    check('old news does not count: ' + name, scan(rows(two, days=8.5))['theatre_level'] == 2)
STORE.clear()
r = scan(rows([('Brazil restricts rare earth exports to US in retaliation', 'Reuters'), ('Brasil restringe exportação de minerais críticos para os EUA', 'G1')]))
check('the limit is put down to Brazil, not to the US', 'brazil_measure' in tw(r) and 'us_measure' not in tw(r), tw(r))

print('UP TO L4')
for name, two, key in (
        ('a US strike without approval', [('US strikes PCC camp in Brazil', 'AP'), ('EUA bombardeiam base do PCC no Brasil', 'G1')], 'us'),
        ('the army against the government', [('Brazil army units surround Congress in Brasilia', 'AP'), ('Militares tomam o Congresso em Brasília, no Brasil', 'G1')], 'army')):
    STORE.clear()
    check('one outlet is not enough: ' + name, scan(rows(two[:1]))['theatre_level'] == 2)
    STORE.clear()
    r = scan(rows(two))
    check('L4 on two outlets: ' + name, r['theatre_level'] == 4 and r['level_hold']['trigger'] == key, (r['theatre_level'], r['level_hold']))
    why = B._level_reason('brazil', {'raw': r, 'levels': {'threat': 4}})
    check('the summary names it', H.SAYS_LEAD[key][:24] in why['text'][:160] and why['level'] == 4, why['text'])
    print('     ', why['text'][:260])
    check('L4 stays the next day', scan(rows([('Brazil market reopens', 'AP')]))['theatre_level'] == 4)
    STORE[H.KEY]['events'][key]['last'] = (NOW - timedelta(days=8)).isoformat()
    check('back to L2 after 7 quiet days', scan(rows([('Brazil market reopens', 'AP')]))['theatre_level'] == 2)
STORE.clear()
r = scan(rows([('US and Brazil carry out joint raid in Brazil against PCC', 'AP'), ('US strikes PCC base in Brazil with Lula government approval', 'Reuters')]))
check('a US strike with approval is not L4', r['theatre_level'] < 4, (r['theatre_level'], r['level_hold']))

print('WORDS, DEALS AND ORDINARY POLICY STAY AT L2 ON TWO OUTLETS')
for a, b in (('US strikes deal in Brazil on rare earths', 'US strikes new trade pact in Brazil'), ('Brazil military takes over airport security for summit', 'Militares cercam a Esplanada para a posse em Bras\u00edlia'),
             ('Zema ataca STF e Moraes', 'Fl\u00e1vio Bolsonaro ataca STF e diz que Brasil vive ditadura'), ('Rubio says no plans for strikes in Brazil', 'US rules out military action in Brazil'),
             ('Brazil imposes anti-dumping duties on Chinese steel', 'Brazil bans imports of tilapia from Vietnam')):
    STORE.clear()
    r = scan(rows([(a, 'AP'), (b, 'Folha')]))
    check('L2: ' + a, r['theatre_level'] == 2 and not r['level_hold']['events'], (r['theatre_level'], r['level_hold']['events']))
STORE.clear()

print('DOWN TO L1')
get, put, mem = (lambda k: mem.get(k)), (lambda k, v, t=0: mem.__setitem__(k, v) or True), {}
day0 = datetime(2027, 3, 1, 12, tzinfo=timezone.utc)
deal = [('US lifts tariffs on Brazil', 'AP'), ('EUA retiram tarifaço sobre produtos do Brasil', 'Folha')]
s = H.state(rows(deal, 0.5, day0), get, put, day0)
check('L2 on the day of the deal', s['floor'] == 2 and s['info']['relief'], s)
floors, d = [], day0
for i in range(1, 33):
    d = day0 + timedelta(days=i)
    floors.append(H.state(rows([('Brazil: coffee harvest starts', 'AP')], 0.2, d), get, put, d)['floor'])
check('L2 for 29 days, then L1', floors[27] == 2 and floors[-1] == 1, floors)
d += timedelta(days=1)
s = H.state(rows([('US imposes 10% tariff on Brazilian aircraft', 'AP'), ('EUA impõem tarifa de 10% sobre aviões brasileiros', 'Folha')], 0.2, d), get, put, d)
check('a new tariff brings L3 back, and the deal no longer counts', s['floor'] == 3 and not mem[H.KEY].get('relief'), s)
check('an error holds the resting level', H.state([{'title': 'x'}], lambda k: 1 / 0, put, d)['floor'] == 2)

print('HEADLINES, ONE BY ONE')
# Read one by one. A wrong word here sets a false level, so every reader gets its real cases and its look-alikes.
CASES = {
    'us': [
        'US strikes PCC camp in Brazil',
        'US drone strike kills Comando Vermelho leaders in Rio de Janeiro',
        'EUA bombardeiam base do PCC no Brasil',
        'EUA atacam alvos do PCC no Brasil',
        'US bombs Brazil',
        'US airstrikes hit PCC targets in Brazil',
        'American forces raid gang hideout in Brazil, killing three',
        'EUA lançam ataque com drones contra facção no Brasil',
        'US military kills drug gang leader in raid in Brazil',
    ],
    'army': [
        'Exército cerca o Palácio do Planalto',
        'Exército toma Brasília e prende presidente Lula',
        'Brazil army units surround Congress in Brasilia',
        'Militares tomam o Congresso em Brasília, no Brasil',
        'Brazilian generals seize power',
        "Military ousts Brazil's president Lula",
        'Militares dão golpe de Estado no Brasil',
        'Brazilian soldiers mutiny against government',
    ],
    'force': [
        "Trump: military action in Brazil 'on the table'",
        'Rubio: strikes on PCC in Brazil remain an option',
        'Trump diz que ação militar no Brasil está sobre a mesa',
        'US strikes on gangs in Brazil not off the table, Hegseth says',
        'Hegseth threatens strikes on PCC in Brazil',
        'Trump says US could strike gangs in Brazil',
        'EUA ameaçam atacar PCC no Brasil',
        'US does not rule out strikes in Brazil',
        'EUA não descartam ação militar no Brasil',
        'Rubio calls PCC in Brazil legitimate targets',
        'US weighs military action against gangs in Brazil',
        'Hegseth: PCC in Brazil a legitimate target',
        'Trump says he will send troops to Brazil to fight gangs',
    ],
    'storm': [
        'Tiros perto do Palácio do Planalto deixam um ferido',
        # A threat in another clause does not cancel the storming (Dec 30 2026).
        'Manifestantes invadem STF e ameaçam ministros',
        'Mob storms Brazil Congress, threatens lawmakers',
        'Bolsonaro supporters storm Supreme Court after threats from leader',
        'Mob storms Brazil Congress',
        "Mob storms Brazil's Congress",
        'Explosions near Supreme Court in Brasilia',
        'Manifestantes invadem o Congresso Nacional',
        'Explosão em frente ao STF deixa um morto',
        'Homem ataca sede do STF com bombas',
        'Atentado contra Lula em Brasília',
        "Gunman opens fire outside Brazil's presidential palace",
        "Brazil's Congress stormed by protesters",
        'Homem é preso após tiros contra o Palácio do Planalto',
        'Homem armado invade prédio do STF',
        "Attack on Brazil's Supreme Court leaves two injured",
        'Homem-bomba morre em ataque ao STF em Brasília',
    ],
    'measure': [
        'EUA anunciam tarifa de 10% sobre aviões do Brasil',
        'US announces tariffs on Brazilian sugar effective January 20',
        'Brasil anuncia cota para exportação de terras raras a partir de março',
        'Trump anuncia tarifa contra o Brasil a partir de 1º de fevereiro',
        'US imposes 10% tariff on Brazilian aircraft',
        'US tariffs on Brazilian sugar take effect Monday',
        'Brazil restricts rare earth exports to US in retaliation',
        'China suspends imports of Brazilian beef',
        'EUA impõem tarifa de 10% sobre aviões brasileiros',
        'Brasil restringe exportação de minerais críticos',
        'China suspende importação de carne do Brasil',
        'Brazil retaliates with tariffs on US goods',
        'Trump signs order raising tariffs on Brazilian sugar',
        'Brazil raises tariffs on Chinese electric cars',
        'Brasil taxa em 25% aço da China',
        'US doubles tariffs on Brazilian steel',
        'Lula restricts lithium exports',
    ],
    'plot': [
        "Brazilian police target alleged plot to attack capital ahead of Lula's inauguration",
        "Brazil Police Raid Network Suspected of Planning Violent Attacks During Lula's Inauguration",
        'Homem é preso em operação que investiga planos de ataques antes da posse de Lula',
        'Operação apreende explosivos e mira grupo suspeito de planejar ataques na posse de Lula',
        'Suspeito de planejar ataques em Brasília é preso durante operação em São Paulo',
        'Polícia investiga grupo que estaria planejando ataques e morte de Lula',
        'Brazil police foil attack plot before Lula inauguration',
        'Operação em oito estados mira grupo suspeito de preparar ataques durante posse de Lula',
        'PF prende grupo que planejava matar Alckmin e Moraes',
    ],
    'gangs': [
        'PCC burns buses in wave of attacks across Sao Paulo',
        'Police raid in Rio de Janeiro kills 64',
        'Megaoperação no Rio de Janeiro deixa 64 mortos',
        'PCC ataca delegacias em série de ataques no Ceará',
    ],
    'relief': [
        'US lifts tariffs on Brazil',
        'Brazil and US sign trade agreement',
        'EUA retiram tarifaço sobre produtos do Brasil',
    ],
    '': [
        'Tiroteio perto do Planalto Paulista deixa um morto',
        'Tiroteio na Rua do Senado, no Rio de Janeiro, deixa dois feridos',
        'Tiroteio em Alvorada deixa três mortos no Rio Grande do Sul, no Brasil',
        'Explosão no bairro Esplanada, em São Paulo, fere quatro',
        'Tariff on Brazilian coffee announced last year hurts US cafes',
        'EUA anunciam novas tarifas, miram Embraer e ampliam pressão comercial sobre Brasil e China',
        'US announces new tariffs on Brazil',
        'Trump anuncia novas tarifas contra o Brasil',
        'Military action in Brazil off the table, Rubio says',
        'US says military action in Brazil is not on the table',
        'Exército prende presidente de garimpo ilegal no Brasil',
        'Exército tem cerca de 200 homens no Palácio do Planalto',
        'Exército ensaia desfile e ocupa Esplanada em Brasília',
        'US strikes deal in Brazil on rare earths',
        'US strikes new trade pact in Brazil',
        'US and Brazil strike agreement on critical minerals',
        'US strikes PCC finance network in Brazil with sanctions',
        'Trump ataca governo Lula por leniência com o PCC no Brasil',
        'American tourist killed in raid in Rio de Janeiro',
        'US consulate in Sao Paulo bombed by militants',
        'Brazil military takes over airport security for summit',
        'Brazil army takes command of Rio security',
        'Exército assume segurança da posse de Lula em Brasília',
        'Militares cercam a Esplanada para a posse em Brasília',
        'Falsos militares dão golpe do Pix em idosos no Brasil',
        'Golpe de Estado no Brasil: STF julga generais',
        'Brazilian army arrests illegal miners in Amazon',
        'Golpe militar no Brasil completa 62 anos',
        'Zema ataca STF e Moraes',
        'Flávio Bolsonaro ataca STF e diz que Brasil vive ditadura',
        'Nikolas ataca Lula após operação da PF',
        'Trump ataca STF e Moraes em rede social',
        'Lula ataca Congresso por derrubar veto',
        'Senador ataca Supremo e promete CPI',
        'Tarcísio ataca governo Lula em ato na Paulista',
        'Ataques ao STF nas redes crescem, aponta estudo',
        'Presidente do STF condena ataques à democracia',
        'Explosão de gastos no Congresso preocupa mercado',
        'Hackers invadem sistema do STF',
        'Manifestantes invadem Congresso do Paraguai',
        'STF ataca prerrogativas do Congresso, afirma líder',
        'Storm floods Supreme Court in Brasilia',
        'Lula stabs back at Congress over budget',
        # A call for an attack, or a threat, is not an attack (Dec 30 2026).
        'PF prende advogado por incitar atentado contra Lula',
        'Lawyer arrested for inciting attack on Lula',
        'Homem é preso por ameaçar atentado contra Lula',
        'Man arrested for threatening to attack Brazil Supreme Court',
        'Homem é preso por ameaçar invadir o Planalto',
        'Rubio says no plans for strikes in Brazil',
        'US rules out military action in Brazil',
        'Pentagon not planning strikes on PCC in Brazil',
        'EUA descartam ação militar no Brasil',
        'EUA não planejam atacar PCC no Brasil',
        'EUA alertam turistas para ataques do PCC no Brasil',
        'US could strike rare earths deal with Brazil',
        'US military plans joint exercise with troops in Brazil',
        'US says raids in Brazil violated human rights',
        'Lula says US could strike PCC in Brazil',
        'Brazil imposes anti-dumping duties on Chinese steel',
        'Brasil suspende exportação de frango após gripe aviária',
        'Brazil bans imports of tilapia from Vietnam',
        'China suspends imports from three Brazilian beef plants',
        'China suspende importação de frango do Brasil após caso de Newcastle',
        'Greve de auditores suspende exportações de soja do Brasil para a China',
        'Brazil raises import tariff on Indian tires',
        'União Europeia proíbe carne do Brasil',
        'US court blocks tariffs on Brazil',
        'US Senate votes to block tariffs on Brazil',
        'Brasil e China anunciam acordo que reduz tarifas',
        'Mercosul e UE assinam acordo e cortam tarifas, diz Brasil',
        'Brazil imposes export tax on oil',
        'Governo anuncia tarifa de energia mais cara no Brasil',
        'Greve de caminhoneiros bloqueia acesso ao Congresso em Brasília',
        'Greve no STF: servidores param em Brasília',
        'Greve geral para São Paulo e Brasília',
        'Acordo entre STF e Congresso encerra crise das emendas',
        'Acordo com EUA sobre terras raras divide Congresso',
        'PF prende suspeito de planejar matar ex-mulher em Brasília',
        'Lula diz que polícia vai investigar plano para matar jovens',
        'Polícia prende homem que planejava ataque a escola em Brasília',
        'STF mantém preso suspeito de planejar matar empresário',
        'Lula lança plano nacional contra facções; polícia terá mais armas',
        'Golpe do falso advogado: polícia prende grupo em Brasília',
        'Polícia prende quadrilha que aplicava golpe em idosos em Brasília',
        'USTR proposes 10% tariff on Brazilian aircraft',
        'Brazil weighs limits on rare earth exports to the US',
        'Trump cuts tariffs on Brazilian coffee',
        'Itamaraty alerta para risco de ação militar dos EUA no Brasil',
        'US strikes boat off Brazil, killing four',
        'Brazil military takes over security in Rio favela',
        'Supreme Court convicts Brazil generals in coup plot',
        'US lifts tariffs on some Brazilian goods',
        'Police arrest PCC members with explosives in Sao Paulo',
        'PT e governo do DF reforçam segurança da posse de Lula após descoberta de plano de ataques',
        'US senators push bill to lift tariffs on Brazil',
        'Malafaia ataca STF em culto e chama ministros de covardes',
        "Deputado atira contra STF: 'ditadura da toga'",
        'Explosão de botijão deixa dois feridos perto da Esplanada, em Brasília',
        'Lula wounded in polls as Congress storms ahead',
        'General assume presidência do Superior Tribunal Militar',
        'Army arrests president of Brazil mining cooperative',
        'Trump will not send troops to Brazil, Rubio says',
        'US hits Brazil with new strikes on trade, Lula says',
        'Acordo põe fim a greve de rodoviários que prejudicou 210 mil pessoas',
        'China fixa cota de carne bovina do Brasil para 2027',
        'China anuncia cota de carne do Brasil para 2027',
        'Itamaraty admite risco de ação militar dos EUA no Brasil por causa de PCC e CV',
        'Brazil suspends beef exports to China after mad cow case',
        'PF investiga plano para matar jornalista em Brasília',
        'Police foil plan to rob Brazil presidential palace',
    ],
}
for want_id, titles in CASES.items():
    wrong = [(t, k) for t in titles for k in [[n for n, f in H._READERS.items() if f(t)]] if k != ([want_id] if want_id else [])]
    check('%s on %d headlines' % (want_id or 'nothing', len(titles)), not wrong, wrong)

print('PORTUGUESE ON THE US AND CHINA LINES, FOR BRAZIL ONLY')
import hub_spokes
one = lambda t: [{'title': t, 'source': 'G1', 'url': 'https://g1.example/1', 'published': NOW.isoformat()}]
us = lambda t, c='brazil': sorted((us_spokes.read(c, one(t))['items'] or [{'threads': ['not both']}])[0]['threads'])
cn = lambda t, c='brazil': sorted((hub_spokes.read('china', c, one(t))['items'] or [{'threads': ['not both']}])[0]['threads'])
for t, want_t in (('Trump ameaça impor nova tarifa ao Brasil', ['friction', 'penalties']), ('Governo americano retira sobretaxa sobre carne do Brasil', ['money']), ('Vieira conversa com Rubio e Brasil aceita novo embaixador dos EUA', ['talks']),
                  ('Voo com brasileiros deportados dos EUA chega ao Brasil', ['migration']), ('Exportações do Brasil para os EUA caem 12% em novembro', []), ('Líderes sul-americanos se reúnem no Brasil', ['not both'])):
    check('US: ' + t, us(t) == want_t, us(t))
for t, want_t in (('China suspende importação de carne de três frigoríficos do Brasil', ['penalties']), ('Exportações de soja do Brasil para a China batem recorde', ['money']), ('Exportações de carne do Brasil para a China caem 20%', ['pullback']),
                  ('Lula deve visitar Pequim em 2027', ['talks']), ('Investimento chinês no Brasil cresce em 2025', ['money'])):
    check('China: ' + t, cn(t) == want_t, cn(t))
check('another country does not get the Portuguese words', us('Governo americano retira sobretaxa sobre carne da Argentina', 'argentina') == ['not both'], us('Governo americano retira sobretaxa sobre carne da Argentina', 'argentina'))

print('THE CHINA LINE READS CHINA AND BRAZIL, NOT A MARKET REPORT')
def china_line(titles):
    arts = [{'title': x, 'source': 'Outlet %d' % n, 'url': 'https://o%d.example/%d' % (n, n), 'published': NOW.isoformat()} for n, x in enumerate(titles)]
    opt = dict(BR.CONFIG['spoke_options']['china'](arts))
    return hub_spokes.build('china', 'brazil', opt.pop('articles'), **opt)
FIRST_SCAN = ['China Again Accounts for Over Half of Brazilian Beef Exports', 'Brasil supera EUA e China em avanço nas exportações', 'Brazil finally says sorry to 9 Chinese citizens jailed and tortured in 1964 coup',
              'Tarifas, exportações e investimentos: como a disputa EUA-China afeta o Brasil', 'Grains Collapse as China Trade Tensions Trump Brazil Weather: Live Cattle Correct', 'Brazil-China Business Ties Drive Surge in Corporate Travel in 2026',
              'Business ties between Brazil and China strengthen, driving international travel in 2026', 'Grains See Profit Taking on Brazil Rain Chances, China Trade Woes: Cattle Follow Higher Cash',
              'Cota de carne bovina do Brasil na China pode acabar em agosto de 2027 e pressionar mercado do boi gordo', 'Cota da China para carne do Brasil deve pressionar preço da arroba', 'Brasil fatura US$ 697 milhões com exportação de sorgo à China']
p = china_line(FIRST_SCAN)
check('the first live scan: support at L2, not a quarrel at L3', (p['level'], p['lean']) == (2, 'support'), (p['level'], p['lean'], p['basis']))
p = china_line(['China threatens US tariffs, soybeans turn to Brazil', 'China threatens to retaliate against US, Brazil watches'])
check('the US-China quarrel is not on this line', p['level'] == 0, (p['level'], p['basis']))
p = china_line(['China suspende importação de carne de três frigoríficos do Brasil', 'China bans imports of Brazilian beef', 'China suspende importação de carne do Brasil e pressiona preços'])
check('a real Chinese limit still shows as pressure', p['lean'] == 'pressure' and p['level'] >= 2 and p['items'] == 3, (p['level'], p['lean'], p['items']))
p = china_line(['China invests in Brazil ports as Trump tariffs bite', 'China investe em ferrovia no Brasil apesar das tarifas de Trump'])
check('Chinese money during the US quarrel still counts', p['lean'] == 'support', (p['level'], p['lean']))

print("BRAZIL'S ANSWER IS ABOUT TRADE, AND A YEAR-END LIST IS NOT NEWS")
from wha_rhetoric_engine import fold as efold
sorts = lambda x: BR.tracker.classify(efold(x))
fires = lambda x: [f[1] for f in BR.tracker.tripwires(efold(x))]
check('the plot is not an answer to the tariffs', 'brazil_state' not in sorts("Brazil police foil group alleged to be plotting violence before Lula's inauguration"))
check('Lula on tariffs is', 'brazil_state' in sorts('Lula diz que Brasil vai responder às tarifas dos EUA') and 'brazil_state' in sorts('Gecex estuda reciprocidade contra sobretaxa'))
check('a "most read in June" list does not fire', fires('Mais lida de junho: EUA descartam ação militar após classificarem PCC e CV como terroristas') == [], fires('Mais lida de junho: EUA descartam ação militar após classificarem PCC e CV como terroristas'))
check('the label itself still fires', 'terror_label' in fires('EUA classificam PCC e Comando Vermelho como organizações terroristas estrangeiras'))

print('EARTHQUAKES IN BRAZIL, NOT IN THE ANDES')
import wha_hazard_watch as HW
q = [{'place': x} for x in ('54 km NNE of Tarauac\u00e1, Brazil', 'Peru-Brazil border region', '81 km NW of San Antonio de los Cobres, Argentina', '27 km S of Pucallpa, Peru', '20 km W of Potos\u00ed, Bolivia')]
check('two of five are in Brazil', [e['place'] for e in HW.in_place(q, HW.COUNTRIES['brazil']['place_names'])] == [q[0]['place'], q[1]['place']])
check('other countries keep their box', HW.in_place(q, HW.COUNTRIES['bolivia'].get('place_names')) == q)
feed = '<item><title>Flood in Peru</title><description>Amazonas region, Peru</description><gdacs:country>Peru</gdacs:country></item><item><title>Flood in Brazil</title><gdacs:country>Brazil</gdacs:country></item>'
check('an alert for Peru is not an alert for Brazil', [g['title'] for g in HW.parse_gdacs(feed, HW.COUNTRIES['brazil']['aliases'])] == ['Flood in Brazil'])

print('PAGE TEXT')
c = BR.CONFIG
txt = json.dumps({k: c[k] for k in ('meanings', 'red_lines', 'green_lines', 'so_what_rules', 'standing_so_what', 'ripples')}, ensure_ascii=False)
check('no unknown trigger, actor or meaning',
      {t for l in c['red_lines'] + c['green_lines'] + c['so_what_rules'] for t in l['tripwires']} <= set(c['tripwire_plain'])
      and {t[0] for a in c['actors'].values() for t in a['tripwires']} == set(c['tripwire_plain']) == set(c['tripwire_meaning'])
      and set(c['tripwire_meaning'].values()) <= set(c['meanings']) and set(c['ripples']) == set(c['actors'])
      and {a for v in c['vectors'].values() for a in v['actors']} == set(c['actors']))
check('no double dash', ' -- ' not in txt.replace('"--"', ''))

print('%d failed' % bad if bad else 'ALL PASS')
sys.exit(1 if bad else 0)
