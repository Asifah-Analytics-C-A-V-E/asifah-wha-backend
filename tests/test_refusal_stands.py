"""Jan 1 2027: a feed that refuses the US stability page is asked once per scan, and
never again under another browser's name. No network."""
import contextlib
import io
import os
import sys
import types

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
for k in list(os.environ):
    if 'REDIS' in k:
        os.environ.pop(k)

trap = types.ModuleType('curl_cffi')
trap.requests = types.SimpleNamespace(get=lambda *a, **k: (_ for _ in ()).throw(AssertionError('posed as a browser')))
sys.modules['curl_cffi'] = trap

with contextlib.redirect_stdout(io.StringIO()):
    import us_stability as U

OK = True


def check(name, got, want):
    global OK
    good = got == want
    OK &= good
    print('%s %s%s' % ('PASS' if good else 'FAIL', name, '' if good else ': got %r, want %r' % (got, want)))


class Page:
    def __init__(self, code, text=''):
        self.status_code, self.text, self.content = code, text, text.encode()


FEED = ('<?xml version="1.0"?><rss version="2.0"><channel><item><title>A</title><link>https://x.example/a</link>'
        '<pubDate>Fri, 01 Jan 2027 10:00:00 GMT</pubDate></item></channel></rss>')


def fetch(page):
    asked, said = [], io.StringIO()
    U.requests.get, old = (lambda url, **k: asked.append(k.get('headers')) or page), U.requests.get
    U.time.sleep, nap = (lambda *a: None), U.time.sleep
    try:
        with contextlib.redirect_stdout(said):
            got = U._fetch_rss('Some Paper', 'https://paper.example/rss')
    finally:
        U.requests.get, U.time.sleep = old, nap
    return got, len(asked), said.getvalue()


for code in (403, 401, 429, 503):
    got, n, said = fetch(Page(code))
    check('HTTP %d: one request, nothing read, and the log says so' % code, (got, n, 'HTTP %d' % code in said), ([], 1, True))
got, n, _ = fetch(Page(200, FEED))
check('a feed that answers is read as before', ([a['title'] for a in got], n), (['A'], 1))

names = [n for n, _ in U.US_STABILITY_RSS]
check('the three that refuse are out', [n for n in ('Politico', 'FEMA News', 'Guardian US') if n in names], [])
check('the outlets that answer stay', [n for n in ('NPR National', 'NYT US', 'Axios', 'BBC US & Canada', 'CISA Alerts')
                                        if n not in names], [])
with open(os.path.join(HERE, 'requirements.txt'), encoding='utf-8') as fh:
    check('the package that posed as a browser is gone', 'curl_cffi' in fh.read(), False)

print('ALL PASSED' if OK else 'SOME FAILED')
sys.exit(0 if OK else 1)
