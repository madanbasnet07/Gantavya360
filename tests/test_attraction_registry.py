import copy
import json
import unittest

from scripts.validate_attraction_registry import REGISTRY, validate


class AttractionRegistryTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(REGISTRY.read_text(encoding='utf-8'))

    def test_registry_coverage_and_no_premature_readiness(self):
        result = validate(self.data)
        self.assertGreaterEqual(result['attraction_count'], 30)
        self.assertEqual(result['by_region'], {'Kathmandu Valley': 15, 'Pokhara': 15})
        self.assertEqual(result['itinerary_ready_count'], 0)

    def test_unknown_evidence_rejected(self):
        self.data['attractions'][0]['evidence'][0]['source_id'] = 'missing'
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_unsupported_verification_rejected(self):
        self.data['attractions'][0]['evidence'][0]['verified_fields'] = ['name']
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_incomplete_entry_cannot_be_scheduled(self):
        self.data['attractions'][0]['itinerary_ready'] = True
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_duplicate_attraction_rejected(self):
        self.data['attractions'].append(copy.deepcopy(self.data['attractions'][0]))
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_missing_verified_hours_rejected(self):
        self.data['attractions'][0]['opening_hours_status'] = 'verified'
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_unknown_related_attraction_rejected(self):
        self.data['attractions'][0]['related_attraction_ids'] = ['missing']
        with self.assertRaises(ValueError):
            validate(self.data)


if __name__ == '__main__':
    unittest.main()
