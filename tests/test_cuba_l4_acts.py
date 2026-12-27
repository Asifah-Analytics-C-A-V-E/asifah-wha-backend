"""Run: python tests/test_cuba_l4_acts.py. No network. Real headlines from December 2026 (none is an
event), real older ones that Google News can show again, and made-up ones for an event."""
import contextlib
import io
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import threading
threading.Thread.start = lambda self: None
with contextlib.redirect_stdout(io.StringIO()):
    import rhetoric_tracker_cuba as C
import cuba_l4_acts as E

NONE = ('', [])
bad = count = 0


def check(name, ok, got=''):
    global bad
    bad += not ok
    print('   [%s] %s %s' % ('PASS' if ok else 'FAIL', name, '' if ok else got))


def kinds(t):
    f = C._fold(t)
    return E.disaster(f, C.is_hedged), E.foreign_moves(f, C.is_hedged)


def group(name, text, want):
    global count
    print(name)
    for t in text.strip().splitlines():
        count += 1
        got = kinds(t)
        check(t[:100], got == want, got)
        if want == NONE:
            u = E.unlisted(C._fold(t), C.is_hedged)
            check('   and it does not pass as the unexpected', not (u and u[2]), u)


group('Real headlines, December 2026: hardship, claims, talk. None is an event', """
Tracking the US warship spotted off Cuba
Dominican Republic seizes Cuba-bound fuel shipment
Dominican Republic Seizes Cuba-Bound Diesel Shipment With US Help
Cuba May Have Acquired Attack Drones From Russia and Iran, Washington Post Reports
Would Russia defend Cuba against a US strike? Moscow warns Washington but promises no troops
Would Russia defend Cuba if the U.S. intervenes militarily? Here's what the agreement between Moscow and Havana states.
Russian and Iranian drones from Cuba are back in the spotlight in Washington following Trump's warnings
New Russian and Iranian Strike Drones Arrive in Cuba: Havana Braces For U.S. Invasion
US Warship Near Cuba Raises Drone Threat Questions
Intelligence: Cuba Has Russian and Iranian Drones, Could Hit US Bases in Region
Cuba Thought To Have Drones From Iran and Russia, Washington Post Says
300 Russian And Iranian Shahed Drones Have Been Delivered To Cuba.
Cuba reportedly bought more than 300 combat drones from Russia and Iran
US warship filmed off Cuba as Trump weighs force and intelligence claims of Russian and Iranian drones resurface
One Anonymous Source Is All the USA Has to Justify Attacking Cuba
The foreign ministers of Cuba and Iran exchanged messages of solidarity and rejection of the U.S
Russia-Cuba Military Cooperation Intensifies in 2026
US Warship Sails Near Cuba as Beijing Warns Washington
Coast Guard Intercepts Cuban Migrants Off Florida Keys
DeSantis says Florida preparing to head off mass migration from Cuba
Military Preparing Guantanamo Bay Camp for 'Mass Exodus' From Cuba
Florida and Southern Command Mobilize to Prevent Potential Mass Exodus from Cuba
DeSantis Called Trump About a Migrant Boat Heading for Florida, and the 12:45 AM Callback Is Gold
Cancilleres de Cuba e Irán intercambian mensajes de solidaridad y rechazo a EE.UU.
Drones rusos e iraníes en Cuba: The Washington Post retoma las alertas de inteligencia
Cuba habría recibido drones de ataque de Irán y Rusia en medio de la amenaza de intervención de Estados Unidos
EE. UU. advierte sobre presuntos drones rusos e iraníes en Cuba en medio del aumento de la tensión bilateral
Beijing exigió que Estados Unidos dejara de amenazar a Cuba; Los medios informan sobre un posible suministro de armas de Rusia.
Rusia lanza advertencia a Estados Unidos por sus maniobras militares cerca de Cuba
EE. UU. despliega un buque de guerra a Cuba a 12 kilómetros de la costa: La Habana activa simulacros de defensa
Rusia y Cuba: Riabkov advierte a EE. UU. sobre la isla
Guardia Costera de Estados Unidos repatrió a seis balseros cubanos rescatados cerca de Florida
La Guardia Costera de EEUU intercepta y repatría a seis balseros cubanos
ONU advierte de una emergencia alimentaria en Cuba
ONU alerta que 900.000 cubanos sufren emergencia alimentaria
Cuba vive una Nochebuena de escasez e incertidumbre
Cuba roza los 20 mil contagios de dengue y multiplica por 11 el promedio habitual ante la falta de fumigación
Entre 8.700 y 14.000 cubanos habrían muerto por chikungunya o dengue
Miles habrían muerto de dengue en Cuba mientras el régimen guarda silencio
Cuba vive una navidad entre apagones, escasez y tensión militar
""", NONE)
group('Real headlines, 2026: a refinery fire, a shooting at sea, rumors, flights stopped for lack of fuel. None is an event', """
Oil refinery blaze hits Cuba as fuel crisis deepens
Oil refinery ablaze in Cuba as fuel crisis deepens
Poland warns travellers as Cuba's energy crisis deepens
Russian Airlines Suspend Flights to Cuba, Evacuate Tourists Amid Fuel Crisis
Air Canada cancels all flights to Cuba as US oil blockade cuts off fuel access
Thousands of Russian tourists to be flown home as Cuba flights halt over fuel crisis
Several airlines have suspended flights to Cuba so far in 2026, worsening the country's connectivity crisis
Cuban government says 4 killed on boat were trying to infiltrate the country
Cuba says four people were shot dead on US-registered speedboat
Cuban border agents fire upon Florida-tagged speedboat, killing four
Cuba, US react to deadly shootout between agents and Florida-tagged boat
Kremlin backs Cuba after deadly high seas gunfight with US boat crew
Communist Regime Kills Four On US Boat Amid Shootout, Officials Say
Cuban coast guard kills four in exchange of fire with US-registered boat
Cuba says its forces kill four in gunfight after Florida speedboat tries to 'infiltrate' island
Rubio Says US Will Investigate Deadly Cuba Speedboat Shooting
Cuba vows to defend sovereignty after deadly speedboat clash raises US tensions
Qué se sabe sobre la carta de renuncia atribuida a Díaz-Canel
Los militares de Cuba advierten a Díaz-Canel una implosión del régimen en 2027
International markets anticipate possible resignation of Díaz-Canel amid energy collapse in Cuba
Díaz-Canel pone a Cuba en estado de guerra
Díaz-Canel cambia a tono de desafío con EEUU mientras buques con petróleo ruso se dirigirían a Cuba
U.S. Embassy in Havana Issues Demonstration Alert Amid Rising Tensions
Embajada de EEUU en Cuba emite alerta por manifestación
Health Alert - U.S. Embassy Havana, Cuba
El apoyo de la OPS a Cuba tras el paso del huracán Melissa
OPS refuerza la respuesta humanitaria en Cuba tras el Huracán Melissa
Three months after Hurricane Melissa: PAHO continues supporting health system recovery across the Caribbean
OPS/OMS lidera coordinación de apoyo al sector salud en Cuba ante contingencia energética y huracán Melissa
""", NONE)
group('Old stories that can come back under a new date', """
Russian warships enter Cuba's Havana Bay ahead of military exercises
Russian nuclear-powered submarine arrives in Havana
Buques de guerra rusos llegan a La Habana
The day Soviet missiles arrived in Cuba
How the Mariel boatlift brought 125,000 Cubans to Florida by sea
1994: thousands of Cubans took to the sea on rafts
A 30 años de la crisis de los balseros: miles de cubanos se lanzaron al mar
Remembering the Cuban rafter crisis, when thousands fled by sea
RUSIA envía a CUBA un submarino nuclear y una fragata con misiles hipersónicos
Coast Guard has intercepted thousands of Cubans at sea since October
Thousands of Cubans leave the island through Nicaragua and Mexico
""", NONE)
group('Close to an event, but not one', """
Russia offers to send troops to Cuba
Russia and Cuba sign military cooperation pact
Putin says Russia is ready to station missiles in Cuba
Iran's defense minister visits Havana for talks on drones
US says Russia has deployed missiles in Cuba
Rubio: Iranian troops have arrived in Cuba
Cuba denies that Russian troops arrived on the island
Russian tanker delivers oil to Cuba
Russia sends 100,000 tons of crude to Cuba
Cuban troops deploy in Havana as Russia condemns US
Cuban soldiers sent to fight for Russia in Ukraine
Mexico sends ship with humanitarian aid to Cuba after collapse of power grid
China sends rice and medical teams to Cuba
Cuba sends emergency medical teams to Jamaica after hurricane disaster
US embassy in Havana begins evacuation as humanitarian crisis grows
Coast Guard rescues 14 Cubans from sinking boat off Key West
Total collapse of Cuba's power grid leaves millions in the dark
Cholera outbreak in eastern Cuba kills 12
UN launches appeal for Cuba as food runs out
Thousands of Cubans protest blackouts along the Malecon seafront
Miles de turistas abandonan las costas de Cuba
México envía ayuda humanitaria a Cuba tras el huracán
Rusia envía alimentos a Cuba
¿Enviará Rusia tropas a Cuba?
Irán ofrece drones a Cuba
""", NONE)
group('A mass departure by sea', """
Thousands of Cubans take to the sea in rafts, heading for Florida
Coast Guard overwhelmed as Cuban rafters pour into Florida Straits
Florida declares state of emergency over arrival of Cuban migrants by boat
More than 2,000 Cubans reach Florida Keys by boat in two days
Hundreds of Cubans land on Florida beaches overnight in makeshift boats
Cuba opens port of Mariel to anyone who wants to leave
Miles de cubanos se lanzan al mar en balsas rumbo a Florida
Más de 3.000 balseros cubanos llegan a los cayos de Florida
La Guardia Costera se ve desbordada por la llegada de balseros cubanos
Cuba abre el puerto de Mariel a quienes quieran salir del país
Éxodo masivo de cubanos por mar hacia Florida
""", ('departure', []))
group('A disaster with a rescue from outside', """
International rescue teams arrive in Cuba after hurricane kills hundreds
UN launches emergency airlift to Cuba as cholera epidemic spreads
WHO sends emergency teams to Cuba as health system collapses
Red Cross field hospitals open in Cuba after earthquake disaster
UN declares famine in Cuba
Equipos de rescate internacionales llegan a Cuba tras el terremoto
La ONU inicia un puente aéreo a Cuba por la epidemia de cólera
Cruz Roja envía hospitales de campaña a Cuba por el colapso sanitario
La ONU declara hambruna en Cuba
""", ('rescue', []))
for name, text, want in (
    ('Russia: forces', """
Russian troops land in Cuba
Russia deploys fighter jets to Cuba
Tropas rusas llegan a La Habana
Rusia despliega bombarderos en Cuba
""", ('', [('russia', 'forces')])),
    ('Russia: missiles', """
Russia deploys missiles in Cuba
Russian S-400 air defense systems installed in Cuba, Moscow confirms
Rusia instala misiles en Cuba
""", ('', [('russia', 'missiles')])),
    ('Russia: a base', """
Russia reopens Lourdes spy base near Havana
Russia opens naval base in Cienfuegos, Cuba
Rusia reabre la base de Lourdes en Cuba
Rusia abre una base militar en Cuba
""", ('', [('russia', 'base')])),
    ('Russia: weapons, confirmed', """
Kremlin confirms delivery of drones to Cuba
Satellite images show Russian weapons being unloaded at Mariel, Cuba
Cuba confirma que recibió armas de Rusia
""", ('', [('russia', 'weapons')])),
    ('Iran', """
Iranian military advisers arrive in Cuba
Iran's Revolutionary Guard sends forces to Cuba
Asesores militares iraníes llegan a Cuba
""", ('', [('iran', 'forces')])),
    ('Iran: weapons, confirmed', """
Iran announces it has delivered drones to Cuba
Imágenes satelitales muestran drones de Irán entregados en Cuba
""", ('', [('iran', 'weapons')])),
    ('China', """
China opens military base in Cuba
China abre una base militar en Cuba
""", ('', [('china', 'base')])),
):
    group(name, text, want)
print('A second set, written after the rule')
for line in '''\
dep|Thousands flee Cuba on homemade rafts as Coast Guard scrambles
dep|Cuban exodus: 1,500 migrants intercepted at sea in 48 hours
dep|Record number of Cuban rafters reach Florida over Christmas
dep|Florida governor declares state of emergency as Cuban boats arrive
dep|Wave of Cuban migrants lands in Florida Keys
dep|Bahamas overwhelmed by Cuban boat migrants
dep|US Navy joins Coast Guard to rescue thousands of Cubans at sea
dep|Cientos de cubanos llegan en balsas a Florida en un solo día
dep|Oleada de balseros cubanos llega a los cayos de la Florida
dep|Florida declara estado de emergencia por la llegada masiva de cubanos
dep|Guardia Costera rescata a miles de cubanos en el Estrecho de Florida
dep|Miles de cubanos huyen por mar hacia Estados Unidos
dep|Cuba abre sus costas a la salida de emigrantes
dep|Mass exodus from Cuba begins as thousands board boats
res|International airlift begins to Cuba as health system collapses
res|Mexico sends rescue teams to Cuba after deadly hurricane
res|UN peacekeepers land in Cuba amid humanitarian collapse
res|US hospital ship arrives in Cuba to treat cholera epidemic victims
res|Doctors Without Borders opens field hospitals in Cuba as cholera spreads
res|Famine declared in eastern Cuba, UN says
res|Equipos internacionales de rescate aterrizan en La Habana tras devastador huracán
res|OMS despliega equipos de emergencia en Cuba por brote de cólera
res|Llega a Cuba misión humanitaria de emergencia de la ONU ante el colapso
rus|Russian soldiers arrive in Havana
rus|Russia stations nuclear-capable bombers in Cuba
rus|Russian paratroopers land in Cuba, Kremlin says
rus|Russia moves Iskander missiles to Cuba
rus|Russia begins building naval base at Mariel
rus|Moscow confirms it sent air defense systems to Cuba
rus|Soldados rusos desembarcan en Cuba
rus|Rusia envía tropas a Cuba
rus|Rusia confirma el envío de armas a Cuba
rus|Rusia coloca misiles en Cuba
rus|Llegan a Cuba cazas rusos
rus|Russia activates military base in Cuba
ira|IRGC forces arrive in Havana
ira|Iran sends military advisers to Cuba
ira|Tehran says it delivered Shahed drones to Cuba
ira|Irán envía tropas a Cuba
ira|Irán confirma la entrega de drones a Cuba
no|Russia vows to defend Cuba as US ships gather
no|Russian lawmakers call for missiles in Cuba
no|Moscow says it will not send troops to Cuba
no|Russia\'s Lavrov arrives in Havana for talks
no|Russian military delegation arrives in Cuba
no|Russian Navy ship docks in Havana
no|Trump says Russia sent weapons to Cuba
no|Cuba shows off its own drones in military exercise
no|Iran condemns US military build-up near Cuba
no|Iran and Cuba deepen military ties
no|US base in Guantanamo receives Marines as Russia protests
no|Is Cuba hosting a Russian spy base?
no|Report: Chinese spy base in Cuba expands
no|Satellite images show Chinese spy base growing in Cuba
no|Russian drones hit Kyiv as Cuba backs Moscow
no|Cuba receives Russian wheat shipment
no|Cuba recibe petróleo ruso
no|Cuba recibe ayuda de Rusia para reparar tanques de combustible
no|Fire at Cuban fuel tanks: Mexico and Venezuela send firefighters
no|Mexican Navy ship brings food to Cuba amid humanitarian crisis
no|Dengue epidemic in Cuba strains hospitals
no|Cuba declares epidemic of chikungunya
no|Colapso total del sistema eléctrico deja a Cuba sin luz
no|Colapso sanitario en Cuba: hospitales sin medicinas
no|Cuba asks UN for help as food crisis worsens
no|WFP delivers food to 100,000 Cubans after hurricane
no|Seven Cuban rafters die off Florida coast
no|Cuatro balseros cubanos llegan a Florida en una balsa
no|Coast Guard returns 34 Cubans to island
no|Guardia Costera intercepta a 200 migrantes cubanos este año
no|One million Cubans have left the island since 2021
no|Más de un millón de cubanos han abandonado la isla
no|Thousands march in Miami beach for a free Cuba
no|Russian tourists arrive in Cuba by the thousands
no|Rusia reafirma apoyo militar a Cuba
no|Rusia dice que mantiene el contacto con Cuba en todos los asuntos de interés
no|Drones rusos llegan a Cuba, según The Washington Post
no|Nuevos drones rusos e iraníes llegan a Cuba
no|Russian and Iranian drones arrive in Cuba
no|Why Russia put missiles in Cuba in 1962
no|Cuban Missile Crisis: when Soviet missiles were deployed 90 miles from Florida
no|Hezbollah and Iran: the Cuba connection
no|Cuba\'s Mariel port reopens to US cruise ships
no|Cuba opens its ports to US companies
no|Cuba abre el puerto de Mariel a inversiones extranjeras
no|Fidel Castro opened Mariel port and thousands left
no|Spain sends plane to evacuate citizens from Cuba as crisis grows
no|Hundreds of Cubans protest in Santiago de Cuba
no|Miles de cubanos hacen cola en las costas por pescado
no|Putin sends New Year greetings to Cuba'''.splitlines():
    want, t = line.split('|', 1)
    d, m = kinds(t)
    count += 1
    check(t[:100], ({'departure': 'dep', 'rescue': 'res'}.get(d) or (m[0][0][:3] if m else 'no')) == want, (d, m))
print('Room for the unexpected: an event that no rule names, and other countries act on it')
for line in '''\
far|US closes airspace near Florida after Cuban jets shoot down American drone
far|Cuba shoots down US Navy plane over the Florida Straits
far|Cuban drones hit US warship
far|Coup in Cuba: US puts forces on high alert
far|Díaz-Canel ousted; UN Security Council holds emergency meeting on Cuba
far|Mexico recognizes new government after fall of Díaz-Canel
far|Bahamas closes ports after toxic cloud from blast at Cuban refinery
far|Oil spill from Cuba reaches Florida beaches
far|Mystery virus outbreak in Cuba spreads to Mexico
far|Airlines suspend flights to Cuba after explosion at Havana airport
far|Canada evacuates citizens as armed uprising grips Cuba
far|Spain closes embassy in Havana after gunmen storm ministry
far|Cuban army mutiny: Florida declares state of emergency
far|Bahamas declares emergency as Cuban tsunami hits coast
far|Cuba derriba un avión estadounidense
far|Golpe de Estado en Cuba: EEUU envía buques
far|Cae el gobierno cubano y la ONU convoca reunión de emergencia
far|Derrame de petróleo de Cuba llega a Florida
far|México cierra su espacio aéreo tras explosión en refinería cubana
far|Bahamas evacúa islas por nube tóxica desde Cuba
no|Explosion at Cuban ammunition depot kills 13
no|Fire destroys fuel tanks in Matanzas, Cuba
no|Díaz-Canel resigns
no|Hurricane makes landfall in eastern Cuba
no|Earthquake of magnitude 6 shakes Cuba
no|Explosión en un hotel de La Habana deja 20 muertos
no|US weighs strikes as Cuba crisis deepens
no|UN Security Council holds emergency meeting on US threats to Cuba
no|Diplomats Leave Cuba as U.S. Moves Warships Near Island
no|Airlines suspend flights to Cuba over jet fuel shortage
no|US puts forces on alert near Cuba for drills
no|Trump threatens Cuba, Caribbean on edge
no|Florida on high alert as Trump threatens Cuba
no|Mexico sends firefighters after explosion at Cuban fuel depot
no|Tracking the US warship spotted off Cuba
no|Dominican Republic seizes Cuba-bound fuel shipment
no|US senator rules out an invasion of Cuba
no|Hurricane misses Cuba, hits Florida
no|Is a coup coming in Cuba?
no|Could a coup topple Díaz-Canel?
no|Coup in Cuba would send thousands to Florida
no|Cuba attacks US policy at the UN
no|Cuba hits back at US over embargo
no|Cuban missile crisis: when a US plane was shot down over Cuba
no|Cuba shot down two Brothers to the Rescue planes in 1996
no|Cuban boxing champion defects, hits US headlines
no|Cuban music explosion hits Miami
no|Cuba condemns US air strikes on Iran after explosions in Tehran
no|Protests in Cuba spread to five provinces
no|Raúl Castro indicted in Miami
no|Dengue outbreak in Cuba spreads to all provinces
no|Bay of Pigs: how the uprising in Cuba failed
no|US closes embassy visa section in Havana
no|Simulan ataque de EEUU a Cuba en un ejercicio
no|EEUU en alerta máxima por drones en Cuba, según Axios
no|Cuba decries US \'massacre\' of boat crew
no|US strikes on Venezuela kill Cuban soldiers
no|Russian warship explosion rumor in Havana spreads online
no|Fire at sea: US Coast Guard rescues crew near Cuba
no|Death of Cuban singer mourned in Miami
no|Coast Guard suspends search for Cuban migrants after boat sinks
no|Cuban government falls short of targets as US closes ports to ships
no|US fires at Cuban-crewed drug boat
far|Havana refinery explosion: Bahamas shuts beaches as slick spreads
far|US retaliates after Cuban missile hits American destroyer
far|Pentagon scrambles jets after coup in Havana
far|Cuba seizes US Navy drone
far|OAS calls emergency session after Cuban president killed
far|Cholera outbreak spreads from Cuba to Haiti
far|Hijacked Cuban airliner: Florida closes airspace
far|EEUU en alerta máxima tras golpe de Estado en Cuba
far|El Consejo de Seguridad convoca sesión urgente tras asesinato del presidente cubano
far|Epidemia en Cuba llega a México
far|Cyberattack from Cuba halts flights in Florida
far|Jamaica cierra sus puertos tras el terremoto en Cuba
no|Hurricane season ends with Cuba spared
no|Cuba and US hold emergency talks on migration
no|Mexico halts oil shipments to Cuba under US pressure
no|US suspends flights to Cuba
no|Cuba\'s inflation explosion pushes prices up
no|Venezuelan president meets Cuban leader as US forces on alert
no|Cuba on alert as US warship nears
no|Cuba declares state of emergency over power crisis
no|Díaz-Canel falls ill, cancels trip to Mexico
no|Cuba\'s leader slams US at UN emergency session
no|Trump says Cuban regime collapses soon
no|Trump: Cuban regime will fall
no|Miami celebrates as Cuban regime wobbles
no|Reuters: Cuba\'s economy sinks, US closes in
no|Dengue epidemic in Cuba: Canada issues travel advice
no|Chikungunya outbreak in Cuba hits tourists from Canada
no|Shooting at Havana bar kills two
no|Cuban jets fly near US drone
no|Cuba sinks deeper into crisis as US closes embassy section
no|Fuel fire kills four in Cuba
no|Cuban coast guard fires on US speedboat, four dead
no|Terremoto sacude Cuba y se siente en Florida
no|Huracán en Cuba: miles de evacuados
no|El régimen cubano moviliza a sus fuerzas ante EEUU
no|EEUU cierra puertos a buques que tocaron Cuba
no|La ONU convoca reunión de emergencia por amenazas de EEUU a Cuba
no|Cae la presa del hambre en Cuba
no|Muere en Miami el líder del exilio cubano
no|Cuban opposition leader dies in Miami as US recognizes his fight
no|US jets attack Iran as Cuba condemns'''.splitlines():
    want, t = line.split('|', 1)
    u = E.unlisted(C._fold(t), C.is_hedged)
    count += 1
    check(t[:100], ('far' if u and u[2] else 'no') == want, u)


# ── The whole scan, with the news searches and the store replaced ──
TODAY = '''Tracking the US warship spotted off Cuba
US Warship Near Cuba Raises Drone Threat Questions
New Russian and Iranian Strike Drones Arrive in Cuba: Havana Braces For U.S. Invasion
300 Russian And Iranian Shahed Drones Have Been Delivered To Cuba.
Cuba Thought To Have Drones From Iran and Russia, Washington Post Says
ONU advierte de una emergencia alimentaria en Cuba
Cuba roza los 20 mil contagios de dengue y multiplica por 11 el promedio habitual ante la falta de fumigación
La Guardia Costera de EEUU intercepta y repatría a seis balseros cubanos'''.splitlines()
PAPERS = ('CNN', 'Infobae', '14ymedio', 'Miami Herald', 'Al Jazeera', 'CBS News', 'Univision', 'Clarin')
kept = {}


def scan(*event, days=0):
    now = datetime.now(timezone.utc)
    rows = [(t, o, 0) for t, o in zip(TODAY, PAPERS)] + [(t, o, days) for t, o in event]
    kept.clear()
    C._fetch_all_articles = lambda: [{
        'title': t + ' - ' + o, 'description': '', 'outlet': o, 'source': {'name': o}, 'feed_type': 'rss', 'language': 'en',
        'publishedAt': (now - timedelta(days=d, hours=3)).isoformat(), 'url': 'https://example.com/%d' % i} for i, (t, o, d) in enumerate(rows)]
    C._redis_get, C._redis_lpush_trim = kept.get, lambda *a, **k: None
    C._redis_set = lambda k, v, ttl=None: kept.update({k: v}) or True
    C.fetch_scenario_articles, C._fetch_reddit_cuba = (lambda *a, **k: ([], {})), (lambda *a, **k: [])
    C.BUTTERFLY_AVAILABLE = C._CADENCE_AVAILABLE = C._PATRON_AXIS_AVAILABLE = False
    with contextlib.redirect_stdout(io.StringIO()):
        r = C.run_cuba_rhetoric_scan(force=True)
    return r


def levels(r):
    """Cuba, its lines to the US, Russia, Iran and China, and the highest line of the page"""
    return (r['theatre_level'],) + tuple(kept['spoke:%s:cuba' % h]['level'] for h in ('us', 'russia', 'iran', 'china')) + (max(s['level'] for s in r['top_signals']),)


def off(*a, **k):
    raise C.requests.RequestException('no network in a test')


C.requests.get = C.requests.post = off
two = lambda a, b: ((a, 'Reuters'), (b, 'El Pais'))
print('The whole scan: Cuba, then its lines to the US, Russia, Iran and China, then the highest line')
for name, event, want in (
    ('today', (), (3, 3, 0, 0, 0, 3)),
    ('a US strike', two('US launches airstrikes on Cuba', 'EEUU bombardea Cuba'), (4, 4, 0, 0, 0, 4)),
    ('a mass departure', two('Thousands of Cubans take to the sea in rafts, heading for Florida', 'Miles de cubanos se lanzan al mar en balsas rumbo a Florida'), (4, 4, 0, 0, 0, 4)),
    ('a rescue from outside', two('UN launches emergency airlift to Cuba as cholera epidemic spreads', 'Cruz Roja envía hospitales de campaña a Cuba por el colapso sanitario'), (4, 3, 0, 0, 0, 4)),
    ('Russian forces', two('Russian troops land in Cuba', 'Tropas rusas llegan a La Habana'), (4, 4, 4, 0, 0, 4)),
    ('Russia, two words for one move', two('Russian troops land in Cuba', 'Rusia abre una base militar en Cuba'), (4, 4, 4, 0, 0, 4)),
    ('Iranian weapons, confirmed', two('Iran announces it has delivered drones to Cuba', 'Irán confirma la entrega de drones a Cuba'), (4, 4, 0, 4, 0, 4)),
    ('a Chinese base stops at L3', two('China opens military base in Cuba', 'China abre una base militar en Cuba'), (3, 3, 0, 0, 3, 3)),
    ('an event that no rule names', two('Coup in Cuba: US puts forces on high alert', 'Golpe de Estado en Cuba: EEUU envía buques'), (4, 4, 0, 0, 0, 4)),
    ('one outlet on Russian forces', (('Russian troops land in Cuba', 'Reuters'),), (3, 3, 2, 0, 0, 3)),
    ('one paper twice', (('Russian troops land in Cuba', 'Reuters'), ('Russian soldiers arrive in Havana', 'Reuters')), (3, 3, 2, 0, 0, 3)),
    ('a departure and a rescue, one outlet each', two('Thousands of Cubans take to the sea in rafts, heading for Florida', 'Cruz Roja envía hospitales de campaña a Cuba por el colapso sanitario'), (3, 3, 0, 0, 0, 3)),
    ('a leader resigns, no effect abroad', two('Diaz-Canel resigns', 'Diaz-Canel renuncia'), (3, 3, 0, 0, 0, 3)),
    ('claimed deliveries', (('Russian drones delivered to Cuba', 'Reuters'), ('Russian drones delivered to Cuba', 'AP'), ('Iranian drones delivered to Cuba', 'Reuters'), ('Iranian drones delivered to Cuba', 'AP')), (3, 3, 0, 0, 0, 3)),
):
    r = scan(*event)
    check(name, r.get('success') and levels(r) == want, r.get('success') and levels(r))
r = scan(*two('Russian troops land in Cuba', 'Tropas rusas llegan a La Habana'), days=9)
check('Russian forces, nine days old', levels(r)[0] == 3, levels(r))
r = scan(*two('Russian troops land in Cuba', 'Tropas rusas llegan a La Habana'))
said = r['level_act']['say']
check('the level sentence says what it means in Cuba, in the region and in the world', all(x in said for x in ('In Cuba,', 'In the region,', 'In the world,')), said)
check('the top line gives the event first', r['top_indicator'].startswith('Two or more outlets report Russian forces in Cuba.'), r['top_indicator'])
check('no line says one outlet when a claim has more', 'one outlet only' not in scan(*[(t + ' drones delivered to Cuba', o) for t in ('Russian', 'Iranian') for o in ('Reuters', 'AP')])['top_indicator'])
print('%d headlines' % count)
print('ALL PASS' if not bad else '%d FAILED' % bad)
sys.exit(bool(bad))
