"""python3 tests/test_us_ripples.py -- US events only, and ripples from abroad.
No network, no store, no web framework."""
import contextlib
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# The stubs and feeds of the 7-day test, without its checks.
exec(compile(open(os.path.join(HERE, 'test_us_news_window.py'), encoding='utf-8').read().split('# 1. The date')[0]
             .replace('__file__', repr(os.path.join(HERE, 'x.py'))), 'stubs', 'exec'))
import us_ripples as R

# 1. Every headline in the list: where it happened, the ripple, the real effect.
seen = 0
for row in open(os.path.join(HERE, 'us_ripple_headlines.tsv'), encoding='utf-8'):
    if row.startswith('#') or not row.strip():
        continue
    where, phrase, country, effect, site, head = row.rstrip('\n').split('\t')
    seen += 1
    a = {'title': head, 'link': 'https://%s/x' % site,
         'source': {'t.me': 'Telegram @x', 'bsky.app': 'Bluesky @x'}.get(site, 'GDELT/' + site)}
    check('place: ' + head[:70], R.place_of(a, None if phrase == '-' else phrase) == where)
    ev = R._event(a)
    check('ripple: ' + head[:70], (ev[0], ev[4]) == (country, effect == 'y') if ev else country == '-')
check('list was read', seen > 100)


def story(head, site, **kw):
    return dict({'title': head, 'link': 'https://www.%s/a' % site, 'source': 'GDELT/' + site}, **kw)


# 2. Points: two news outlets, a real effect, and a cap.
one = [story('US strikes on Cuba hit drone sites', 'thehill.com')]
two = one + [story('Trump orders strikes on Cuba', 'axios.com')]
check('one outlet: a line, no points', len(R.ripples(one)) == 1 and R.points(R.ripples(one)) == 0)
check('two outlets: points', R.points(R.ripples(two)) == R.POINTS_EACH)
check('one paper, two sources', R.points(R.ripples(one + [dict(one[0], source='The Hill', link='https://thehill.com/b')])) == 0)
post = {'title': 'US strikes on Cuba hit drone sites', 'link': 'https://t.me/x/1', 'source': 'Telegram @x', 'source_type': 'telegram'}
check('a post is not an outlet', R.points(R.ripples(one + [post])) == 0 and R.ripples([post]) == [])
check('the outlet is shown, not the post', R.ripples([post, one[0]])[0]['post'] is False)
check('threats add nothing', R.points(R.ripples([story('Trump says US may strike Cuba', 'a.com'), story('US could strike Cuba, aides say', 'b.com')])) == 0)
many = [story('US airstrikes in %s kill ten' % c, s) for c in ('Cuba', 'Iran', 'Iraq', 'Syria', 'Venezuela', 'Yemen') for s in ('a.com', 'b.com')]
check('cap', R.points(R.ripples(many)) == R.POINTS_CAP and len(R.ripples(many)) == R.MAX_LINES)
check('model ripple', R.ripples([story('Riots in Tel Aviv against the government', 'cbsnews.com')])[0]['why'].endswith('US decisions on the war with Iran.'))
advert = dict(post, title='\u26a1Riots in Tel Aviv against the government of Israel\n\n\U0001F4A7 Casino.example the best +18')
check('no advert, no emoji', R.headline_of(advert) == 'Riots in Tel Aviv against the government of Israel' and R.label_of(advert) == 'Telegram @x')
for bad_input in ({}, {'title': None}, {'title': '', 'link': None, 'source': None}, {'title': 5, 'source': {'name': None}}):
    check('odd input', R.place_of(bad_input) in ('us', 'abroad', 'unknown') and R.ripples([bad_input]) == [])

# 2b. The headline shown tells an act, and a typed reason never disagrees with the live US-Iran state.
talk, act = story('Trump says no more attacks on Cuba planned', 'a.com'), story('Drones hit a Cuban air base', 'b.com')
check('act before talk', R.ripples([talk, act])[0]['headline'] == act['title'])
when = lambda hours: (NOW - timedelta(hours=hours)).isoformat()
war = {'state': 'strikes', 'headline': 'No US-Iran ceasefire holds, and limited attacks go on.', 'ts': when(4)}
truce = {'state': 'ceasefire', 'headline': 'The US-Iran ceasefire holds, day 9.', 'ts': when(4)}
iran, israel = story('Iran missiles hit tanker port', 'a.com'), story('Riots in Tel Aviv against the government', 'a.com')
check('live state first', R.ripples([iran], war)[0]['why'].startswith(war['headline'] + ' New attacks'))
check('old state is not used', R.ripples([iran], dict(war, ts=when(80)))[0]['why'].startswith('New attacks'))
check('no state', R.ripples([iran], {})[0]['why'].startswith('New attacks') and R.ripples([iran], {'ts': 5})[0]['why'].startswith('New attacks'))
check('truce: no typed war', R.ripples([israel], truce)[0]['why'].endswith('US decisions on Iran.') and R.ripples([iran], truce)[0]['why'].startswith(truce['headline']))

# 3. Every reason is short, whole and plain.
whys = {w for kinds in R.LINKS.values() for w in kinds.values()} | {R._US_TOUCHED_WHY}
for w in whys:
    check('reason: ' + w, w.endswith('.') and '%' not in w and all(len(x.split()) <= 20 for x in re.split(r'(?<=\.)\s', w)))
# India's states, cities and courts. The first is live from Dec 31 2026, counted as a US protest.
for head, phrase, where in (
        ("Peaceful Dissent Isn't Indiscipline: Telangana High Court Modifies Osmania University's Blanket Ban On Protests Inside Campus", 'protests in', 'abroad'),
        ('Farmers block highways in Punjab as protests spread', 'protests', 'abroad'), ('Karnataka High Court order on hijab ignored, students say', 'court order', 'abroad'),
        ('Power outage hits Chennai after cyclone', 'power outage', 'abroad'), ('Manipur: 5 dead after shooting at market', 'shooting at', 'abroad'),
        ('Protests in Columbia University as high court hears campus case', 'protests in', 'us'),
        ('High court lets Trump end protections for migrants', 'high court', 'us'), ('Indianapolis: 5 dead after shooting at market', 'shooting at', 'us')):
    got = R.place_of({'title': head, 'link': 'https://www.livelaw.in/x'}, phrase)
    check('India: %s (%s)' % (head[:60], got), got == where)

# The flags in a post say where. The first is live from Dec 31 2026, counted as a US power failure.
RU, UA, US, IL, MX = ('\U0001F1F7\U0001F1FA', '\U0001F1FA\U0001F1E6', '\U0001F1FA\U0001F1F8', '\U0001F1EE\U0001F1F1', '\U0001F1F2\U0001F1FD')
for head, phrase, where, post in (
        (RU + UA + '\u26A1\uFE0F \u2014 emergency power outages in kiev city and the kiev region are active again. @IntelSlava', 'power outages', 'abroad', True),
        (IL + ' Shooting at a synagogue, several wounded', 'shooting at', 'abroad', True),
        (US + ' Shooting at a mall, several wounded', 'shooting at', 'unknown', True), (US + IL + ' Protests in several cities tonight', 'protests in', 'unknown', True),
        (RU + US + ' Power outages spread after cyberattack', 'power outages', 'unknown', True),
        (IL + ' Shooting at a synagogue in Pittsburgh, several wounded', 'shooting at', 'us', True), (MX + ' FBI: shooting at a mall was cartel work', 'shooting at', 'us', True),
        ('Emergency power outages are active again', 'power outages', 'unknown', True), (IL + ' Shooting at a synagogue, several wounded', 'shooting at', 'unknown', False)):
    story = dict({'title': head, 'link': 'https://t.me/x/1' if post else 'https://example.com/x', 'source': 'Telegram @x' if post else 'GDELT/example.com'}, **({'source_type': 'telegram'} if post else {}))
    got = R.place_of(story, phrase)
    check('flags: %s (%s)' % (head[:60], got), got == where)

check('reasons are for places we can read', set(R.LINKS) <= set(R._WORLD))

# 4. A whole scan, off and on.
U.US_STABILITY_RSS = [('Haaretz', 'scan'), ('Axios', 'scan2')]
heads = ['Riots in Tel Aviv against the government', 'Malawians want fuel, forex and cabinet reshuffle', 'Riots in Baltimore after a verdict',
         'US strikes on Cuba hit drone sites', 'Isolated mass shooting, police say']
FEEDS['scan'] = RSS % ''.join(ITEM % (h, i, '<pubDate>%s</pubDate>' % ago(1)) for i, h in enumerate(heads)).replace('x.test', 'haaretz.com')
FEEDS['scan2'] = RSS % (ITEM % ('Trump orders strikes on Cuba', 9, '<pubDate>%s</pubDate>' % ago(1))).replace('x.test', 'axios.com')
U.time.sleep = lambda *_a: None
U._redis_get = lambda key: {'fingerprint:us:current': {'us_dhs_enforcement_score': 90},
                            'rhetoric:us:latest': {'cross_theater_fps': {'iran': {'us_iran_state': truce}}}}.get(key)
U._redis_set = lambda key, value, ttl_seconds=0: True


def scan(live, window=False):
    U.RIPPLES_LIVE, U.NEWS_WINDOW_LIVE = live, window
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        r = U.run_stability_scan()
    return r, [x.split('): ', 1)[1] for x in said.getvalue().splitlines() if 'US events only (' in x], said.getvalue()


off, log_off, _ = scan(False)
on, log_on, _ = scan(True)
unrest = lambda r: (r['dimensions']['civil_social']['category_data'].get('civil_unrest') or {}).get('count', 0)
check('off: as before', unrest(off) == 2 and off['ripples'] is None and 'cabinet_churn' in off['dimensions']['political_cohesion']['category_data'])
check('on: US only', unrest(on) == 1 and on['dimensions']['political_cohesion']['category_data'] == {})
check('on: no place stays', on['dimensions']['civil_social']['category_data']['mass_casualty']['count'] == 1)
check('on: lines', [x['place'] for x in on['ripples']['lines']] == ['Cuba', 'Israel'] and on['ripples']['points'] == 2)
check('on: points on the total only', on['composite']['ripple_points'] == 2 and 'ripple_points' not in off['composite'])
check('live state reaches the page', on['ripples']['lines'][1]['why'].endswith('US decisions on Iran.'))
check('stories read stays', on['articles_scanned'] == off['articles_scanned'] == 6)
check('both logs say the same', log_off == log_on and log_off[0].startswith('score %s ' % off['composite']['raw_score']))
check('log: after', 'before, %s %s after' % (on['composite']['raw_score'], on['composite']['band']['label']) in log_off[0])
check('log: names', any('abroad, not counted: cabinet_churn' in x for x in log_off) and any('place not clear' in x and 'Isolated' in x for x in log_off))
both, _, text = scan(True, True)
check('with the 7-day limit', both['window_days'] == 7 and both['ripples']['points'] == 2
      and 'score %s ' % both['composite']['raw_score'] in [x for x in text.splitlines() if '7-day limit (on): score' in x][0])


def _refuse_split(*_a):
    raise RuntimeError('x')


real, U.split_by_place = U.split_by_place, _refuse_split
broken, _, _ = scan(True)
U.split_by_place = real
check('fails open', unrest(broken) == 2 and broken['ripples'] is None)

print('FAILED: %s' % bad if bad else 'ok')
sys.exit(1 if bad else 0)
