from django.test import TestCase
from rest_framework.test import APIClient
from common.public_api import router
from destinations.models import Destination
from attractions.models import Attraction, AdmissionFee
from common.models import DataSource, EvidenceObservation


class PublicAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.destination = Destination.objects.create(external_id='156', name='Kulekhani Dam', tags=['lake'], province_code='3', verification_status='review_required')
        self.attraction = Attraction.objects.create(external_id='KV001', name='Square', planning_region='Kathmandu Valley', category='heritage')

    def test_all_lists_and_writes(self):
        for path, _, _ in router.registry:
            url = '/api/v1/' + path + '/'
            self.assertEqual(self.client.get(url).status_code, 200, path)
            for method in ('post','put','patch','delete'):
                self.assertEqual(getattr(self.client, method)(url, {}, format='json').status_code, 405)

    def test_detail_and_review_status(self):
        url = f'/api/v1/destinations/{self.destination.pk}/'
        self.assertEqual(self.client.get(url).data['verification_status'], 'review_required')
        self.assertEqual(self.client.delete(url).status_code, 405)
        self.assertEqual(self.client.get('/api/v1/destinations/missing/').status_code, 404)

    def test_filters_search_pagination(self):
        for query in ('search=lake','province=3','verification_status=review_required','search=Kulekhani'):
            self.assertEqual(self.client.get('/api/v1/destinations/?'+query).data['count'], 1)
        self.assertEqual(self.client.get('/api/v1/destinations/?province=4').data['count'], 0)
        for query in ('page_size=0','page=no','ordering=password','district=1','province='):
            self.assertEqual(self.client.get('/api/v1/destinations/?'+query).status_code, 400)
        self.assertEqual(self.client.get('/api/v1/destinations/?page_size=1000').status_code, 200)

    def test_unknown_fees_readiness_and_query_count(self):
        for status in ('reported','conflicting_sources'):
            AdmissionFee.objects.create(attraction=self.attraction, visitor_class=status, status=status)
        with self.assertNumQueries(2):
            response = self.client.get('/api/v1/admission-fees/')
        self.assertIsNone(response.data['results'][0]['amount_npr'])
        data = self.client.get(f'/api/v1/attractions/{self.attraction.pk}/').data
        self.assertIsNone(data['latitude'])
        self.assertFalse(data['itinerary_ready'])

    def test_evidence_hides_notes_and_payload(self):
        source = DataSource.objects.create(publisher='Publisher',url='https://example.org')
        EvidenceObservation.objects.create(source=source, entity_type='attraction',entity_id='KV001',notes='private',observed_fields={'secret':'private'})
        data = self.client.get('/api/v1/evidence/?entity_id=KV001').data['results'][0]
        self.assertNotIn('notes', data)
        self.assertNotIn('observed_fields', data)
