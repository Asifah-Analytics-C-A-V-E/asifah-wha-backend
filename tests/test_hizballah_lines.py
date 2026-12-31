"""The four Latin American lines on the Hizballah wheel: a lit line shows a headline, its outlet and its link,
and the country's own read keeps its level. Run: python3 tests/test_hizballah_lines.py  (No network.)
Lines marked REAL are published headlines; their dates are set by the test."""
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import hizballah_latam as h

NOW = datetime.now(timezone.utc)


def art(title, outlet, n=1, days=1):
    return {'title': '%s - %s' % (title, outlet), 'outlet': outlet, 'description': '%s  %s' % (title, outlet), 'url': 'https://news.google.com/rss/articles/%d' % n,
            'published': (NOW - timedelta(days=days)).strftime('%a, %d %b %Y %H:%M:%S GMT'), 'source': 'news.google.com', 'feed_type': 'rss', 'lang': 'en'}


def scan(arts, node=None):
    keys = {}
    with mock.patch.object(h, 'fetch_articles', lambda: (arts, 12)), mock.patch.object(h, '_redis_get', lambda k: node if k == h.VZ_NODE_KEY else None), \
            mock.patch.object(h, '_redis_set', lambda k, v, *a, **kw: keys.__setitem__(k, v) or True):
        return h.scan(), keys


ARREST = 'Polícia Federal prende no RJ terceiro suspeito de ligação com Hezbollah no Brasil, preso no aeroporto'
NODE = {'level': 2, 'lane': 'single_source', 'sentence': 'One outlet reports Hizballah activity tied to Venezuela -- not yet corroborated.',
        'items': [{'title': 'Venezuela expels men linked to Hezbollah from Margarita', 'outlet': 'el nacional', 'url': 'https://elnacional.example/1', 'lane': 'reported', 'published': (NOW - timedelta(days=1)).isoformat()}]}


class Lines(unittest.TestCase):
    def test_one_outlet(self):
        payload, keys = scan([art(ARREST, 'CNN Brasil', 7)])            # REAL, shortened
        got = keys['spoke:hizballah:brazil']
        self.assertEqual((got['level'], got['signal_url']), (2, 'https://news.google.com/rss/articles/7'))
        self.assertTrue(got['top_signal'].startswith('Brazil: "Polícia Federal prende'))
        self.assertTrue(got['top_signal'].endswith('(CNN Brasil)'))
        self.assertEqual(got['plain'], 'One outlet reports arrests, charges or extraditions, not yet corroborated.')
        self.assertEqual(payload['countries']['brazil']['level'], 2)
        self.assertNotIn('_reports', payload['countries']['brazil'])
        self.assertNotIn('_says', keys[h.READ_KEY % 'brazil'])

    def test_two_outlets_quote_the_event_that_set_the_level(self):
        rows = [art('Hezbollah in Brazil: a long history', 'Dialogo', i, 2) for i in range(1, 8)]
        rows += [art('Brazil: two men arrested over ties to Hezbollah', 'Reuters', 21), art('Brazil police arrest Hezbollah suspects', 'AP', 22, 2)]
        payload, keys = scan(rows)
        got = keys['spoke:hizballah:brazil']
        self.assertEqual(got['level'], 3)
        self.assertEqual(got['top_signal'], 'Brazil: "two men arrested over ties to Hezbollah" (Reuters)')
        self.assertTrue(got['plain'].startswith('2 separate outlets report arrests'), got['plain'])

    def test_venezuela_quotes_the_node_that_set_its_level(self):
        _, keys = scan([], NODE)
        got = keys['spoke:hizballah:venezuela']
        self.assertEqual((got['level'], got['signal_url']), (2, 'https://elnacional.example/1'))
        self.assertIn('Venezuela expels men linked to Hezbollah', got['top_signal'])
        self.assertIn('ne outlet reports Hizballah activity', got['plain'])

    def test_no_headline_holds_the_line_and_not_the_read(self):
        payload, keys = scan([], dict(NODE, items=[]))
        self.assertEqual(keys['spoke:hizballah:venezuela']['level'], 1)
        self.assertEqual(payload['countries']['venezuela']['level'], 2)
        self.assertEqual(keys[h.READ_KEY % 'venezuela']['level'], 2)

    def test_quiet(self):
        _, keys = scan([])
        self.assertEqual({keys['spoke:hizballah:' + c]['level'] for c in h.SPOKE_COUNTRIES}, {0})


if __name__ == '__main__':
    unittest.main()
