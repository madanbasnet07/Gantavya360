import copy
import unittest

from machine_learning.preprocess_wikidata import clean, parse_point


def record(qid='Q1', point='POINT(85.3 27.7)', name='Temple'):
    return dict(place=f'http://www.wikidata.org/entity/{qid}', placeName=name,
                coordinates=point, categoryName='temple', website='')


class WikidataTests(unittest.TestCase):
    def test_coordinate_order_and_invalid_values(self):
        self.assertEqual(parse_point(' POINT(85.3 27.7) '), (27.7, 85.3))
        for value in ('', 'POINT(NaN 27)', 'POINT(85 91)', 'POINT(181 27)', 'POINT(85 27) junk'):
            self.assertIsNone(parse_point(value))

    def test_duplicate_entity_preserves_conflicts(self):
        raw = [record(), record(point='POINT(85.4 27.8)')]
        original = copy.deepcopy(raw)
        rows = clean(raw)
        self.assertEqual(raw, original)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['latitude'], '')
        self.assertEqual(rows[0]['status'], 'review_required')
        self.assertEqual(rows[0]['source_record_count'], 2)

    def test_same_coordinate_consolidates(self):
        rows = clean([record(), record(point='POINT(85.300 27.700)')])
        self.assertEqual(rows[0]['status'], 'candidate')
        self.assertEqual(rows[0]['latitude'], 27.7)
        self.assertEqual(rows[0]['verification_status'], 'unverified')
        self.assertFalse(rows[0]['itinerary_ready'])

    def test_invalid_coordinate_cannot_hide_behind_valid_duplicate(self):
        row = clean([record(), record(point='bad')])[0]
        self.assertEqual(row['latitude'], '')
        self.assertEqual(row['status'], 'review_required')

    def test_namesakes_not_merged(self):
        rows = clean([record(), record(qid='Q2')])
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(r['status'] == 'review_required' for r in rows))

    def test_foreign_screen_and_known_collection(self):
        self.assertEqual(clean([record(point='POINT(78 10)')])[0]['status'], 'review_required')
        self.assertEqual(clean([record(qid='Q2642068')])[0]['status'], 'excluded')

    def test_bad_entity_and_unsafe_website(self):
        row = record()
        row['place'] = 'https://example.com/Q1'
        row['website'] = 'javascript:alert(1)'
        result = clean([row])[0]
        self.assertIn('invalid_entity_url', result['review_reasons'])
        self.assertIn('invalid_website_url', result['review_reasons'])


if __name__ == '__main__':
    unittest.main()
