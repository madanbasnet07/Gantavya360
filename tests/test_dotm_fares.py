import copy
import unittest
from decimal import Decimal

from machine_learning.preprocess_dotm_fares import clean, parse_amount


META = {'currency': 'NPR', 'category': 'Passenger Bus', 'fare_effective_date': None}


def record():
    return {'ID': '1', 'Origin': ' Kathmandu ', 'Destination': 'Pokhara',
            'Route Details': 'Kathmandu-Pokhara', 'Distance': '200 km',
            'Prev. Fare': 'Rs. 1,020', 'Normal Fare': 'Rs. 1,000',
            'Deluxe': 'Rs. 1,200', 'Super Deluxe': 'Rs. 1,440'}


class DoTMFareTests(unittest.TestCase):
    def test_units_and_exact_decimals(self):
        self.assertEqual(parse_amount('Rs. 1,234.50', 'NPR'), Decimal('1234.50'))
        self.assertEqual(parse_amount('12.5 km', 'km'), Decimal('12.5'))
        for value in ('Rs. 1,23', 'Rs. -10', 'Rs. 0', 'Rs. NaN', 'USD 20', 'Rs. 20 extra'):
            self.assertIsNone(parse_amount(value, 'NPR'))

    def test_preservation_and_date_not_invented(self):
        raw = [record()]
        before = copy.deepcopy(raw)
        row = clean(raw, META)[0]
        self.assertEqual(raw, before)
        self.assertEqual(row['origin'], 'Kathmandu')
        self.assertEqual(row['normal_fare_npr'], Decimal('1000'))
        self.assertEqual(row['fare_effective_date'], '')
        self.assertEqual(row['travel_time_minutes'], '')
        self.assertFalse(row['budget_ready'])

    def test_same_endpoints_different_routes_retained(self):
        other = record()
        other.update(ID='2', **{'Route Details': 'Kathmandu-via-other-road-Pokhara'})
        rows = clean([record(), other], META)
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(r['status'] == 'candidate' for r in rows))
        self.assertTrue(all(r['endpoint_pair_record_count'] == 2 for r in rows))

    def test_duplicate_route_ids_fail(self):
        with self.assertRaises(ValueError):
            clean([record(), record()], META)

    def test_wrong_currency_provenance_fails(self):
        with self.assertRaises(ValueError):
            clean([record()], {**META, 'currency': 'USD'})

    def test_price_reduction_is_valid_but_reversed_tiers_flagged(self):
        self.assertEqual(clean([record()], META)[0]['status'], 'candidate')
        raw = record()
        raw['Deluxe'] = 'Rs. 900'
        self.assertIn('deluxe_below_normal', clean([raw], META)[0]['review_reasons'])

    def test_invalid_number_not_silently_zero(self):
        raw = record()
        raw['Normal Fare'] = 'unknown'
        row = clean([raw], META)[0]
        self.assertEqual(row['normal_fare_npr'], '')
        self.assertEqual(row['status'], 'review_required')


if __name__ == '__main__':
    unittest.main()
