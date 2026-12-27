"""level_reasons.outlet(): the regional summary prints a paper's name, never raw code.
Some trackers save a source as {'name': ...}. No network. Run: python3 -m unittest tests.test_source_names"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import level_reasons as L  # noqa: E402


class SourceNames(unittest.TestCase):
    def test_a_source_saved_as_a_dict_prints_its_name(self):
        for name, want in (('El Nuevo Herald (Cuba, ES)', 'El Nuevo Herald'), ('Efecto Cocuyo (Indie)', 'Efecto Cocuyo'),
                           ('Granma (Official, EN)', 'Granma'), ('TeleSur (State)', 'TeleSur'), ('Reuters World', 'Reuters World'),
                           ('NewsAPI (Reuters)', 'Reuters'), ('Infobae (Cuba desk, ES)', 'Infobae')):
            self.assertEqual(L.outlet({'title': 'A headline', 'source': {'name': name}}), want)

    def test_a_feed_label_gives_way_to_the_paper(self):
        for label in ('Google News \u2014 Delcy', 'GDELT (spa)', 'Topical ES (blackout/scarcity/detention)'):
            self.assertEqual(L.outlet({'title': 'Apag\u00f3n en La Habana - Diario Las Am\u00e9ricas', 'source': {'name': label}}), 'Diario Las Am\u00e9ricas')
            self.assertEqual(L.outlet({'title': 'Apag\u00f3n', 'url': 'https://www.elpais.com/x', 'source': {'name': label}}), 'elpais.com')

    def test_a_plain_source_reads_as_before(self):
        self.assertEqual(L.outlet({'title': 'A', 'source': 'rss/Axios'}), 'Axios')
        self.assertEqual(L.outlet({'title': 'A', 'source': 'Infobae'}), 'Infobae')
        self.assertEqual(L.outlet({'title': 'A', 'outlet': 'La Raz\u00f3n'}), 'La Raz\u00f3n')
        self.assertEqual(L.outlet({'title': 'A', 'source': {}}), '')

    def test_the_summary_line_holds_no_code(self):
        raw = {'theatre_level': 1, 'top_articles': [{
            'title': 'Delcy Rodr\u00edguez anunci\u00f3 entrega de viviendas nuevas para afectados por el doble terremoto en Venezuela',
            'url': 'https://efectococuyo.com/a', 'source': {'name': 'Efecto Cocuyo (Indie)'}}]}
        text = L.build('venezuela', raw, 1, 'Venezuela')['text']
        self.assertNotIn('{', text)
        self.assertIn('(Efecto Cocuyo, in Spanish)', text)


if __name__ == '__main__':
    unittest.main()
