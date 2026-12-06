import copy
import unittest

from machine_learning.preprocess_peaks import clean


def record():
    return dict(PEAKID='TEST', PKNAME=' Test Peak ', PKNAME2='', LOCATION='Range',
                HEIGHTM='6000', HEIGHTF='19685', HIMAL='1', HIMAL_FACTOR='Annapurna',
                REGION='5', REGION_FACTOR='Annapurna-Damodar-Peri', PHOST='1',
                PHOST_FACTOR='Nepal only', PSTATUS='2', PSTATUS_FACTOR='Climbed',
                OPEN='true', UNLISTED='false', TREKKING='false', TREKYEAR='',
                RESTRICT='', PYEAR='1950')


class PeakTests(unittest.TestCase):
    def test_source_preserved_and_not_itinerary_ready(self):
        raw = [record()]
        original = copy.deepcopy(raw)
        row = clean(raw)[0]
        self.assertEqual(raw, original)
        self.assertEqual(row['name'], 'Test Peak')
        self.assertEqual(row['status'], 'candidate')
        self.assertEqual(row['latitude'], '')
        self.assertFalse(row['itinerary_ready'])
        self.assertEqual(row['current_access_status'], 'not_verified')

    def test_foreign_excluded_border_retained(self):
        r = record()
        r.update(PHOST='2', PHOST_FACTOR='China only')
        self.assertEqual(clean([r])[0]['status'], 'excluded')
        r.update(PHOST='4', PHOST_FACTOR='Nepal & China')
        row = clean([r])[0]
        self.assertEqual(row['nepal_scope'], 'shared_border')
        self.assertEqual(row['status'], 'candidate')

    def test_host_conflict_not_silently_excluded(self):
        r = record()
        r['PHOST'] = '2'
        row = clean([r])[0]
        self.assertEqual(row['status'], 'review_required')
        self.assertEqual(row['nepal_scope'], 'unknown')

    def test_bad_year_is_not_guessed(self):
        r = record()
        r['TREKYEAR'] = '20'
        row = clean([r], current_year=2026)[0]
        self.assertEqual(row['source_trekking_year'], '')
        self.assertIn('invalid_trekyear', row['review_reasons'])

    def test_invalid_and_inconsistent_heights(self):
        for value in ('NaN', 'inf', '-1', '0'):
            r = record()
            r['HEIGHTM'] = value
            self.assertEqual(clean([r])[0]['height_m'], '')
        r = record()
        r['HEIGHTF'] = '20000'
        self.assertIn('height_units_disagree_over_5ft', clean([r])[0]['review_reasons'])

    def test_unknown_boolean_not_false(self):
        r = record()
        r['OPEN'] = 'maybe'
        row = clean([r])[0]
        self.assertEqual(row['source_open'], '')
        self.assertEqual(row['status'], 'review_required')

    def test_duplicate_identifier_rejected(self):
        with self.assertRaises(ValueError):
            clean([record(), record()])

    def test_export_na_markers_are_missing_not_invalid_years(self):
        r = record()
        r.update(TREKYEAR='NA', PYEAR='NA', LOCATION='NA')
        row = clean([r])[0]
        self.assertEqual(row['source_trekking_year'], '')
        self.assertEqual(row['source_first_ascent_year'], '')
        self.assertNotIn('invalid_trekyear', row['review_reasons'])
        self.assertNotIn('invalid_pyear', row['review_reasons'])
        self.assertIn('missing_location', row['review_reasons'])


if __name__ == '__main__':
    unittest.main()
