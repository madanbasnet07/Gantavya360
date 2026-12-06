import copy
import unittest

from clean_attractions_nepal import clean, distance_m, ranking, shortlist
from fetch_attractions_nepal_filtered import MANUAL_COLUMNS, build_query, category, english_name, retry_delay, valid_payload


def row(uid='node/1', name='Temple', lat='27.7', lon='85.3', priority='1'):
    return {'osm_id': uid, 'name': name, 'name_ne': '', 'latitude': lat, 'longitude': lon,
            'province': 'Bagmati', 'hub': 'Kathmandu Valley', 'priority': priority,
            'category': 'tourism=attraction', 'wikidata': '', 'website': '',
            'osm_opening_hours': '', 'osm_fee': '', **dict.fromkeys(MANUAL_COLUMNS, '')}


class OSMAttractionTests(unittest.TestCase):
    def test_coordinate_screen(self):
        rows = [row(), row('node/2', lat='NaN'), row('node/3', lat='26.2'), row('node/4', lon='88.4')]
        kept, rejected, _ = clean(rows)
        self.assertEqual(len(kept), 1)
        self.assertEqual(len(rejected), 3)

    def test_deduplicate_by_name_and_distance_prefers_metadata(self):
        a = row(name=' Temple  ')
        b = row('way/2', name='temple', lat='27.7005', priority='2')
        b['wikidata'] = 'Q123'
        c = row('node/3', name='Temple', lat='27.71')
        original = copy.deepcopy([a,b,c])
        kept, _, log = clean([a,b,c])
        self.assertEqual([a,b,c], original)
        self.assertEqual({r['osm_id'] for r in kept}, {'way/2', 'node/3'})
        self.assertEqual(log[0]['retained_osm_id'], 'way/2')
        self.assertLess(log[0]['distance_m'], 200)

    def test_different_names_are_not_merged(self):
        kept, _, _ = clean([row(), row('node/2', name='Museum')])
        self.assertEqual(len(kept), 2)

    def test_distance_and_threshold(self):
        self.assertAlmostEqual(distance_m((0,0),(0,1)), 111195.08, places=1)
        kept, _, _ = clean([row(), row('node/2', lat='27.702')])
        self.assertEqual(len(kept), 2)

    def test_shortlist_preserves_priority_and_cap(self):
        rows = [row(f'node/{i}', name=f'Place {i}') for i in range(45)]
        rows[-1]['priority'] = '3'
        selected = shortlist(rows)
        self.assertEqual(len(selected), 40)
        self.assertEqual(selected[0]['priority'], '3')
        self.assertTrue(all('reason' in r for r in selected))

    def test_metadata_breaks_ties_and_no_fake_rows(self):
        a,b = row(), row('node/2')
        b['osm_opening_hours'] = 'Mo-Fr 09:00-17:00'
        self.assertLess(ranking(b), ranking(a))
        self.assertEqual(len(shortlist([a,b])), 2)

    def test_manual_fields_not_overwritten(self):
        r = row(); r['verified_on'] = '2026-12-06'
        with self.assertRaises(ValueError): clean([r])

    def test_partial_overpass_result_rejected(self):
        with self.assertRaises(ValueError): valid_payload({'elements': [], 'remark':'runtime error: timed out'})
        with self.assertRaises(ValueError): valid_payload({'message': 'unavailable'})

    def test_name_selection_does_not_translate(self):
        self.assertEqual(english_name({'name:en':' Temple ', 'name':'मन्दिर'}), 'Temple')
        self.assertEqual(english_name({'name':'मन्दिर'}), '')
        self.assertEqual(english_name({'name':'Temple'}), 'Temple')

    def test_category_only_uses_query_matches(self):
        self.assertEqual(category({'tourism':'hotel','historic':'monument'}), 'historic=monument')
        self.assertEqual(category({'tourism':'attraction','natural':'waterfall'}), 'natural=waterfall')

    def test_retry_after_and_area_query(self):
        self.assertEqual(retry_delay('120', 30), 120)
        self.assertEqual(retry_delay('invalid', 30), 30)
        self.assertIn('area(3610489317)', build_query(10489317))
        self.assertNotIn('name:en', build_query(10489317))


if __name__ == '__main__':
    unittest.main()
