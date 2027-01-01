"""Run: python tests/test_migration_count.py   (no network)

Real headlines of late December 2026. The migration line listed word stems ('deport', 'migra'), but the engine
matches whole words, so most stories on deportations and remittances did not count."""
import contextlib
import copy
import io
import os
import sys
import threading
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.dont_write_bytecode = True
threading.Thread.start = lambda self: None
import wha_rhetoric_engine as E
import wha_migration_watch as W
import rhetoric_tracker_honduras as HN
import rhetoric_tracker_el_salvador as SV
import rhetoric_tracker_nicaragua as NI
import us_spokes

STORE = {}
E.redis_get = lambda k: STORE.get(k)
E.redis_set = lambda k, v, ttl_hours=13: STORE.__setitem__(k, v) or True
E.redis_lpush_trim = lambda *a, **k: True
us_spokes._cmd = lambda args: None
OLD = ['migra', 'deport', 'retornad', 'returnee', 'remesa', 'remittance', 'tps', 'protected status', 'caravan', 'caravana',
       'asylum', 'asilo', 'border', 'frontera']
HONDURAS = [
    'Honduras cierra 2026 con más de 54 mil migrantes deportados',
    'Más de 50 mil hondureños deportados en 2026, la mayoría desde EE. UU.',
    '¿Cuántos hondureños fueron deportados en 2026?',
    'Remesas frenan el colapso en Honduras; pero la inversión y el desarrollo no aparecen',
    'Honduras cerraría 2026 con casi 55 mil deportados de Estados Unidos',
    'Honduras se acerca a 38,000 deportados y el TPS pone en riesgo a 55,000 más',
    'Honduras registra un incremento del 33.7 % en deportaciones este año',
    'Deportaciones de hondureños aumentan 33,7 %',
    'DEPORTACIONES EN EE. UU. PONEN EN RIESGO LAS REMESAS QUE SOSTIENEN A MILES DE FAMILIAS HONDUREÑAS: CEPAL',
    'Regresan en tres vuelos: Aterriza primera aeronave con 44 hondureños deportados desde EEUU',
    'Deportaciones y fin del TPS marca el año de los migrantes hondureños',
]
SALVADOR = [
    'El posible retorno masivo de salvadoreños amenaza la estabilidad de la economía local por la alta dependencia de remesas, según un economista',
    'Deportaciones frenan el ritmo de las remesas en El Salvador',
    'El Salvador no tiene una política para reinsertar a posibles deportados del TPS en la economía',
    'Fin del TPS para El Salvador podría reducir remesas y elevar la presión sobre la economía del país, según experto',
    'Deportaciones masivas ponen en riesgo la economía de miles de familias de El Salvador',
    '“Tenemos miedo”: la incertidumbre del TPS golpea a los salvadoreños en EE. UU.',
    'Cancelación del TPS pone en riesgo a 170 mil salvadoreños y afectará el flujo de las remesas',
]
OTHER = ['Gobierno de Asfura cancela licencia ambiental del proyecto de c\xe1rcel en Islas del Cisne', 'Taiwan open to closer Honduras ties',
         'Bukele inaugura un hospital en San Salvador', 'El Salvador compra m\xe1s bitcoin']
OUTLETS = ('La Prensa', 'El Heraldo', 'Infobae', 'Proceso Digital', 'AFP')


def scan(mod, titles, gate):
    t = mod.tracker
    STORE.clear()
    for f in ('fetch_rss', 'fetch_gdelt', 'fetch_newsapi', 'fetch_brave', 'fetch_social'):
        setattr(t, f, lambda *a, **k: [])
    when = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    t.fetch_google = lambda: [{'title': x, 'source': OUTLETS[i % 5], 'url': 'https://p%d.example/%d' % (i % 5, i), 'published': when,
                               'feed_type': 'google_news', 'language': 'es'} for i, x in enumerate(titles)]
    t.actors['migration']['requires_any'] = gate
    with contextlib.redirect_stdout(io.StringIO()):
        return copy.deepcopy(t._scan(7))


for name, mod, heads in (('Honduras', HN, HONDURAS), ('El Salvador', SV, SALVADOR)):
    assert mod.ACTORS['migration']['requires_any'] is W.MOVING or list(mod.ACTORS['migration']['requires_any']) == W.MOVING
    counts = lambda ts: sum('migration' in mod.tracker.classify(mod.tracker.scrub(E.article_text({'title': t}))) for t in ts)
    assert counts(heads) == len(heads), (name, counts(heads))
    assert counts(OTHER) == 0, name
    old, new = scan(mod, heads + OTHER, OLD), scan(mod, heads + OTHER, W.MOVING)
    a, b = old['actor_summaries']['migration'], new['actor_summaries']['migration']
    print('   %s: migration %d stories, %s -> %d stories, %s; country L%d -> L%d' % (
        name, a['article_count'], a['level'], b['article_count'], b['level'], old['theatre_level'], new['theatre_level']))
    assert b['article_count'] > a['article_count']
    assert old['theatre_level'] == new['theatre_level'] == 2, name
print('ok  deportation and remittance stories count in Honduras and El Salvador, and no country level moves')
assert list(NI.ACTORS['migration']['requires_any']) == W.MOVING
print('ok  Nicaragua reads the same list')
