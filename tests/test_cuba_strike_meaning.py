"""What a US strike on Cuba means: it follows the answers, keeps words and acts apart, and fades."""
import contextlib, io, os, sys, threading
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
threading.Thread.start = lambda self: None
with contextlib.redirect_stdout(io.StringIO()):
    import rhetoric_tracker_cuba as C
import cuba_strike_meaning as M
import cuba_us_acts
from cuba_signal_interpreter import build_so_what, check_red_lines

NOW = datetime.now(timezone.utc)
store, fails = {}, []
C._redis_get = lambda k: store.get(k)
C._redis_set = lambda k, v, ttl=None: store.update({k: v}) or True


def check(name, ok, got=''):
    print('   [%s] %s %s' % ('PASS' if ok else 'FAIL', name, '' if ok else got))
    if not ok:
        fails.append(name)


def item(title, outlet, hours=5, **k):
    return dict({'title': '%s - %s' % (title, outlet), 'outlet': outlet, 'source': {'name': outlet}, 'url': title + outlet,
                 'publishedAt': (NOW - timedelta(hours=hours)).isoformat(), 'language': 'en'}, **k)


def strike(hours=10):
    return [item('US strikes Cuba, hits Havana port', 'Reuters', hours), item('US launches strikes on Cuba, Trump says', 'BBC', hours)]


def read(*extra, hours=10, keep=False):
    if not keep:
        store.clear()
    pool = strike(hours) + list(extra)
    return C._strike_meaning(C._us_forces_near_cuba(pool), pool, C._big_events(pool))


def who(m, pid):
    return next(p for p in m['partners'] if p['id'] == pid)


RU = [item('Russia condemns US strike on Cuba', 'AP'), item('Kremlin condemns US attack on Cuba as aggression', 'CNN')]
print('Words')
m = read()
check('no reaction found: the line says so, and does not call Moscow calm', 'found no Russian reaction to the US strike so far. That does not show that Moscow is calm' in who(m, 'russia')['line'] and not who(m, 'russia')['means'], who(m, 'russia'))
check('and it is too early to judge', 'too early' in m['judgment'])
m = read(*RU)
check('two outlets on Moscow: words, and a judgment that says so', who(m, 'russia')['means'].startswith('We judge') and 'No Russian military move in Cuba is confirmed.' == who(m, 'russia')['did'], who(m, 'russia'))
check('the title says words, not forces', 'words, not forces' in m['title'], m['title'])
check('China: nothing found yet', 'found no Chinese reaction' in who(m, 'china')['said'])
m = read(RU[0])
check('one outlet is named as one outlet, with no judgment', 'on one outlet only' in who(m, 'russia')['said'] and not who(m, 'russia')['means'], who(m, 'russia'))
m = read(item('Russia condemns US threats against Cuba', 'AP', 60), item('Kremlin condemns US plans to attack Cuba', 'CNN', 60))
check('words from before the strike are not an answer to it', who(m, 'russia')['status'] == 'not_seen', who(m, 'russia'))
m = read(item('Russia promises oil shipment to Cuba after US strike', 'AP'), item('Moscow to send oil to Cuba after US attack', 'CNN'))
check('a promise of oil changes the text', who(m, 'russia')['level'] == 4 and 'hold out' in who(m, 'russia')['means'], who(m, 'russia'))
m = read(item('Russia warns of a military response after US strike on Cuba', 'AP'), item('Kremlin warns US of military response over Cuba strike', 'CNN'))
check('a warning of a military answer is still words', who(m, 'russia')['level'] == 5 and not who(m, 'russia')['acted'] and 'warns of a military answer' in m['title'], m['title'])

print('Acts')
m = read(*RU, item('Russian troops land in Cuba', 'AP'), item('Tropas rusas llegan a La Habana', 'El Pais'))
check('a confirmed move changes the title, the world line and the judgment',
      who(m, 'russia')['acted'] and 'military move' in m['title'] and 'an act, not words' in m['world'] and 'grown past' in m['judgment'], m)
m = read(*RU, item('Russian troops land in Cuba', 'AP'))
check('one outlet on a move is not a move', not who(m, 'russia')['acted'] and 'One outlet reports' in who(m, 'russia')['did'], who(m, 'russia'))
print('Deaths and injuries')
NONE = 'In Cuba, no two outlets have reported deaths from the US strike so far.'
check('nothing found: the scan says so, and never that nobody died', read()['local'].startswith(NONE), read()['local'])
F = lambda t: C._fold(t)
DEAD = """US strikes Havana port, killing two
Death toll rises to 6 after US strike on Havana
Six dead in Havana after US attack, Cuba says
Cuba eleva a seis los muertos por el ataque de EEUU
Cuba denuncia cuatro muertos por bombardeo de EEUU contra La Habana
US strike on Cuba kills 12
At least three port workers killed in US attack on Havana
Airstrikes on Havana leave five dead
Iran says US strike on Cuba killed six civilians
Doce muertos en La Habana por el ataque de Estados Unidos
Al menos dos fallecidos tras el bombardeo estadounidense en Cuba
Ataque dos EUA a Cuba deixa quatro mortos
При ударе США по Кубе погибли шесть человек
美国空袭古巴造成6人死亡"""
NOT_DEAD = """US strikes Cuba, no deaths reported
US strikes Cuba; unclear if anyone killed
No one killed in US strike on Havana, Cuba says
Cuba denies deaths in US strike
Ataque de EEUU a La Habana: sin muertos ni heridos
EEUU ataca Cuba: no hay víctimas mortales, dice La Habana
美国空袭古巴 无人死亡
32 Cubans killed in US strike on Venezuela
32 Cuban officers killed in January raid; US now strikes Havana
Families of Cubans killed in Caracas watch US strike on Havana
US strike in Iran kills 5, Cuba condemns
US strike on boat off Cuba kills three
US strike on Cuba could kill thousands, UN warns
Fears of deaths after US strike on Havana
US strikes Havana in the dead of night
US strike on Cuba kills hopes of talks
"Patria o muerte": Cuba responde al ataque de EEUU
US attack on Cuba in 1961 killed hundreds
Two dead in Havana building collapse"""
for t in DEAD.split('\n'):
    check('deaths: ' + t, M.harm([('a', F(t))])['dead'] == {'a'}, M.harm([('a', F(t))]))
for t in NOT_DEAD.split('\n'):
    check('no deaths: ' + t, not M.harm([('a', F(t))])['dead'], M.harm([('a', F(t))]))
HURT = """One injured in US strike on Havana, Cuba says
Cuba reporta un herido por el ataque de EEUU
US strikes Havana: no deaths, one wounded
Several hurt in US attack on Havana port"""
NOT_HURT = """No injuries reported after US strike on Cuba
Ataque de EEUU a Cuba, sin heridos
US strike on Cuba may hurt US-Russia ties
US strike on Cuba: what we know about casualties
US strikes Cuba"""
for t in HURT.split('\n'):
    check('injured: ' + t, M.harm([('a', F(t))])['hurt'] == {'a'}, M.harm([('a', F(t))]))
for t in NOT_HURT.split('\n'):
    check('not injured: ' + t, not M.harm([('a', F(t))])['hurt'], M.harm([('a', F(t))]))

# A denial can put the "no" before the word or after it.
for t in ("Trump says strike on Cuba killed no one", "US strike on Havana killed nobody, Pentagon says", "Pentagon: US strike in Cuba kills none",
          "US strike on Cuba didn't kill anybody, Trump says", "US airstrike on Havana port killed zero people, officials say", "US strike on Cuba: deaths: none, says Pentagon",
          "Trump: el ataque de EEUU en Cuba no dejó muertos", "El ataque de EE.UU. en La Habana dejó cero muertos", "EEUU ataca Cuba sin que haya muertos",
          "Ataque de EEUU en Cuba no mató a nadie, dice Trump", "Trump dice que el ataque en Cuba mató a cero personas", "Nadie murió en el ataque de EEUU a La Habana",
          "Ataque dos EUA em Cuba não deixou mortos", "Удар США по Кубе: никто не погиб"):
    h = M.harm([('a', F(t))])
    check('a denial of deaths: ' + t, not h['dead'] and h['none'] == {'a'}, h)
for t in ("US strike on Cuba injured no one, Pentagon says", "US strike in Havana wounded nobody", "US strike on Cuba hurt no one, Trump says",
          "El ataque de EEUU en Cuba no dejó heridos", "Ataque de EEUU a La Habana dejó cero heridos", "EEUU ataca Cuba sin que haya heridos",
          "Ataque de EEUU en Cuba no hirió a nadie", "US strike on Cuba didn't injure anyone"):
    h = M.harm([('a', F(t))])
    check('a denial of injuries: ' + t, not h['hurt'], h)
for t, dead, hurt in (("Six dead in US strike on Cuba; Trump says it killed no one", True, False), ("US strike on Cuba killed no one but injured two workers", False, True),
                      ("US strike kills six in Havana, no injured found", True, False), ("Ataque de EEUU en Cuba no dejó muertos, pero sí tres heridos", False, True),
                      ("No warning before US strike killed six in Havana", True, False), ("Sin aviso: ataque de EEUU mata a seis en La Habana", True, False),
                      ("Unclear how many killed in US strike on Cuba", False, False), ("Did US strike on Cuba kill anyone?", False, False)):
    h = M.harm([('a', F(t))])
    check('both kinds: ' + t, bool(h['dead']) == dead and bool(h['hurt']) == hurt, h)
check('two denials never read as deaths', 'report deaths' not in M.harm_words(M.harm([('a', F('Trump says strike on Cuba killed no one')), ('b', F('US strike on Havana killed nobody, Pentagon says'))])))
check('an unclear toll is not a report of none', not M.harm([('a', F('Unclear how many killed in US strike on Cuba'))])['none'])
m = read(item('Six dead in Havana after US attack, Cuba says', 'AP'), item('Cuba eleva a seis los muertos por el ataque de EEUU', 'El Pais'))
check('two outlets on deaths, in words that are not a strike headline', m['local'].startswith('In Cuba, two or more outlets report deaths from the US strike.'), m['local'])
m = read(item('Six dead in Havana after US attack, Cuba says', 'AP'))
check('one outlet is named as one outlet', m['local'].startswith('In Cuba, one outlet reports deaths from the US strike, and no second outlet confirms them yet.'), m['local'])
m = read(item('Six dead in Havana after US attack', 'AP'), item('Seis muertos en La Habana por el ataque de EEUU', 'Prensa Latina'))
check("Cuba's state media is not the second outlet", m['local'].startswith('In Cuba, one outlet reports deaths'), m['local'])
m = read(item('Six dead in Havana after US attack', 'AP'), item('Six dead in Havana after US attack', 'ClashReport', feed_type='telegram'))
check('a social post is not the second outlet', m['local'].startswith('In Cuba, one outlet reports deaths'), m['local'])
m = read(item('Death toll rises to 6 after US strike on Havana', 'AP', 60), item('Cuba eleva a seis los muertos por el ataque de EEUU', 'El Pais', 60))
check('from before the strike: not this strike', m['local'].startswith(NONE), m['local'])
m = read(item('One injured in US strike on Havana, Cuba says', 'AP'), item('Cuba reporta un herido por el ataque de EEUU', 'El Pais'))
check('injuries are said, and deaths are not', m['local'].startswith(NONE[:-1] + ', but two or more report injured people.'), m['local'])
m = read(item('US strike on Cuba kills 12', 'AP'), item('Death toll rises to 12 after US strike on Havana', 'CNN'),
         item('No deaths in US strike on Havana', 'ABC'), item('US strikes Cuba, no deaths reported', 'NBC'))
check('reports that differ are both shown', 'report deaths from the US strike. Other outlets say that the strike killed nobody.' in m['local'], m['local'])
check('no level moves with it', C._us_forces_near_cuba(strike())['level'] == 4)

print('Every sentence stands alone')
import re
# The text of Dec 28, 9:08 AM. A reader could not tell what the deaths came from, or what "answered" meant.
BAD = ('In Cuba: This scan found no report of deaths on two outlets. In the region: Mexico and Brazil oppose the strike. '
       'In the world: Russia, China and Iran answered.')
OWN = re.compile(r"\bscan\b|\bunread\b|\bcycle\b|\banswered\b|(?:^|[.] )In [^,.:]+: ")
check('the rule catches the bad example', len(OWN.findall(BAD)) >= 4, OWN.findall(BAD))
CN = [item('China condemns US strike on Cuba', 'AP'), item('China strongly condemns US attack on Cuba', 'CNN')]
IR = [item('Iran warns of military response after US strike on Cuba', 'AP'), item('Tehran warns US of military response over Cuba strike', 'CNN')]
MX = [item('Mexican government rejects US strike on Cuba', 'AP'), item('Sheinbaum opposes US attack on Cuba', 'CNN')]
BR = [item('Brazilian government condemns US strike on Cuba', 'AP'), item('Lula condemns US attack on Cuba', 'CNN')]
BACK = [item('Russia voices solidarity with Cuba after US strike', 'AP'), item('Kremlin expresses solidarity with Cuba after US attack', 'CNN')]
for name, extra in (('none', []), ('all', RU + CN + IR + MX + BR), ('one', [RU[0]]), ('move', RU + [item('Russian troops land in Cuba', 'AP'), item('Tropas rusas llegan a La Habana', 'El Pais')])):
    m = read(*extra)
    text = ' '.join([m['title'], m['ripple'], m['judgment']] + [p['line'] for p in m['partners']] + m['effects'])
    check('no words about our own work: ' + name, not OWN.search(text), OWN.findall(text))
    check('each part that a page can show alone names the US strike or Cuba: ' + name, all('US strike' in x or 'Cuba' in x for x in (m['local'], m['region'], m['world'])), m)
    check('the full name of the event stands once in the paragraph: ' + name, (C._level_act(C._us_forces_near_cuba(strike()), {}, m)['say']).count('US strike on Cuba') == 1 and m['ripple'].count('US strike') == 1, m['ripple'])
ALL = RU + CN + IR + MX + BR
IR2 = [item('Iran condemns US strike on Cuba', 'AP'), item('Tehran condemns US attack on Cuba', 'CNN')]
HURT2 = [item('One injured in US strike on Havana, Cuba says', 'AP'), item('Cuba reporta un herido por el ataque de EEUU', 'El Pais')]
check('the news after the strike, as on December 28: two plain sentences', read(*(RU + CN + IR2 + MX + BR + HURT2))['effects'] == [
      'No two outlets have reported deaths from the US strike so far, but two or more report injured people.',
      'Brazil, Russia, China and Iran condemn the strike, and Mexico opposes it.'], read(*(RU + CN + IR2 + MX + BR + HURT2))['effects'])
check('a warning of a military answer comes first', read(*ALL)['effects'][1] ==
      'Iran warns of a military answer to the strike, and Brazil, Russia and China condemn it. Mexico opposes the strike.', read(*ALL)['effects'])
check('nobody spoke: the text says so', read()['effects'][1:] == ['No reaction from Russia, China or Iran is confirmed yet.'], read()['effects'])
m = read(*ALL)
check('on the Cuba page, the world', m['world'].startswith('In the world, Iran warns of a military answer to the US strike, and Russia and China condemn it. These are words'), m['world'])
check('two neighbors, two kinds of reaction', m['region'].startswith('In the region, Mexico opposes the US strike, and Brazil condemns it. No mass departure'), m['region'])
check('support is not called a condemnation', 'Russia backs Cuba after the US strike' in read(*BACK)['world'], read(*BACK)['world'])
m = read(item('Brazilian government stops short: does not condemn US strike on Cuba', 'AP'), item('Lula does not condemn US attack on Cuba', 'CNN'))
check('"does not condemn" is not a condemnation', 'Brazil speaks against' in m['region'] or 'Brazil' not in m['region'], m['region'])
check('and never reads as one', 'Brazil condemns' not in m['region'], m['region'])
act = C._level_act(C._us_forces_near_cuba(strike()), {}, read(*RU))
check('the regional text gets the news after the strike on its own', act['effects'] == read(*RU)['effects'] and act['say'].startswith('Two or more outlets report a US strike on Cuba. In Cuba, no two outlets'), act)

print('It fades')
m = read(item('US strikes Cuba', 'Odd Paper', 120))
check('one misread headline from days before does not set the date', m['age_days'] == 0 and m['phase'] == 'lead', m['first_reported'])
m = read(*RU)
first = m['first_reported']
check('new: it leads', m['phase'] == 'lead')
sw = build_so_what({'actors': {}, 'us_pressure': 4, 'civilian_pressure_level': 3}, [], [], struck=True)
check('new: the card opens on the strike', M.into_so_what(sw, m)['scenario'] == m['title'])
store[M.FIRST_KEY] = (NOW - timedelta(days=5)).isoformat()
m = read(*RU, keep=True)
check('five days: still the title, with the usual picture back', m['phase'] == 'week' and sw['situation'] in M.into_so_what(sw, m)['situation'])
store[M.FIRST_KEY] = (NOW - timedelta(days=9)).isoformat()
m = read(*RU, keep=True)
out = M.into_so_what(sw, m)
check('nine days: one sentence at the end, the usual card on top', m['phase'] == 'past' and out['scenario'] == sw['scenario'] and out['situation'].startswith(sw['situation']))
store[M.FIRST_KEY] = (NOW - timedelta(days=5)).isoformat()
m = read(item('US launches second strike on Cuba', 'AP'), item('Estados Unidos lanza otro ataque contra Cuba', 'El Pais'), keep=True)
check('a second strike starts the clock again', m['phase'] == 'lead' and m['age_days'] == 0, m['age_days'])
store.clear()
check('no strike, no text', C._strike_meaning(C._us_forces_near_cuba(RU), RU, {}) is None)
check('and the card stays as it is', M.into_so_what(sw, None) is sw)

print('The red line and the level count the same outlets')
f = C._us_forces_near_cuba(strike())
rl = [r for r in check_red_lines([], {}, struck=True, strike_outlets=f['outlets']) if r['id'] == 'us_direct_military_action']
check('crossed once, with the outlets of the level', len(rl) == 1 and rl[0]['status'] == 'BREACHED' and rl[0]['outlets'] == f['outlets'], rl)
check('no strike: not crossed', not any(r['status'] == 'BREACHED' for r in check_red_lines([], {}, struck=False, strike_outlets=[])))

print('Headlines')
STRIKE = """U.S. 'precision strike' on Havana port destroys drone site
US airstrike on Cuba's main port leaves warehouses in ruins
US strike on Havana harbor destroys warehouses
US military strike in Cuba kills two
US hits drone warehouses in Havana
US hits military facility in Port of Havana
US hits Havana port with precision missiles
US strikes Cuba, Venezuela condemns attack
US strikes Cuba; Iran and Russia protest"""
NOT = """US hits Venezuela port facility; Cuba condemns it
US hits targets in Venezuela, Cuba protests
US strikes Venezuela, Cuba condemns attack
US strikes hit Caracas; Cuba mourns officers
US launches strikes on Iran as Cuba protests
32 Cubans killed in US strike on Venezuela
US strike on Venezuela kills Cuban officers
US hits sites in Iran; Havana calls it aggression
US strikes boat near Cuba
US strikes in the Caribbean alarm Cuba"""
for t in STRIKE.split('\n'):
    check(t, cuba_us_acts.attack(C._fold(t), C.is_hedged) == 'strike')
for t in NOT.split('\n'):
    check('no strike on Cuba: ' + t, not cuba_us_acts.attack(C._fold(t), C.is_hedged))
print('ALL PASS' if not fails else '%d FAILED' % len(fails))
sys.exit(1 if fails else 0)
