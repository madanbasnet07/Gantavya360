from io import StringIO
from unittest.mock import patch
from django.test import TestCase
from django.core.management import call_command
from rest_framework.test import APIClient
from recommendations.service import get_engine
from destinations.models import DestinationTag
from attractions.models import OpeningHour
from common.models import EvidenceObservation

class RecommendationAPITests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('import_project_data', stdout=StringIO())

    def setUp(self):
        self.client = APIClient()
        self.body = dict(culture=1,adventure=5,wildlife=2,sightseeing=5,history=0)

    def test_engine_equivalence_and_guests(self):
        for keywords in ('', 'qzxunknown', 'hiking mountains'):
            response = self.client.post('/api/v1/recommendations/',dict(self.body,keywords=keywords),format='json')
            self.assertEqual(response.status_code,200,response.data)
            expected = get_engine().recommend([1,5,2,5,0],keywords)
            for actual, original in zip(response.data['results'], expected):
                self.assertEqual(actual['combined_score'],original['combined_score'])
                self.assertEqual(actual['destination_id'],original['destination_id'])
                self.assertNotEqual(actual['verification_status'],'review_required')

    def test_validation(self):
        for change in ({'culture':6},{'province':'invalid'},{'top_k':0},{'top_k':21},dict.fromkeys(self.body,0)):
            self.assertEqual(self.client.post('/api/v1/recommendations/',dict(self.body,**change),format='json').status_code,400)

    def test_missing_model(self):
        with patch('recommendations.views.get_engine',side_effect=FileNotFoundError):
            self.assertEqual(self.client.post('/api/v1/recommendations/',self.body,format='json').status_code,503)

    def test_import_completeness_idempotency(self):
        models = (DestinationTag,OpeningHour,EvidenceObservation)
        counts = [m.objects.count() for m in models]
        self.assertTrue(all(counts))
        self.assertFalse(OpeningHour.objects.filter(status='verified').exists())
        call_command('import_project_data', stdout=StringIO())
        self.assertEqual(counts,[m.objects.count() for m in models])
