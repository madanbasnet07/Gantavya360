from django.db import models

# Create your models here.
from django.db import models
from common.models import EvidenceObservation


class Attraction(models.Model):
    external_id = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=240)
    planning_region = models.CharField(max_length=80)
    category = models.CharField(max_length=80)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    coordinate_status = models.CharField(max_length=50, default='pending')
    visit_duration_minutes = models.PositiveIntegerField(null=True, blank=True)
    visit_duration_status = models.CharField(max_length=30, default='pending')
    itinerary_ready = models.BooleanField(default=False)
    verification_status = models.CharField(max_length=40, default='pending')
    evidence = models.ManyToManyField(EvidenceObservation, blank=True, related_name='attractions')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        indexes = [models.Index(fields=['planning_region']), models.Index(fields=['coordinate_status'])]
    def __str__(self): return self.name


class AdmissionFee(models.Model):
    attraction = models.ForeignKey(Attraction, on_delete=models.CASCADE, related_name='admission_fees')
    visitor_class = models.CharField(max_length=30)
    amount_npr = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default='NPR')
    basis = models.CharField(max_length=80, blank=True)
    status = models.CharField(max_length=30, default='PENDING')
    observed_on = models.DateField(null=True, blank=True)
    source_url = models.URLField(blank=True)
    notes = models.TextField(blank=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['attraction', 'visitor_class', 'observed_on', 'source_url'], name='fee_observation_unique')]


class OpeningHour(models.Model):
    attraction = models.ForeignKey(Attraction, on_delete=models.CASCADE, related_name='opening_hours')
    weekday = models.PositiveSmallIntegerField(null=True, blank=True)
    opens = models.TimeField(null=True, blank=True)
    closes = models.TimeField(null=True, blank=True)
    closed = models.BooleanField(default=False)
    season = models.CharField(max_length=80, blank=True)
    status = models.CharField(max_length=30, default='PENDING')
    source_observation = models.ForeignKey(EvidenceObservation, null=True, blank=True, on_delete=models.PROTECT)


class AccessRule(models.Model):
    attraction = models.ForeignKey(Attraction, on_delete=models.CASCADE, related_name='access_rules')
    rule_type = models.CharField(max_length=80)
    text = models.TextField()
    applies_to = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=30, default='PENDING')
    source_observation = models.ForeignKey(EvidenceObservation, null=True, blank=True, on_delete=models.PROTECT)
