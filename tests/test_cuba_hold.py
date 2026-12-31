"""Run: python tests/test_cuba_hold.py. No network. Cuba's leaders, the L5 events and the clock of L4 (cuba_hold.py).
The headlines that expect "-" are real ones from December 2026 and near misses. The others are made up:
none of these events has happened."""
import contextlib
import io
import os
import sys
import threading
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
threading.Thread.start = lambda self: None
with contextlib.redirect_stdout(io.StringIO()):
    import rhetoric_tracker_cuba as C
import cuba_hold as H
import cuba_l4_acts as E

bad = count = 0


def check(name, ok, got=''):
    global bad, count
    bad += not ok
    count += 1
    print('   [%s] %s %s' % ('PASS' if ok else 'FAIL', name, '' if ok else got))


print('One headline: what it reports')
for line in '''\
-|Raúl Castro reportedly asks his family to kill him if US invades Cuba
-|Raúl Castro Told Family to Kill Him Rather Than Let U.S. Forces Capture Him Alive, Report Says
-|Raúl Castro habría pedido a su familia que lo mate si EU intenta capturarlo, dice The Telegraph
-|Raúl Castro pide a su familia que lo maten antes de ser capturado por EE.UU.
-|¿Raúl Castro murió? Esto se sabe sobre los rumores de las últimas horas
-|Report: Raúl Castro Is on His Deathbed
-|La ausencia de Raúl Castro marca la movilización del régimen tras la intervención de EE.UU. en Cuba
-|El dictador Raúl Castro habría participado por videoconferencia en la Asamblea Nacional de Cuba
-|Sin Raúl Castro, comienza la guerra interna por el control de Cuba
-|Rubio spoke with Raúl Castro's grandson after U.S. strikes, sources say
-|Trump eyes new leaders for Cuba after strike
-|Estos son los nueve nombres que circulan como candidatos para una posible transición en Cuba
-|Cuban leaders vow no surrender after US bombing
-|US intel assesses Cuban regime remains deeply entrenched despite a year of Trump pressure
-|Mexico would consider refuge for Cuban officials, sources say
-|How Trump could topple Cuban regime
-|Cuba: Diez años de la muerte de Fidel, Raúl Castro ausente
-|Alina Fernández, la hija de Fidel Castro: cómo huyó de Cuba y su crítica al régimen desde el exilio en Miami
died:raul|Raul Castro dies at 95, Cuban state television announces
died:raul|Muere Raúl Castro a los 95 años, anuncia la televisión cubana
died:raul|Former Cuban president Raúl Castro has died, Havana says
died:raul|Raúl Castro dead at 95
died:raul|Falleció el general de ejército Raúl Castro, informa Granma
died:raul|Cuba announces nine days of mourning after death of Raúl Castro
died:raul taken:raul|Raúl Castro killed as US troops raid Havana compound
died:raul taken:raul|Raúl Castro killed in US raid, Trump says
claim:raul died:raul|Cuba says US forces killed Raúl Castro
claim:raul died:raul|Cuba acusa a Estados Unidos de matar a Raúl Castro
taken:raul|US forces capture Raúl Castro in Havana
taken:raul|Raúl Castro capturado por fuerzas de Estados Unidos
taken:president|Díaz-Canel captured by US forces and flown to Florida
resigned:president|Díaz-Canel resigns as Cuban president
resigned:president|Renuncia Díaz-Canel a la presidencia de Cuba
resigned:president|Cuba's president Díaz-Canel flees to Mexico
resigned:president|Raúl Castro and Díaz-Canel leave Cuba for exile in Turkey
fallen|Cuban generals take power in Havana
army|Cuban army units refuse orders in Santiago de Cuba
army|Rival Cuban army units exchange fire in Havana
-|Cuban defense minister López Miera killed in US strike
successor|Pérez-Oliva Fraga named president of Cuba
successor|Asamblea Nacional elige a Óscar Pérez-Oliva presidente de Cuba
-|Cuba declares state of war
died:raul|Raúl Castro, brother of Fidel and former Cuban leader, dies at 95
died:raul|Raúl Castro, Cuba's last revolutionary leader, is dead at 95
died:raul|Muere a los 95 años el exlíder cubano Raúl Castro
died:raul|Ha muerto Raúl Castro
died:raul|World leaders react to death of Raúl Castro
died:raul taken:raul|US commandos kill Raúl Castro in Havana raid, Pentagon says
taken:raul|Trump: US has captured Raúl Castro
taken:raul|Raúl Castro in US custody, White House says
taken:raul|EE.UU. captura a Raúl Castro en La Habana
taken:president|Estados Unidos captura al presidente cubano Miguel Díaz-Canel
died:president taken:president|Díaz-Canel muere en un ataque de Estados Unidos
died:president taken:president|US airstrike kills Cuban president Díaz-Canel
claim:raul died:raul|Havana accuses Washington of assassinating Raúl Castro in US strike
army|Unidades del ejército cubano se niegan a obedecer órdenes en Holguín
army|Cuban soldiers refuse to fire on protesters in Havana
army|Cuban army splits as garrisons in Santiago mutiny
fallen|Cuban government falls as army takes power
fallen|Cae el gobierno cubano
fallen|Cuban regime collapses
fallen|Militares toman el poder en Cuba
ground|US troops hold Havana airport as fighting enters third day
ground|US Marines battle Cuban forces in Havana
ground|US troops remain in Cuba two days after landing
ground|Tropas de EE.UU. siguen en La Habana
left|US troops leave Cuba after raid
fires|Cuba fires missiles at US warship off Havana
dead fires|Cuban missile kills 12 US sailors on destroyer
dead fires|Five Marines killed in Cuban attack on Guantanamo Bay
dead fires|Cuban drones hit Key West, killing three people
both|US and Cuban forces exchange fire near Guantanamo
deal|US and Cuba sign ceasefire agreement in Mexico City
deal|Estados Unidos y Cuba anuncian un acuerdo de alto el fuego
successor|Cuba's National Assembly elects Óscar Pérez-Oliva president
-|Raúl Castro's brother-in-law dies in Miami
-|Muere sobrina de Raúl Castro
-|Fidel Castro dies at 90, brother Raúl Castro announces
-|What would happen in Cuba if Raúl Castro dies
-|After Raúl Castro: who will rule Cuba?
-|Cuba prepares for the death of Raúl Castro
-|US arrest warrant for Raúl Castro issued in Florida
-|US indicts Raúl Castro over 1996 shootdown that killed four
-|US captures Maduro; Raúl Castro condemns raid
-|Díaz-Canel says Cubans killed in US strike
-|Raúl Castro absent as Díaz-Canel leads rally after US strike
-|Trump takes aim at Raúl Castro after strike
-|US takes on Díaz-Canel at UN Security Council
-|Cuban soldiers killed in Venezuela raid buried in Havana
-|Cuban troops refuse to fight in Ukraine
-|Cuban government falls short on fuel promises
-|Cuban leadership falls silent after strike
-|Cuba's power grid collapses again
-|Government building collapses in Havana, killing three
-|US troops hold drills at Guantanamo Bay
-|US Marines patrol waters off Cuba
-|US forces hold position near Cuba
-|Cuba could hit US bases with drones, intelligence says
-|Cuba downs American narrative on drones
-|Cuba hits US with new visa rules
-|Cuba hits back at US over strike
-|Cuban drones pose threat to Florida, officials claim
-|One dead in US strike on Cuba, Florida exiles celebrate
-|Cuban Americans killed in Florida crash
-|Man dies in Miami as Cuban exiles celebrate strike
-|US, Cuba agree to talks on migration deal
-|US and Cuba reach agreement to resume deportation flights
-|Díaz-Canel leaves Cuba for UN summit in New York
-|Cuban president leaves the country for state visit to China
-|Raúl Castro's death would not topple regime, analysts say
-|Cuban army takes control of fuel distribution
-|Military takes over Cuba's hospitals during blackout
-|Cuban military takes control of ports
-|Díaz-Canel detained dissidents, rights group says
-|Fallece general cubano que combatió junto a Raúl Castro
-|Muere el general Ulises Rosales, compañero de Raúl Castro
-|Cuban opposition calls on army to refuse orders
-|Cuban exile leader named president of Cuban American foundation
-|US strike on Havana shipyard kills none; one hurt
-|Cuban police clash with protesters in Havana
-|Cuban jets fired up for drill near Guantanamo
-|Cuba's president Díaz-Canel died inside politically
-|Trump says US will take Cuba's president like Maduro
-|Cuba arrests man over fake Raúl Castro death posts
died:president taken:president|Cuban president Díaz-Canel killed in US airstrike on Havana, state TV says
died:raul|Raúl Castro, 95, former Cuban president, dies in Havana
died:raul|Cuba's Raúl Castro dies aged 95
died:raul|Obituary: Raúl Castro, who ruled Cuba after Fidel, dies at 95
died:raul|Cuba's former leader Raul Castro dead at 95, state media reports
died:raul|Raúl Castro, Fidel's brother and Cuba's former president, has died
died:raul|Raúl Castro muere durante el desembarco de tropas estadounidenses
died:raul|Raúl Castro dies during US landing in Cuba
died:raul taken:raul|Fuerzas de EE.UU. matan a Raúl Castro en La Habana
claim:raul died:raul|Cuba: Raúl Castro was assassinated by the US
taken:president|US special forces seize Díaz-Canel in Havana operation
fallen|Army takes power in Cuba after Díaz-Canel ouster
fallen|Díaz-Canel ousted by generals in Havana
fallen|Golpe de Estado en Cuba: militares derrocan a Díaz-Canel
army|Cuban navy officers defy orders to fire on US ships
fires|Cuba shoots down US drone over Matanzas
fires|Cuba derriba un avión de EE.UU.
dead fires|US warship hit by Cuban missile, 8 sailors dead
ground|Second day of US ground war in Cuba as troops push toward Havana
ground|US troops fight on in Cuba, day three of invasion
-|Hugo Chávez ally Raúl Castro condemns US raid
-|Trump kills deal with Cuba's president
-|US arrests Cuban president's nephew in Miami
-|EE.UU. arresta a exfuncionario cubano ligado a Raúl Castro
-|EE.UU. ataca Cuba; Raúl Castro no aparece
-|US forces hit Havana as Raúl Castro's whereabouts unknown
-|Raúl Castro's death in 1959 crash rumor resurfaces
-|Did the US kill Raúl Castro?
-|Raúl Castro appears in uniform after US strike
-|US strike on Havana kills one; Raúl Castro vows to fight
-|US Marines killed in Osprey crash off Cuba
-|Cuba says it shot down US claims
-|Cuban missile crisis: how 1 US pilot died
-|Cuba fires official over fuel theft at Guantánamo province depot
-|Cuba fires economy minister
-|Fire at US embassy in Cuba
-|Cuban drone attack on US base is possible, Pentagon warns
-|US deaths rise in Florida storm; Cuban families cut off
-|Security Council holds emergency meeting on Cuba strike
-|Airlines suspend flights to Cuba after strike
-|Florida on high alert for Cuba after strike
-|Mexico mourns victims in Cuba, condemns US strike
-|Funeral held for worker killed in US strike in Havana; Díaz-Canel attends
-|Cuba's government says strike killed no one
-|Venezuelan troops still in Cuba
-|Bolton: US should capture Raúl Castro
-|Rubio: Díaz-Canel is finished
-|New York mayor takes swipe at Díaz-Canel
-|US charges man with trying to assassinate Trump; Díaz-Canel comments
-|Cuba y Estados Unidos anuncian acuerdo sobre vuelos de deportación
-|Cuban soldiers clash with rival gangs in Haiti
died:president struck:president|Cuban president Diaz-Canel killed in strike on Havana
died:president struck:president|Díaz-Canel killed in an airstrike
died:raul struck:raul|Raúl Castro, 95, killed in airstrike on Havana
died:raul struck:raul|Raúl Castro dead after strike on Havana
died:president struck:president|Cuba's president dead after strike on Havana
died:president struck:president|Strike on Havana kills President Díaz-Canel
died:president struck:president|Díaz-Canel confirmed dead in Havana strike
died:raul struck:raul|Raúl Castro among dead in strike on Havana
died:raul struck:raul|Raúl Castro's death in Havana strike confirmed
died:president struck:president|Muere Díaz-Canel en un ataque a La Habana
died:raul struck:raul|Raúl Castro muere en un bombardeo en La Habana
died:raul struck:raul|Matan a Raúl Castro en un ataque en La Habana
died:raul struck:raul|Muerto Raúl Castro tras el ataque a La Habana
died:president struck:president|El presidente cubano, muerto tras el bombardeo de La Habana
died:president struck:president|Un ataque aéreo mata a Díaz-Canel en La Habana
struck:raul|Raúl Castro captured in raid on Havana
struck:president|Capturan a Díaz-Canel en una redada en La Habana
died:president|Díaz-Canel assassinated in Havana
died:president|Asesinan a Díaz-Canel
died:president|Cuba says Díaz-Canel killed in strike on Havana
died:president|Díaz-Canel killed in coup
died:raul|Raúl Castro killed in Israeli strike
died:raul|Raúl Castro dies at 95, three days after US strike
died:raul|Raúl Castro dies of natural causes days after strike on Havana
died:raul|Raúl Castro muere a los 95 años, días después del ataque
died:raul|Muere Raúl Castro de un ataque al corazón
died:raul|Raúl Castro dies as strikes hit Havana
-|Díaz-Canel mourns 12 killed in strike on Havana
-|Díaz-Canel: 12 killed in strike on Havana
-|Raúl Castro's grandson killed in strike on Havana
-|Nieto de Raúl Castro muere en un ataque a La Habana
-|Strike kills Raúl Castro aide
-|Díaz-Canel aide killed in strike on Havana
-|Strike on Havana killed 12, Díaz-Canel says
-|Díaz-Canel killed talks after strike on Havana
-|Díaz-Canel survives strike on Havana
-|Raúl Castro calls for unity after deadly strike on Havana
-|Was Díaz-Canel killed in the strike?'''.splitlines():
    want, t = line.split('|', 1)
    got = ' '.join(sorted(':'.join(x).rstrip(':') for x in H.read(C._fold(t), C.is_hedged))) or '-'
    check(t[:110], got == want, got)

print('Headlines from the live scan and from a news search, December 31, 2026: none is an event for these rules')
for t in '''\
China exige a EEUU detener las amenazas militares contra Cuba tras las advertencias de Trump
Cuba, una pieza sensible del avance de China en América Latina: qué dice el nuevo informe del Pentágono
Intervención de EE.UU. en Cuba: la UE y la ONU piden no escalar la situación, China y Rusia condenan el ataque
Ataque de EE. UU. contra Cuba: Rusia y China condenan la ofensiva y dividen posturas en América Latina y Europa
Tanto Rusia como China muestran su apoyo al gobierno de Cuba
'El Cangrejo', nieto de Raúl Castro e insólito interlocutor de Marco Rubio
Presidente cubano descarta arrodillarse 'ante el imperio' de EEUU
Díaz-Canel reaparece vestido de militar en un nuevo mensaje tras el ataque de EEUU a Cuba
Miguel Díaz-Canel insistió en que su régimen no se rendirá ante EEUU y criticó a Argentina y Colombia por no apoyar a Cuba
'Instigación a delinquir': la acusación contra Cuesta Morúa tras 57 horas preso
Cuba libera al opositor Manuel Cuesta Morúa, pero lo mantiene bajo arresto domiciliario
Liberan a Manuel Cuesta Morúa tras 57 horas en un calabozo, pero queda bajo arresto domiciliario
Rusia, China e Irán advierten a Estados Unidos por consecuencias de ataque militar contra Cuba
Putin aborda ataque militar de Estados Unidos a Cuba en una llamada con Trump
Los aviones cisterna de EE UU siguen dando vueltas frente a la costa oriental de Cuba
Estados Unidos ataca objetivos militares en Cuba
Two cruise ships change course after US strikes on Cuba
Trump says U.S. has launched strikes on Cuba after months of rising tensions
US launches military attack on Cuba, in what Trump calls ‘precision strikes’
Parques solares, deudas impagadas y espionaje: lo que China se juega en Cuba tras el ataque de EE.UU., según Reuters
Obuses Akatsiya, lanzacohetes múltiples, blindados y camiones Ural en el búnker que Cuba mostró a la TV rusa en 2023
«Una división de tanques bajo tierra», la frase de Raúl Castro en un túnel de Guantánamo en 2002
Trump Heard Iran Sent Drones to Cuba. US Intel Hasn’t Backed It Up
Choque en Naciones Unidas y Consejo de Seguridad por ataque de Estados Unidos a Cuba; Análisis
Protest outside US consulate amid demonstrations against US strike on Cuba
Following U.S. strikes in Havana, Hallandale Beach officials to hold rally supporting a 'Free Cuba'
Rubio spoke with Raúl Castro's grandson after US strikes
Marco Rubio Has Phone Call with Raúl Castro’s Influential Grandson to Strike Deal with Cuba: Reports
Florida readies pardon-proof Raúl Castro case if brought to US, probes DSA-Cuba ties
US contacts Raúl Castro's grandson for Cuba talks
Rubio kept secret backchannel to Castro family open after bombs fell on Havana shipyard
Cuban president refuses to surrender, says Havana is not a threat to US
Fidel Castro’s six-fingered grand-nephew nicknamed ‘The Crab’ negotiating with the US: report
Is Marco Rubio negotiating with Cuba’s ‘The Crab’? Who is Raúl Castro’s grandson?
FLORIDA TARGETS CASTRO: Florida Attorney General Ready To Prosecute Raul Castro On State Charges No Future President Can Pardon
CUBA ASSESSMENT: U.S. Intelligence Reportedly Sees Regime Surviving American Strikes
Who Holds Power in Cuba? The Figures to Watch After the U.S. Strike on Havana
Crece el temor a escasez y alza de combustibles en Cuba dos días después del ataque
Cuba vive una Navidad marcada por la escasez y la amenaza de invasión de EE.UU.'''.splitlines():
    got, u = H.read(C._fold(t), C.is_hedged), E.unlisted(C._fold(t), C.is_hedged)
    check(t[:110], not got and not (u and u[2]), (got, u))

print('A "Cuba strike" is not an attack by Cuba, and an attack by Cuba still is')
for line in '''\
-|Security Council holds emergency meeting on Cuba strike
-|Airlines suspend flights to Cuba after strike
-|Florida on high alert for Cuba after strike
-|UN convenes emergency session after US Cuba strike
-|World markets jump as Cuba strikes rattle Florida
-|Canada evacuates citizens from Cuba after strikes
-|Mexico holds emergency summit on Cuba attack
-|US mobilizes more ships after Cuba strikes
-|Cuba strikes defiant tone as UN holds emergency meeting
-|Cuba hits out at US as embassy closes
attack|Cuba shoots down US drone over Matanzas
attack|Cuba seizes US-flagged tanker, Coast Guard on high alert
attack|Cuban missiles hit US warship
attack|US closes airspace near Florida after Cuban jets shoot down American drone
attack|Cuba derriba un avión de EE.UU.; Consejo de Seguridad convoca reunión de emergencia
chief|Cuban defense minister López Miera killed in US strike
war|Cuba declares state of war; airlines suspend flights'''.splitlines():
    want, t = line.split('|', 1)
    u = E.unlisted(C._fold(t), C.is_hedged)
    check(t, (u[0] if u else '-') == want, u)

# ── The clock, day by day ──────────────────────────────────────────────
START = datetime(2026, 12, 28, 6, tzinfo=timezone.utc)
at = lambda d, h=0: START + timedelta(days=d, hours=h)


def play(news, until, first=None, step=12, saved=None):
    """news: [(day, outlet, headline)]. Two scans a day. Returns {day: state} at each day's second scan, and the events."""
    s, out, evs = saved, {}, {}
    for i in range(0, until * 24 + 1, step):
        now = START + timedelta(hours=i + 6)
        rows = []
        for d, o, t in news:
            when = at(d)
            if now - timedelta(days=8) <= when <= now:
                f = C._fold(t)
                rows.append((when, o, f, {'title': t, 'url': 'https://example.com'}, C.cuba_us_acts.attack(f, C.is_hedged)))
        ev, s = H.update(rows, s, now, first)
        out[i // 24], evs[i // 24] = dict(s), ev
    return out, evs


strike = [(0 + k / 24, o, t) for k, (o, t) in enumerate((('reuters', 'US strikes Cuba, hitting Havana shipyard'), ('ap', 'US launches airstrikes on Cuba'), ('bbc', 'US launches military attack on Cuba'),
                                                          ('cnn', 'US strikes Cuba'), ('efe', 'EEUU bombardea Cuba'), ('nyt', 'US bombs Havana')))]
trickle = [(d + .3, o, 'US strikes Cuba: what we know about the Havana shipyard' if d % 2 else 'US launches airstrikes on Cuba: the damage') for d in range(1, 60) for o in ('ap', 'efe')]
plain = [(d + .3, o, 'US struck Cuba on a Monday, and Havana still clears the port') for d in range(1, 60) for o in ('ap', 'efe', 'bbc')]

print('The clock counts from the day of the act')
for name, extra in (('no later story', []), ('two outlets write about the old strike every day', trickle), ('three outlets', plain)):
    s, _ = play(strike + extra, 45)
    check(name + ': L4 on day 29', s[29]['floor'] == 4, s[29]['floor'])
    check(name + ': L3 on day 31', s[31]['floor'] == 3, (s[31]['floor'], s[31]['until']))
    check(name + ': no new start on day 45', s[45]['floor'] == 3 and s[45]['act']['last'][:10] == '2026-12-28', s[45]['act'])
s, _ = play(strike, 3)
check('the page says the day', s[3]['line'] == 'L4 stays until January 27, 2027 if no new act follows.', s[3]['line'])
s, _ = play([(d, o, t) for d, o, t in trickle if d > 9], 12, first='2026-12-28T06:00:00+00:00')
check('a record made late uses the first day that the page already holds', s[12]['act']['last'][:10] == '2026-12-28', s[12]['act'])

print('A new act starts it again')
again = [(12.0, 'ap', 'US strikes Cuba again'), (12.1, 'bbc', 'Second US strike on Cuba hits Havana')]
s, _ = play(strike + trickle + again, 45)
check('"again" on two outlets', s[13]['act']['last'][:10] == '2027-01-09' and s[41]['floor'] == 4 and s[43]['floor'] == 3, (s[13]['act'], s[41]['floor'], s[43]['floor']))
s, _ = play(strike + trickle + again[:1], 45)
check('"again" on one outlet does not', s[31]['floor'] == 3, s[31]['act'])
s, _ = play(strike + trickle + [(d, o, 'US launches second strike on Cuba') for d in (12, 13, 14, 15, 16, 17, 18) for o in ('ap', 'bbc')], 48)
check('reports that repeat "second strike" for a week count once', s[20]['act']['last'][:10] == '2027-01-09', s[20]['act']['last'])
s, _ = play(strike + trickle + [(20 + k / 24, o, 'US strikes Cuba') for k, o in enumerate(('reuters', 'ap', 'bbc', 'cnn', 'nyt', 'efe'))], 25)
check('six outlets in one day, with no word "again"', s[21]['act']['last'][:10] == '2027-01-17', s[21]['act']['last'])
s, _ = play(strike + [(40.0, 'ap', 'US launches airstrikes on Cuba again'), (40.2, 'efe', 'EEUU bombardea Cuba de nuevo')], 41)
check('after the clock ended', s[41]['floor'] == 4 and not H.ended(s[41]), s[41])

s, _ = play(strike + trickle + [(20 + k / 24, o, 'Two cruise ships change course after US strikes on Cuba') for k, o in enumerate(('reuters', 'ap', 'bbc', 'cnn', 'nyt', 'efe'))], 25)
check('six outlets on what came after the old strike', s[21]['act']['last'][:10] == '2026-12-28', s[21]['act']['last'])

print('A deal shortens it')
deal = [(5.0, 'ap', 'US and Cuba sign ceasefire agreement in Mexico City'), (5.1, 'efe', 'Cuba y Estados Unidos firman un acuerdo de alto el fuego')]
s, _ = play(strike + deal, 20)
check('L4 on day 11, L3 on day 13', s[11]['floor'] == 4 and s[13]['floor'] == 3, (s[11]['until'], s[13]['floor']))
s, _ = play(strike + deal[:1], 20)
check('one outlet is not enough', s[13]['floor'] == 4, s[13]['until'])
s, _ = play(strike + deal + [(8.0, 'ap', 'US strikes Cuba again'), (8.1, 'bbc', 'Second US strike on Cuba hits Havana')], 30)
check('a strike after the deal starts the 30 days', s[20]['floor'] == 4 and s[20]['until'][:10] == '2027-02-04', s[20]['until'])

print('A leader is killed in a strike, and nobody names the striker')
hit = [(10.0, 'ap', 'Cuban president Díaz-Canel killed in strike on Havana'), (10.1, 'efe', 'Muere Díaz-Canel en un ataque a La Habana')]
named = [(10.0, 'reuters', 'US strikes Cuba again'), (10.1, 'cnn', 'US launches new airstrikes on Cuba')]
s, ev = play(hit, 45)
check('no US strike that week: L3, and no clock', ev[11]['leader']['kind'] == 'died' and ev[11]['leader']['level'] == 3 and s[11]['floor'] == 0, (ev[11].get('leader'), s[11]['floor']))
s, ev = play(hit + named, 45)
check('two outlets name the US strike: rule 2, and the clock starts that day', ev[11]['leader']['level'] == 4 and 'struck:president' in s[11]['acts'] and s[39]['floor'] == 4 and s[41]['floor'] == 3, (ev[11]['leader'], s[11]['acts'].keys(), s[39]['floor'], s[41]['floor']))
s, ev = play(hit + named + [(12.0, 'ap', 'US airstrike kills Cuban president Díaz-Canel'), (12.1, 'bbc', 'Díaz-Canel killed in US strike')], 45)
check('later reports name the US: the same act, and the clock does not start again', 'struck:president' not in s[13]['acts'] and s[13]['acts']['taken:president']['last'][:10] == '2027-01-07' and s[41]['floor'] == 3, s[13]['acts'])

print('L5: each of the four events, and what is not enough')
B = lambda d, a, b: [(d, 'ap', a), (d + .1, 'bbc', b)]
land = B(3.0, 'US troops land in Cuba', 'US Marines land in Havana')
stay = B(4.6, 'US troops hold Havana airport as fighting enters third day', 'US Marines battle Cuban forces in Havana')
five = lambda r, d: (r[1][d].get('five') or {}).get('kind', '-')
for name, news, d, want in (
    ('troops stay for more than a day', strike + land + stay, 5, 'ground'),
    ('a landing alone is L4', strike + land, 5, '-'),
    ('fighting on the first day only', strike + land + B(3.3, 'US Marines battle Cuban forces in Havana', 'US troops fight Cuban soldiers in Havana'), 5, '-'),
    ('troops left after one day', strike + land + B(3.8, 'US troops leave Cuba after raid', 'US Marines withdraw from Cuba') + [(5.2, 'ap', 'US troops hold Havana airport as fighting enters third day')], 6, '-'),
    ('the government falls', strike + B(6.0, 'Cuban government falls as army takes power', 'Cae el gobierno cubano'), 6, 'fallen'),
    ('one outlet says so', strike + B(6.0, 'Cuban government falls as army takes power', 'Quiet day in Havana'), 6, '-'),
    ('Cuba kills people at Guantanamo', strike + B(6.0, 'Five Marines killed in Cuban attack on Guantanamo Bay', 'Cuban missile kills US soldiers at Guantanamo'), 6, 'dead'),
    ('Cuba shoots down one drone after the strike: L4', strike + B(4.0, 'Cuba shoots down US drone over Matanzas', 'Cuba derriba un avión de EE.UU.'), 4, '-'),
    ('both sides fire on two days', strike + B(1.0, 'Cuba fires missiles at US warship off Havana', 'Cuban missiles hit US warship') + B(2.0, 'US strikes Cuba again', 'Second US strike on Cuba hits Havana')
     + B(2.5, 'Cuba fires missiles at US warship again', 'Cuba fires new missiles at US ships'), 3, 'exchange'),
    ('they exchange fire, and again the next day', strike + B(3.0, 'US and Cuban forces exchange fire near Havana', 'Cuban and US ships exchange fire') + B(4.0, 'US and Cuban forces exchange fire for second day', 'US and Cuban ships exchange fire again'), 4, 'exchange'),
    ('both sides fire on one day only', strike + B(.4, 'Cuba fires missiles at US warship off Havana', 'Cuban missiles hit US warship'), 2, '-'),
    ('Cuba fires three weeks later: an act, not an exchange', strike + B(21.0, 'Cuba fires missiles at US warship off Havana', 'Cuban missiles hit US warship'), 21, '-')):
    r = play(news, 22)
    check(name, five(r, d) == want, five(r, d))
r = play(strike + B(6.0, 'Cuban government falls as army takes power', 'Cae el gobierno cubano'), 40)
check('L5 ends after 7 days, and L4 stays until day 36', five(r, 12) == 'fallen' and five(r, 14) == '-' and r[0][35]['floor'] == 4 and r[0][37]['floor'] == 3, (five(r, 12), five(r, 14), r[0][35]['floor'], r[0][37]['floor']))

# ── The whole scan, with the news searches and the store replaced ──────
kept = {}


def scan(*event, days=0, keep=None):
    now = datetime.now(timezone.utc)
    base = [('Tracking the US warship spotted off Cuba', 'CNN', 0), ('US Warship Near Cuba Raises Drone Threat Questions', 'Infobae', 0), ('Cuba suma otro apagón', '14ymedio', 0)]
    rows = base + [(t, o, days) for t, o in event]
    kept.clear()
    kept.update(keep or {})
    C._fetch_all_articles = lambda: [{'title': t + ' - ' + o, 'description': '', 'outlet': o, 'source': {'name': o}, 'feed_type': 'rss', 'language': 'en',
                                      'publishedAt': (now - timedelta(days=d, hours=3)).isoformat(), 'url': 'https://example.com/%d' % i} for i, (t, o, d) in enumerate(rows)]
    C._redis_get, C._redis_lpush_trim = kept.get, lambda *a, **k: None
    C._redis_set = lambda k, v, ttl=None: kept.update({k: v}) or True
    C.fetch_scenario_articles, C._fetch_reddit_cuba = (lambda *a, **k: ([], {})), (lambda *a, **k: [])
    C.BUTTERFLY_AVAILABLE = C._CADENCE_AVAILABLE = C._PATRON_AXIS_AVAILABLE = False
    with contextlib.redirect_stdout(io.StringIO()):
        return C.run_cuba_rhetoric_scan(force=True)


def off(*a, **k):
    raise C.requests.RequestException('no network in a test')


C.requests.get = C.requests.post = off
two = lambda a, b: ((a, 'Reuters'), (b, 'El Pais'))
crossed = lambda r: 'regime_succession' in [x['id'] for x in r['red_lines'] if x['status'] == 'BREACHED']
print('The whole scan: Cuba\u2019s level, its line to the US, and whether the leadership red line is crossed')
for name, ev, want in (
    ('no event', (), (3, 3, False)),
    ('Ra\u00fal Castro dies', two('Raúl Castro dead at 95', 'Muere Raúl Castro a los 95 años'), (3, 3, True)),
    ('the president is killed in a strike, and nobody names the striker', two('Cuban president Díaz-Canel killed in strike on Havana', 'Muere Díaz-Canel en un ataque a La Habana'), (3, 3, True)),
    ('the same, in a week when two outlets name the US strike', two('Cuban president Díaz-Canel killed in strike on Havana', 'Muere Díaz-Canel en un ataque a La Habana') + two('US launches airstrikes on Cuba', 'EEUU bombardea Cuba'), (4, 4, True)),
    ('only one outlet names the US strike', two('Raúl Castro killed in strike on Havana', 'Raúl Castro muere en un bombardeo en La Habana') + (('US launches airstrikes on Cuba', 'Reuters'),), (3, 3, True)),
    ('one outlet says that he died', (('Raúl Castro dead at 95', 'Reuters'),), (3, 3, False)),
    ('US forces capture him', two('US forces capture Raúl Castro in Havana', 'EE.UU. captura a Raúl Castro en La Habana'), (4, 4, True)),
    ('Cuba says that the US killed him', two('Cuba says US forces killed Raúl Castro', 'Cuba acusa a Estados Unidos de matar a Raúl Castro'), (3, 3, False)),
    ('the president resigns', two('Díaz-Canel resigns as Cuban president', 'Renuncia Díaz-Canel a la presidencia de Cuba'), (3, 3, True)),
    ('army units refuse orders', two('Cuban army units refuse orders in Santiago de Cuba', 'Unidades del ejército cubano se niegan a obedecer órdenes en Holguín'), (4, 3, False)),
    ('the government falls', two('Cuban government falls as army takes power', 'Cae el gobierno cubano'), (5, 3, True)),
    ('a deadly Cuban attack', two('Cuban missile kills 12 US sailors on destroyer', 'Five Marines killed in Cuban attack on Guantanamo Bay'), (5, 4, False)),
    ('flights and the UN after a strike', two('Airlines suspend flights to Cuba after strike', 'Security Council holds emergency meeting on Cuba strike'), (3, 3, False)),
    ('an event that no rule names', two('Cuba declares state of war; airlines suspend flights', 'Cuba declara estado de guerra; EEUU envía buques'), (4, 4, False)),
    ('a minister is killed, and others act', two('Cuban defense minister López Miera killed; Mexico evacuates embassy', 'Asesinan al ministro de Defensa de Cuba López Miera killed as US puts forces on high alert'), (4, 4, False))):
    r = scan(*ev)
    got = (r['theatre_level'], kept['spoke:us:cuba']['level'], crossed(r))
    check('%s: L%d, US line L%d, red line %s' % ((name,) + want), got == want, got)

now = datetime.now(timezone.utc)
mark = lambda d: {'acts': {'strike': {'first': (now - timedelta(days=d)).isoformat(), 'last': (now - timedelta(days=d)).isoformat(), 'dates': [(now - timedelta(days=d)).isoformat()], 'outlets': ['ap', 'bbc'],
                                      'item': {'title': 'US strikes Cuba', 'url': 'https://example.com/s', 'outlet': 'ap'}}}}
old = two('US launches airstrikes on Cuba: the damage', 'EEUU bombardea Cuba: los daños')
for name, days, ev, want in (('12 days after the strike, no headline about it', 12, (), 4), ('29 days after', 29, (), 4), ('31 days after', 31, (), 3), ('31 days after, two outlets still write about it', 31, old, 3)):
    r = scan(*ev, keep={H.KEY: mark(days)})
    check('%s: L%d' % (name, want), r['theatre_level'] == want, r['theatre_level'])
    if days < 30 or ev:              # later, a newer L3 story can lead
        check('   the reason names the act and the day', 'US strike on Cuba' in str(r['level_act']) or 'No new act followed' in str(r['level_act']), r['level_act'])
r = scan(keep={H.KEY: mark(12)})
check('the top line does not say that nothing happened', r['top_indicator'].startswith('The last act was on ') and 'no US military move' not in r['top_indicator'][:200] and r['level_act']['say'].count('The last act') == 1, r['top_indicator'][:200])
r = scan(*two('Raúl Castro dead at 95', 'Muere Raúl Castro a los 95 años'))
check('a natural death leads the top line', r['top_indicator'].startswith('Two or more outlets report that Ra\u00fal Castro died. In Cuba, he held no office'), r['top_indicator'][:200])
r = scan(*two('Cuban government falls as army takes power', 'Cae el gobierno cubano'))
check('L5 passes the regional cap', r['l5_gate']['any'] and r['l5_gate']['kinetic'], r['l5_gate'])
check('the top line says what happened', r['top_indicator'].startswith('Two or more outlets report that Cuba\u2019s government fell'), r['top_indicator'][:200])
r = scan(*two('Cuban president Díaz-Canel killed in strike on Havana', 'Muere Díaz-Canel en un ataque a La Habana'), *two('US launches airstrikes on Cuba', 'EEUU bombardea Cuba'))
ev = r['l4_events']['leader']
check('the text does not say that every outlet names the US', ev['kind'] == 'struck' and 'They do not all name who did it.' in ev['say'] and ev['level'] == 4, ev)
C.cuba_hold.update, was = (lambda *a, **k: 1 / 0), C.cuba_hold.update
r = scan(*two('US launches airstrikes on Cuba', 'EEUU bombardea Cuba'))
check('an error in the clock leaves the old reading', r['theatre_level'] == 4, r['theatre_level'])
C.cuba_hold.update = was

print('%d checks, %d failed' % (count, bad))
sys.exit(1 if bad else 0)
