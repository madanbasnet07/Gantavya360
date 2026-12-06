import copy
import unittest

from machine_learning.preprocess_hotels import booking_context, clean_bookings, clean_catalog, money, overlaps


def booking():
    return {'Name': 'Hotel Example', 'Hotel Url': 'https://www.booking.com/hotel/np/example.html?checkin=2024-10-08&checkout=2024-10-10&group_adults=2&group_children=0&no_rooms=1&sid=example',
            'Price(Nrs) ': 'NPR\u00a012,703', 'Discounted Price': 'Original price NPR 25,405. Current price NPR 12,703.',
            'Taxes': 'Includes taxes and fees', 'Distance': '500 m from downtown', 'Rating': '4.15',
            'Occupancy': 'Only 2 rooms left at this price on our site', 'Room TypeBed Sizes': 'Double Room'}


def catalog():
    return {'title': 'Hotel Example', 'price': '$41', 'category': 'Hotel', 'city': 'Pokhara',
            'address': 'Pokhara, Nepal', 'street': '', 'latitude': '28.2', 'longitude': '83.9',
            'phone': '', 'google_maps_rating/5': '4.2'}


class HotelTests(unittest.TestCase):
    def test_money_requires_explicit_currency_code(self):
        self.assertEqual(money('NPR\u00a01,234'), (1234, 'NPR', 'NPR'))
        self.assertEqual(money('$41'), (41, '', '$'))
        self.assertEqual(money('£51'), (51, '', '£'))
        for bad in ('', '$1,23', '$NaN', 'NPR -5', '$5 - $10', '$4 per night'):
            self.assertEqual(money(bad), ('', '', ''))

    def test_query_context_is_not_rate_basis_or_capacity(self):
        raw = booking()
        original = copy.deepcopy(raw)
        row = clean_bookings([raw])[0]
        self.assertEqual(raw, original)
        self.assertEqual(row['search_nights'], 2)
        self.assertEqual(row['search_adults'], 2)
        self.assertEqual(row['room_capacity'], '')
        self.assertEqual(row['price_basis'], 'unknown')
        self.assertEqual(row['property_url'], 'https://www.booking.com/hotel/np/example.html')
        self.assertEqual(row['original_advertised_amount'], 25405)
        self.assertEqual(row['discount_current_amount'], 12703)
        self.assertEqual(row['distance_to_unspecified_downtown_km'], 0.5)
        self.assertFalse(row['budget_ready'])

    def test_conflicting_price_flagged(self):
        raw = booking()
        raw['Price(Nrs) '] = 'NPR 100'
        self.assertIn('current_price_disagreement', clean_bookings([raw])[0]['review_reasons'])

    def test_additional_tax_is_not_added_to_unknown_basis(self):
        raw = booking()
        raw['Taxes'] = '+NPR 1,491 taxes and fees'
        row = clean_bookings([raw])[0]
        self.assertEqual(row['additional_tax_amount'], 1491)
        self.assertEqual(row['advertised_amount'], 12703)
        self.assertEqual(row['tax_status'], 'additional_amount')

    def test_bad_url_and_duplicate_query_values(self):
        self.assertEqual(booking_context('https://booking.com.evil.test/hotel/np/example.html')[0], '')
        _, context, issues = booking_context(booking()['Hotel Url'] + '&checkin=2025-01-01')
        self.assertEqual(context['checkin'], '')
        self.assertIn('missing_or_ambiguous_checkin', issues)

    def test_nonnumeric_coordinates_and_nonhotel_category(self):
        raw = catalog()
        raw['latitude'] = 'NaN'
        self.assertIn('invalid_or_missing_coordinates', clean_catalog([raw])[0]['review_reasons'])
        raw['category'] = 'Supermarket'
        self.assertEqual(clean_catalog([raw])[0]['status'], 'excluded')

    def test_namesakes_retained_and_overlap_not_merged(self):
        raw = catalog()
        rows = clean_catalog([raw, raw.copy()])
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(r['status'] == 'review_required' for r in rows))
        matches = overlaps(clean_bookings([booking()]), rows)
        self.assertEqual(len(matches), 2)
        self.assertTrue(all(not r['merged'] for r in matches))

    def test_catalog_missing_price_is_not_zero(self):
        raw = catalog()
        raw['price'] = ''
        row = clean_catalog([raw])[0]
        self.assertEqual(row['advertised_amount'], '')
        self.assertFalse(row['budget_ready'])


if __name__ == '__main__':
    unittest.main()
