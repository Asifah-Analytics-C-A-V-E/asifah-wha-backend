"""Fighting that a headline names in passing did not happen at the headline's place (level_reasons.py, Dec 28 2026).
"Royal Air Maroc keeps its Bamako flights despite the jihadist offensive" became "Fighting broke out in Bamako this week".
Run: python tests/test_place_of_fighting.py. No network."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import level_reasons as L
fails = []


def say(slug, t):
    return (L._find(slug, {'top_articles': [{'title': t, 'source': 'Reuters'}]}, 4) or {}).get('say', '')


def check(name, ok, got):
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else '  -> ' + got))
    if not ok:
        fails.append(name)


for slug, place, t in (
        ('colombia', 'Bogot', 'Lufthansa keeps Bogota flights despite rebel offensive in Colombia'),
        ('colombia', 'Bogot', 'Airline halts flights to Bogota after rebel attacks in Colombia'),
        ('colombia', 'Bogot', 'Aerolínea mantiene vuelos a Bogotá pese a los combates con la guerrilla armada en Colombia'),
        ('colombia', 'Bogot', 'Bogota hosts film festival despite fighting between army and rebels'),
        ('haiti', 'Port-au-Prince', 'American Airlines flights to Port-au-Prince stay halted after gunmen attack in Haiti'),
        ('haiti', 'Port-au-Prince', 'Port-au-Prince reopens schools despite clashes between gangs and police forces')):
    got = say(slug, t)
    check('no fighting there: ' + t, place not in got, got)
for slug, want, t in (
        ('colombia', 'Catatumbo', 'Clashes between army and rebels in Catatumbo, Colombia, despite truce'),
        ('colombia', 'Catatumbo', 'Combates entre el ejército y disidencias en Catatumbo pese a la tregua'),
        ('haiti', 'Port-au-Prince', 'Fighting between armed men and police forces in Port-au-Prince, Haiti'),
        ('haiti', '', 'Gunmen attack airport in Port-au-Prince, Haiti')):
    got = say(slug, t)
    check('fighting is still told: ' + t, bool(got) and want in got, got)
print('\n%d failed' % len(fails) if fails else '\nall passed')
sys.exit(1 if fails else 0)
