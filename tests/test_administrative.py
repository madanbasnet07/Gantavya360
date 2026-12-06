import copy
import unittest

from machine_learning.preprocess_administrative import coordinate, normalize


def record(sid, level, parent=None, ancestors=()):
    return {'id': sid, 'level': level, 'code': {'id': sid},
            'parent': {'id': parent} if parent else None,
            'ancestors': [{'id': a} for a in ancestors],
            'name': {'en': ' Sample ', 'local': 'नमूना'},
            'geo': {'lat': '27.7', 'lon': '85.3'}}


class AdministrativeTests(unittest.TestCase):
    def setUp(self):
        self.groups = {
            'province': [record('NP03', 1)],
            'district': [record('NP0327', 2, 'NP03', ['NP03'])],
            'local_unit': [record('NP0327101', 3, 'NP0327', ['NP03', 'NP0327'])]}

    def test_preserves_input_and_unicode(self):
        original = copy.deepcopy(self.groups)
        row = normalize(self.groups)['local_unit'][0]
        self.assertEqual(self.groups, original)
        self.assertEqual(row['name_local'], 'नमूना')
        self.assertEqual(row['name_en'], 'Sample')
        self.assertEqual(row['province_id'], 'NP03')
        self.assertEqual(row['verification_status'], 'unverified')

    def test_duplicate_ids_rejected(self):
        self.groups['district'] *= 2
        with self.assertRaises(ValueError):
            normalize(self.groups)

    def test_orphan_rejected(self):
        self.groups['local_unit'][0]['parent']['id'] = 'NP0399'
        with self.assertRaises(ValueError):
            normalize(self.groups)

    def test_inconsistent_ancestry_rejected(self):
        self.groups['local_unit'][0]['ancestors'][0]['id'] = 'NP01'
        with self.assertRaises(ValueError):
            normalize(self.groups)

    def test_invalid_coordinates_not_imputed(self):
        for value in ('NaN', 'inf', '-inf', 'bad', None, 91):
            self.assertEqual(coordinate(value, 90), '')
        self.groups['local_unit'][0]['geo']['lat'] = 'bad'
        row = normalize(self.groups)['local_unit'][0]
        self.assertEqual(row['latitude_raw'], 'bad')
        self.assertEqual(row['latitude'], '')
        self.assertIn('missing_or_invalid_coordinates', row['review_reasons'])

    def test_special_source_type_retained_for_review(self):
        self.groups['local_unit'].append(record('NP0327597', 3, 'NP0327', ['NP03', 'NP0327']))
        rows = normalize(self.groups)['local_unit']
        self.assertEqual(len(rows), 2)
        self.assertIn('nonstandard_source_type_requires_review', rows[1]['review_reasons'])


if __name__ == '__main__':
    unittest.main()
