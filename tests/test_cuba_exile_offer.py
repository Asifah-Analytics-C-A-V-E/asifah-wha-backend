"""Run: python tests/test_cuba_exile_offer.py. No network. An exile offer to Cuba's leaders, and not a story about
somebody who lives in exile (cuba_exile_offer.py). The first headline of each list is real. The others are made up."""
import contextlib
import io
import os
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
threading.Thread.start = lambda self: None
with contextlib.redirect_stdout(io.StringIO()):
    import cuba_exile_offer as X
    import cuba_scenario_watch as W
    import cuba_signal_interpreter as I

bad = count = 0


def check(name, ok, got=''):
    global bad, count
    bad += not ok
    count += 1
    print('   [%s] %s %s' % ('PASS' if ok else 'FAIL', name, '' if ok else got))


NYT = 'U.S. Escalates Pressure on Cuban Leadership: Accept Exile or Risk Invasion'
ALINA = 'Alina Fernández, la hija de Fidel Castro que no lleva su apellido: cómo huyó de Cuba y su crítica al régimen desde el exilio en Miami'
print('One story: an offer, or not')
for want, lines in ((True, '''\
U.S. Escalates Pressure on Cuban Leadership: Accept Exile or Risk Invasion
EE.UU. presiona a Díaz-Canel y Raúl Castro para que acepten el exilio en Turquía, según NYT
US pressed Raúl Castro, Díaz-Canel to accept exile in Turkey or face Maduro's fate: NYT
Washington offers exile to Diaz-Canel
The US attacked the port of Havana after the Cuban leadership refused to go into exile in Turkey, Castro said
Trump ofrece exilio a la cúpula cubana
Trump offers Castro family safe passage to Turkey
US gives Cuba's leaders a choice: exile or invasion
Exilio o invasión: el ultimátum de Trump a los líderes cubanos
Rubio's grandson channel: exile deal for the Castros on the table
Turkey says ready to offer refuge to Cuban leaders
Díaz-Canel rechaza la oferta de exilio de Washington
Díaz-Canel rejects US offer of exile: 'We will not kneel'
Mexico would consider refuge for Cuban officials, sources say
México ofrecería asilo a Raúl Castro
Trump presses Cuba's leaders // Trump pressed Raúl Castro and President Díaz-Canel to go. Officials offered them exile in Turkey, the paper said.
США предложили Раулю Кастро и Диас-Канелю изгнание в Турции
美国要求古巴领导人接受流亡
Kremlin silent on asylum offer to Raúl Castro
Cuban leaders offered life in exile in Turkey
Castro grandson Raúl Guillermo negotiates exile terms with Rubio'''), (False, '''\
Alina Fernández, la hija de Fidel Castro que no lleva su apellido: cómo huyó de Cuba y su crítica al régimen desde el exilio en Miami
Fidel Castro's daughter in exile accepts Miami award
Cuban exiles in Miami demand Raúl Castro's arrest
Cuban exile leaders urge Trump to reject deal with Castro
El exilio cubano exige juicio a Raúl Castro
Exilio cubano en Miami rechaza negociación con Castro
Exile groups press Trump: no deal with Díaz-Canel
Muere en Miami el líder del exilio cubano que combatió a Castro
US offers asylum to Cuban doctors; Díaz-Canel condemns
Díaz-Canel offers asylum to Maduro allies
Cuba frees dissident on condition he accepts exile, Díaz-Canel critics say
Otero Alcántara must choose exile or prison under Díaz-Canel
US denies offering exile to Raúl Castro
Cuba niega oferta de exilio a Díaz-Canel
Desde el exilio, opositores piden a Díaz-Canel que acepte elecciones
Raúl Castro's niece speaks from exile: 'I choose freedom'
How Castro's revolution forced a generation into exile
Mariela Castro rechaza al exilio cubano
Singer who fled Castro's Cuba finds refuge in Spain, accepts Grammy
Дочь Фиделя Кастро в изгнании приняла награду
Trump tells Cuban exiles that Castro must go
Congresista del exilio exige a Trump no pactar con los Castro
Fidel Castro offered exile to Batista allies
Spain weighs asylum for Cuban dissidents as Díaz-Canel cracks down''')):
    for t in lines.splitlines():
        title, _, text = t.partition(' // ')
        check(title[:110], X.is_offer({'title': title, 'description': text}) == want, not want)

art = lambda t, o: {'title': t, 'description': '', 'outlet': o, 'feed_type': 'rss', 'url': 'https://example.com/' + o}
strike = [art('US launches airstrikes on Cuba', 'reuters'), art('EEUU bombardea Cuba', 'efe')]
offer, story = art(NYT, 'the new york times'), art(ALINA, 'infobae')
second = art('Trump ofrece exilio a la cúpula cubana', 'el pais')
step = lambda v, i='ultimatum': next(s for s in v['steps'] if s['id'] == i)
signal = lambda rows: next(s for s in W.build_cuba_scenario(rows)['us_signals'] if s['id'] == 'exile_offer')

print('The checklist: "Is Cuba next?"')
v = I.build_venezuela_pattern(strike + [offer, story], struck=True)
check('the portrait of a daughter in exile does not confirm the offer', step(v)['status'] == 'reported_once' and step(v)['outlets'] == ['the new york times'], step(v))
check('the strike keeps the line at L4', v['level'] == 4, v['level'])
check('the text says how many outlets', 'Final steps confirmed by 2+ outlets: US strikes near or on Cuba.' in v['read'] and 'Reported by one outlet only, not yet confirmed: ultimatum or exile offer to Havana.' in v['read'], v['read'])
v = I.build_venezuela_pattern(strike + [offer, second, story], struck=True)
check('two real offer stories still confirm it', step(v)['status'] == 'confirmed', step(v))
v = I.build_venezuela_pattern([offer, story])
check('with no strike in the news, one offer story leaves the line at L2', v['level'] == 2 and v['final_reported_once'] == ['ultimatum'], (v['level'], v['final_reported_once']))
v = I.build_venezuela_pattern([offer, second])
check('with no strike in the news, two offer stories make L3', v['level'] == 3, v['level'])
v = I.build_venezuela_pattern([story])
check('the portrait alone is nothing', step(v)['status'] == 'not_seen', step(v))
v = I.build_venezuela_pattern([art('Trump gives Havana an ultimatum', 'ap'), art('Rubio: Díaz-Canel faces the fate of Maduro', 'bbc')])
check('an ultimatum and "the fate of Maduro" read as before', step(v)['status'] == 'confirmed', step(v))

print('The list of US signals: "If Washington moves"')
check('the offer and the portrait: one outlet', signal([offer, story])['status'] == 'reported_once' and signal([offer, story])['outlets'] == ['the new york times'], signal([offer, story]))
check('two real offer stories: confirmed', signal([offer, second])['status'] == 'confirmed', signal([offer, second]))
check('an ultimatum reads as before', signal([art('Trump gives Cuba an ultimatum', 'ap'), art('Ультиматум Трампа Кубе', 'meduza')])['status'] == 'confirmed')

print('%d checks, %d failed' % (count, bad))
sys.exit(1 if bad else 0)
