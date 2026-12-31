"""Texts about who leads Cuba, and about the contact with Washington (December 31, 2026).
Text only: the last part compares every red line's words and level inputs with the version before.
Run: python tests/test_cuba_leadership_texts.py"""
import contextlib
import io
import os
import sys
import threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
threading.Thread.start = lambda self: None
with contextlib.redirect_stdout(io.StringIO()):
    import cuba_signal_interpreter as I
    import cuba_us_ties as T
    import principal_cadence as P
fails = []


def check(name, ok, got=''):
    print(('ok   ' if ok else 'FAIL ') + name + ('' if ok else '  -> %s' % (got,)))
    if not ok:
        fails.append(name)


line = {r['id']: r for r in I.RED_LINES}
us, lead = I.MEANINGS['us_pressure']['plain'], line['regime_succession']['plain']

print('Talks with Washington')
check('no text says that the talks have stalled since December 16', 'Dec 16' not in us and 'stalled' not in us, us)
check('the phone call is dated and has a source', 'CBS News, December 30, 2026' in us, us)
check('and Havana\'s own words stand beside it', 'no formal negotiation' in us, us)
src = open(os.path.join(ROOT, 'cuba_signal_interpreter.py'), encoding='utf-8').read()
check('no old "no dialogue" line is left', 'no dialogue' not in src)
ties = open(os.path.join(ROOT, 'cuba_us_ties.py'), encoding='utf-8').read()
check('a break in ties is not called the end of all contact', 'direct channel' not in ties and ties.count('Calls between officials can go on.') == 2)

print('\nThe strike')
plain = line['us_direct_military_action']['plain']
check('1961, not 1962, and dated', '1962' not in plain and '1961' in plain and 'December 28, 2026' in plain, plain)

print('\nIf the president leaves')
check('the page names the path that the constitution sets', 'vice president' in lead and 'Article 131' in lead and 'National Assembly' in lead, lead)
check('and says that the party chooses separately', 'party picks its own leader' in lead.lower(), lead)

print('\nHow often the news names a leader')
who = P.CUBA_PROFILE['principals']
check('no leader on the list has died', not any('Callejas' in p['name'] for p in who.values()), who)
check('GAESA reads its present head', who['lopez_callejas']['name'] == 'Ania Guillermina Lastres')
check('the saved record keeps its keys', sorted(who) == ['diaz_canel', 'lopez_callejas', 'marrero', 'raul_castro'], sorted(who))
hist = [{'corpus_probe': 100, 'appearances': {k: 3 if i % 3 else 0 for k in who}} for i in range(1, 41)]
P.read_history = lambda country, limit=P.HISTORY_CAP: hist
r = P.compute_cadence('cuba')
raul = next(p for p in r['principals'] if p['id'] == 'raul_castro')
check('a leader in the news is not said to have appeared', 'appear' not in raul['assessment'] and 'named this leader' in raul['assessment'], raul['assessment'])
check('the summary says what the count cannot show', 'does not show that they were seen in public' in r['prose'], r['prose'])
check('the reading is the same as before', r['band'] == 'normal' and r['flagged_count'] == 0, r['band'])

print('\nNothing that sets a level has changed')
phrases = {'us_direct_military_action': 10, 'regime_succession': 7}
for rid, n in phrases.items():
    check('%s: %d phrases, severity 3' % (rid, n), len(line[rid]['phrases']) == n and line[rid]['severity'] == 3, line[rid]['phrases'])

print('\nall passed' if not fails else '\nFAILED: %s' % fails)
sys.exit(bool(fails))
