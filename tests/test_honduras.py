"""Run: python tests/test_honduras.py   (no network)

The live headlines of Dec 27 2026. The reason for Honduras's level was a Honduran
paper's story about Russian attacks on Ukraine, and the Russia line counted it."""
import contextlib
import io
import os
import sys
import threading
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.dont_write_bytecode = True
threading.Thread.start = lambda self: None
import wha_rhetoric_engine as E
import level_reasons
import rhetoric_tracker_honduras as HN
import us_spokes

STORE = {}
E.redis_get = lambda k: STORE.get(k)
E.redis_set = lambda k, v, ttl_hours=13: STORE.__setitem__(k, v) or True
E.redis_lpush_trim = lambda *a, **k: True
us_spokes._cmd = lambda args: None
NEWS = [
    ('Gobierno de Asfura cancela licencia ambiental del proyecto de cárcel en Islas del Cisne', 'La Prensa (Honduras)'),
    ('After 16 Trips Abroad and Discontent, Nasry Asfura Asks Honduras for Patience', 'LatinAmerican Post'),
    ('Nasry Asfura viajará a Florida para reunirse con Trump en encuentro sobre seguridad y lucha contra el crimen organizado', 'Infobae'),
    ('Hace un año, Cossette López y Ana Paola Hall declaraban a Nasry Asfura presidente electo', 'La Prensa (Honduras)'),
    ('Congreso Nacional respaldará a Asfura si decide restablecer relaciones con Taiwán', 'La Prensa (Honduras)'),
    ('Gobierno de Nasry Asfura advierte más despidos: funcionarios que no cumplan las metas podrían salir del gabinete', 'Infobae'),
    ('Poder Legislativo apoyará decisión de Asfura sobre regreso de relaciones con Taiwán', 'El Heraldo'),
    ('Asfura cumple un año de su triunfo en Honduras', 'Revista SUMMA'),
    ('Taiwán abre la puerta a retomar relaciones con Honduras', 'Howl.link'),
    ('Honduras Weighs Restoring Diplomatic Ties With Taiwan', 'International Business Times'),
    ('Taiwan welcomes calls within Honduras to restore diplomatic ties', 'Focus Taiwan'),
    ('Taiwan open to closer Honduras ties', 'Taiwan News'),
    ('Honduras, Which Dropped Taiwan in 2023, Reviews Its Deals With China', 'Newswav'),
    ('Honduras concluye la evaluación sobre el restablecimiento de relaciones diplomáticas con Taiwán', 'Rti 中央廣播電臺'),
    ('Honduran Congress speaker calls Taiwan ‘a friendly country’', 'Taiwan News'),
    ('La relación con China y los intereses nacionales', 'Criterio.hn'),
    ('Honduras cancela definitivamente la cárcel de máxima seguridad en Islas del Cisne y abre interrogantes sobre los fondos', 'Infobae'),
    ('Ambientalistas respaldan cancelación de licencia para cárcel en Islas del Cisne', 'Proceso Digital'),
    ('Johana Bermúdez no propuso castigar con cárcel a quienes elaboren monigotes de Nasry Asfura', 'La Prensa (Honduras)'),
    ('Empleado del BCH está entre las víctimas de la masacre en Patuca, Olancho', 'La Prensa (Honduras)'),
    ('Fiesta termina en masacre en Olancho: cinco muertos y cuatro heridos', 'La Prensa (Honduras)'),
    ('Conadeh registra más de 200 mil hondureños que han solicitado asilo en otros países', 'Proceso Digital'),
    ('Desconocidos ingresan a Banasupro y sustraen productos en Minas de Oro, Comayagua', 'Diario Tiempo de Honduras'),
    ('Muere colombiano que fue condenado por narcotráfico en Honduras', 'Diario Tiempo de Honduras'),
    ('Rusia lanza intensos ataques rusos antes de tregua navideña en Ucrania', 'HCH'),
    ('Rusia advierte a Estados Unidos por "medidas precipitadas" contra Cuba', 'La Prensa (Honduras)'),
    ('Navidad bajo angustia para familias de hondureños reclutados para la guerra en Rusia', 'Proceso Digital'),
    ('Rusia ha reclutado al menos 60 hondureños para la guerra en Ucrania, según la UE', 'Diario Tiempo de Honduras'),
    ('Honduras registra 60 casos de reclutamiento de ciudadanos para el ejército ruso, UE prepara campaña y advierte sanciones', 'Infobae'),
    ('Rusia y Ucrania intercambian acusaciones por la violación de la tregua de Navidad de 48 horas', 'HCH'),
    ('Zelenski advierte de que Rusia prepara un ataque masivo para finales de este año', 'La Prensa (Honduras)'),
    ('La tregua de Navidad se acaba: Rusia y Ucrania reanudarán combates tras la medianoche', 'La Prensa (Honduras)'),
    ('Estados Unidos destaca cooperación con Honduras y revela millonarios aportes en seguridad, salud e inversión durante 2026', 'Infobae'),
    ('Hondureño murió bajo custodia del ICE en Estados Unidos semanas después de ser detenido en Arkansas', 'Infobae'),
    ('El Marauder del Ejército de EE.UU. se presentó en Honduras con capacidad para 150 toneladas y contenedores modulares', 'Zona Militar'),
    ('Embajada de EE.UU. en Honduras abre licitación para cuartos fríos en Choluteca', 'TuNota'),
    ('Honduras y Estados Unidos fortalecen cooperación militar para seguridad regional', 'Televisión Nacional de Honduras'),
    ('EE.UU. anuncia unos US$300 millones de la Cuenta del Milenio para Honduras', 'Revista SUMMA'),
    ('Peligrosa tormenta invernal afecta a gran parte de EEUU y complica viajes navideños', 'Proceso Digital'),
    ('Trump dice que «no hay un plan inmediato» sobre Irán tras su reunión con Eisenkot', 'Proceso Digital'),
    ('«Es muy difícil estar lejos», la vida de los migrantes mexicanos tras deportación de EEUU', 'Proceso Digital'),
    ('‘You Can See Everything’, la delgada línea entre realidad y ficción que arrasa en EEUU', 'Proceso Digital'),
    ('Trump y Eisenkot se olvidan de Netanyahu y definen lazos de cooperación', 'TuNota'),
]
when = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
ROWS = [{'title': t, 'source': o, 'url': 'https://paper%d.hn/x' % i, 'published': when, 'feed_type': 'google_news',
         'language': 'es'} for i, (t, o) in enumerate(NEWS)]


def scan(home):
    t = HN.tracker
    STORE.clear()
    for f in ('fetch_rss', 'fetch_gdelt', 'fetch_newsapi', 'fetch_brave', 'fetch_social'):
        setattr(t, f, lambda *a, **k: [])
    t.fetch_google = lambda: [dict(r) for r in ROWS]
    t.actors['russia_honduras']['requires_home'] = home
    with contextlib.redirect_stdout(io.StringIO()):
        return t._scan(7)


assert HN.ACTORS['russia_honduras'].get('requires_home') is True
old, new = scan(False), scan(True)
line = lambda r, a='russia_honduras': r['actor_summaries'][a]
print('   Honduras L%d -> L%d | Russia line: %d stories, %s -> %d stories, %s' % (
    old['theatre_level'], new['theatre_level'], line(old)['article_count'], line(old)['level'],
    line(new)['article_count'], line(new)['level']))
assert old['theatre_level'] == new['theatre_level'] == 2
assert old['vector_levels'] == new['vector_levels'], (old['vector_levels'], new['vector_levels'])
for a in old['actor_summaries']:
    if a != 'russia_honduras':
        assert line(old, a) == line(new, a), a
titles = [x['title'] for x in line(new)['top_articles']]
assert titles and all('ondur' in t for t in titles), titles
print('ok  the Russia line keeps only stories about Honduras, and no level moves')

got = level_reasons.build('honduras', new, 2, 'Honduras')
print('   ' + got['reason'])
assert 'Ucrania' not in got['text'] and got['level'] == 2
for t in ('Rusia lanza intensos ataques rusos antes de tregua navide\u00f1a en Ucrania', 'Zelenski advierte de un ataque masivo'):
    assert not level_reasons._about('honduras', level_reasons._fold(t)), t
assert level_reasons._about('honduras', level_reasons._fold('Rusia ha reclutado al menos 60 hondure\u00f1os para la guerra en Ucrania'))
print('ok  a story about Ukraine alone is not a reason for Honduras')
