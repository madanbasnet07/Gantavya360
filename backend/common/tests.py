from django.test import TestCase

# Create your tests here.
from io import StringIO
from django.core.management import call_command
from django.test import TestCase
from geography.models import Province
from destinations.models import Destination
from attractions.models import Attraction


class ProjectImportTests(TestCase):
    def test_dry_run_does_not_write(self):
        output = StringIO()
        call_command('import_project_data', '--dry-run', stdout=output)
        self.assertEqual(Province.objects.count(), 0)

    def test_import_is_idempotent(self):
        call_command('import_project_data', stdout=StringIO())
        counts = (Province.objects.count(), Destination.objects.count(), Attraction.objects.count())
        call_command('import_project_data', stdout=StringIO())
        self.assertEqual(counts, (Province.objects.count(), Destination.objects.count(), Attraction.objects.count()))
