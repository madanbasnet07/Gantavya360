from django.db import models

# Create your models here.
from django.db import models


class DataSource(models.Model):
    publisher = models.CharField(max_length=200)
    url = models.URLField(unique=True)
    licence = models.CharField(max_length=200, blank=True)
    version = models.CharField(max_length=120, blank=True)
    collection_method = models.CharField(max_length=120, blank=True)
    reuse_restrictions = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.publisher


class EvidenceObservation(models.Model):
    source = models.ForeignKey(DataSource, on_delete=models.PROTECT, related_name='observations')
    entity_type = models.CharField(max_length=80)
    entity_id = models.CharField(max_length=120)
    observed_fields = models.JSONField(default=dict)
    observed_on = models.DateField(null=True, blank=True)
    verification_quality = models.CharField(max_length=30, default='UNAVAILABLE')
    review_status = models.CharField(max_length=30, default='PENDING')
    notes = models.TextField(blank=True)
    class Meta:
        indexes = [models.Index(fields=['entity_type', 'entity_id']), models.Index(fields=['review_status'])]
