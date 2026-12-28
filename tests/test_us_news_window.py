"""python3 tests/test_us_news_window.py -- the 7-day limit on the US stability page.
No network, no store, no web framework."""
import contextlib
import io
import os
import sys
import types
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class _Answer:
    def __init__(self, text):
        self.status_code, self.text, self.content = 200, text, text.encode('utf-8')


FEEDS = {}
STORED = {}


def _get(url, **_kw):
    if url not in FEEDS:
        raise RuntimeError('no network in this test: ' + url)
    return _Answer(FEEDS[url])


def _refuse(*_a, **_kw):
    raise RuntimeError('no network in this test')


sys.modules['requests'] = types.SimpleNamespace(get=_get, post=_refuse, exceptions=types.SimpleNamespace(RequestException=Exception))
for name in ('flask', 'curl_cffi', 'bluesky_signals_wha', 'telegram_signals_wha', 'reddit_signals_us',
             'newsapi_gateway', 'gdelt_gateway', 'economic_indicators_us', 'us_government_composition'):
    sys.modules[name] = None        # an import of it fails, as it does when it is not installed

with contextlib.redirect_stdout(io.StringIO()):
    import us_stability as U

NOW = datetime.now(timezone.utc)
bad = []


def check(name, ok):
    if not ok:
        bad.append(name)


def ago(days):
    return format_datetime(NOW - timedelta(days=days))


RSS = '<rss version="2.0"><channel><title>x</title>%s</channel></rss>'
ITEM = '<item><title>%s</title><link>https://x.test/%s</link><description>A bridge collapse in the summary</description>%s</item>'
ATOM = ('<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Atom story</title><link href="https://x.test/a"/>'
        '<published>%s</published><updated>%s</updated></entry></feed>')

# 1. The date of a story is read, in RSS and in Atom. The summary stays unread, as before.
FEEDS['u1'] = RSS % (ITEM % ('Old', 1, '<pubDate>%s</pubDate>' % ago(40)) + ITEM % ('Undated', 2, ''))
FEEDS['u2'] = ATOM % ((NOW - timedelta(days=30)).isoformat(), NOW.isoformat())
with contextlib.redirect_stdout(io.StringIO()):
    got, atom = U._fetch_rss('T', 'u1'), U._fetch_rss('T', 'u2')
check('rss date read', got[0]['published'] == ago(40))
check('no date stays empty', got[1]['published'] == '')
check('summary not read', got[0]['description'] == '')
check('atom: published before updated', U._story_date(atom[0]).date() == (NOW - timedelta(days=30)).date())

# 2. Every kind of date that the sources send.
for text, day in [('Mon, 21 Dec 2026 11:00:00 +0000', '2026-12-21'), ('Mon, 21 Dec 2026 11:00:00 GMT', '2026-12-21'),
                  ('Mon, 21 Dec 2026 11:00:00 EST', '2026-12-21'), ('Mon, 21 Dec 26 12:00:00 +0000', '2026-12-21'),
                  ('2026-12-21T11:00:00Z', '2026-12-21'), ('20261221T110000Z', '2026-12-21'),
                  ('2026-12-21T11:00:00.123456+00:00', '2026-12-21')]:
    d = U._story_date({'published': text})
    check('date ' + text, d is not None and d.tzinfo is not None and d.date().isoformat() == day)
for text in ('', None, 'soon', '3 days ago'):
    check('no date %r' % (text,), U._story_date({'published': text}) is None)

# 3. The limit: 7 days and one day for time zones; no date stays; a look back at the year goes.
stories = [{'title': 'New', 'published': ago(1)}, {'title': 'Edge', 'published': ago(7.9)},
           {'title': 'Old', 'published': ago(8.1)}, {'title': 'Undated', 'published': ''},
           {'title': 'Year in review: the biggest stories of 2026', 'published': ago(1)}]
kept, out, why = U.hold_to_window(stories)
check('kept', [a['title'] for a in kept] == ['New', 'Edge', 'Undated'])
check('left out', [a['title'][:4] for a in out] == ['Old', 'Year'])
check('why', why == {'too_old': 1, 'look_back': 1, 'no_date_kept': 1})

# 4. A whole scan, with the limit off and on. Two old counted stories, one new.
U.US_STABILITY_RSS = [('T', 'scan')]
FEEDS['scan'] = RSS % (
    ITEM % ('Mass shooting at a mall in Ohio', 1, '<pubDate>%s</pubDate>' % ago(20)) +
    ITEM % ('Ransomware attack hits Texas hospitals', 2, '<pubDate>%s</pubDate>' % ago(90)) +
    ITEM % ('Mass shooting at a school in Iowa', 3, '<pubDate>%s</pubDate>' % ago(2)))
U.time.sleep = lambda *_a: None
U._redis_get = lambda key: {'us_dhs_enforcement_score': 90} if key == 'fingerprint:us:current' else None
U._redis_set = lambda key, value, ttl_seconds=0: STORED.setdefault(key, []).append(value) or True


def scan(live):
    U.NEWS_WINDOW_LIVE = live
    STORED.clear()
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        r = U.run_stability_scan()
    return r, said.getvalue(), {k: len(v) for k, v in STORED.items()}


off, log_off, wrote_off = scan(False)
on, log_on, wrote_on = scan(True)
check('off: page as before', off['articles_scanned'] == 3 and off['window_days'] is None
      and off['dimensions']['civil_social']['category_data']['mass_casualty']['count'] == 2
      and 'cyber_events' in off['dimensions']['cyber_infrastructure']['category_data'])
check('on: this week only', on['articles_scanned'] == 1 and on['window_days'] == 7
      and on['dimensions']['civil_social']['category_data']['mass_casualty']['count'] == 1
      and on['dimensions']['cyber_infrastructure']['category_data'] == {})
check('on: says what was left out', on['coverage']['left_out'] == {'too_old': 2, 'look_back': 0, 'no_date_kept': 0})
check('rhetoric points added once', on['dimensions']['civil_social']['score'] == 32 and off['dimensions']['civil_social']['score'] == 44)
check('the count stores nothing', wrote_off == wrote_on and set(wrote_off.values()) == {1})


def lines(log):
    return [x.split('): ', 1)[1] for x in log.splitlines() if '7-day limit (' in x]


check('both logs say the same', lines(log_off) == lines(log_on) and len(lines(log_off)) > 6)
check('log: totals', any(x.startswith('3 stories, 1 with the limit (too old 2') for x in lines(log_off)))
check('log: score', 'score %s %s without, %s %s with it' % (
    off['composite']['raw_score'], off['composite']['band']['label'],
    on['composite']['raw_score'], on['composite']['band']['label']) in lines(log_off))
check('log: names', any(x.startswith('left out of cyber_events') and 'Texas hospitals' in x for x in lines(log_off))
      and any(x.startswith('still counted in mass_casualty') and 'Iowa' in x for x in lines(log_off)))

# 5. If the limit itself fails, the scan goes on with every story and the page claims no window.
real, U.hold_to_window = U.hold_to_window, _refuse
broken, _, _ = scan(True)
U.hold_to_window = real
check('fails open', broken['articles_scanned'] == 3 and broken['window_days'] is None)

print('FAILED: %s' % bad if bad else 'ok')
sys.exit(1 if bad else 0)
