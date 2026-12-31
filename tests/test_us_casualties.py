"""python3 tests/test_us_casualties.py -- a mass casualty event needs people killed or hurt.
No network, no store, no web framework."""
import contextlib
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'test_us_news_window.py'), encoding='utf-8').read().split('# 1. The date')[0]
exec(compile(src, os.path.join(HERE, 'test_us_news_window.py'), 'exec'))
import us_casualties as C

rows = [r.rstrip('\n').split('\t') for r in open(os.path.join(HERE, 'us_casualty_headlines.tsv'), encoding='utf-8') if r.strip() and r[0] != '#']
for want, head in rows:
    check(head[:80], C.people_hurt({'title': head}) == (want == 'y'))
check('list was read', len(rows) > 50)

# The headline decides first, then the summary.
check('summary tells of the hurt', C.people_hurt({'title': 'Shooting at Ohio mall', 'description': 'Police say two people were hurt.'}))
check('a false headline stays false', not C.people_hurt({'title': 'Active shooter report was a hoax', 'description': 'A 2018 shooting killed ten.'}))
check('odd input', not any(C.people_hurt(a) for a in ({}, {'title': None}, {'title': 5, 'description': None})))


def count(heads, phrase='mass_casualty'):
    found = U._detect_signals([{'title': h} for h in heads], U.CIVIL_SOCIAL_KEYWORDS)
    return sum(m['category'] == phrase for m in found)


# The page's count, and nothing else on the page.
check('the count', count(['6 People Are Injured in Shooting at Sikh Temple in California',
                          'Mauston police respond to false active shooter report at Festival Foods']) == 1)
check('other counts stay', count(['Riots in Baltimore after hoax'], 'civil_unrest') == 1)
said = io.StringIO()
with contextlib.redirect_stdout(said):
    U._log_nobody_hurt([{'title': 'False active shooter report in Ohio', 'source': 'x'}, {'title': 'Rain in Ohio'}])
check('the log names it', '1 stories left out' in said.getvalue() and 'False active shooter report' in said.getvalue())
rule = C.people_hurt
C.people_hurt = lambda a: 1 / 0
check('if the rule fails, it counts as before', count(['False active shooter report']) == 1)
C.people_hurt = rule

# A newsletter's list of links still counts, but a report is shown before it (us_ripples.is_link_list).
lead = U.score_civil_social([{'title': 'Top Links 12 Riots in Baltimore. Pricey London.'}, {'title': 'Riots in Baltimore spread'}], {})['category_data']['civil_unrest']
check('the list still counts', lead['count'] == 2)
check('the report is shown first', lead['sample_articles'][0]['title'] == 'Riots in Baltimore spread')

print('FAILED: %s' % bad if bad else 'ok')
sys.exit(1 if bad else 0)
