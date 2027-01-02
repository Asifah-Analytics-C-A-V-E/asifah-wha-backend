"""Run: python tests/test_who_denounces.py   (no network, no Redis)
On Jan 2 2027 the Africa page named the FRN as the attacker. The headline said that the FRN denounces attacks.
This server has the same code, so "El ELN denuncia ataques" named the ELN."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.dont_write_bytecode = True
import level_reasons as L


def say(slug, title):
    h = L._fold(title)
    who = next((n for rx, n in L._WHO.get(slug, ()) if rx.search(h)), '')
    return L._event('attack', slug, h, who, L._C[slug][0])


# 1. The one that denounces, condemns, reports, suffers or repels an attack is never named as the attacker.
for title in ("El ELN denuncia ataques del Ejército en Catatumbo", "ELN condena ataque en Arauca",
              "ELN guerrillas report army attack in Arauca", "ELN guerrillas denounce army attack in Arauca",
              "ELN sufre ataque en Catatumbo", "ELN repels army attack in Arauca"):
    assert 'ELN' not in say('colombia', title), (title, say('colombia', title))

# 2. A headline that says who attacked still names the attacker, also when others report or condemn it.
NEAR = ' Arauca, near Venezuela this week.'
assert say('colombia', "ELN attacks police station in Arauca") == 'The ELN guerrillas attacked' + NEAR
assert say('colombia', "ELN attacks police station in Arauca, UN condemns violence") == 'The ELN guerrillas attacked' + NEAR
assert say('colombia', "ELN mata a 12 soldados en Arauca") == 'The ELN guerrillas killed 12 soldiers in' + NEAR
assert say('colombia', "Clan del Golfo attacks Cucuta, army reports").startswith('The Clan del Golfo attacked')

print('ok')
