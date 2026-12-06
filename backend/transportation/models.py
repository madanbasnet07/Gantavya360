from django.db import models

# Create your models here.
from django.db import models


class TransportRoute(models.Model):
    external_id = models.CharField(max_length=80, unique=True)
    origin = models.CharField(max_length=160)
    destination = models.CharField(max_length=160)
    distance_km = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    travel_time_minutes = models.PositiveIntegerField(null=True, blank=True)
    currency = models.CharField(max_length=3, default='NPR')
    status = models.CharField(max_length=30, default='REVIEW_REQUIRED')
    source_url = models.URLField(blank=True)
    observed_on = models.DateField(null=True, blank=True)
    class Meta:
        indexes = [models.Index(fields=['origin', 'destination'])]
    def __str__(self): return f'{self.origin} to {self.destination}'


class FareObservation(models.Model):
    route = models.ForeignKey(TransportRoute, on_delete=models.CASCADE, related_name='fares')
    fare_class = models.CharField(max_length=40)
    amount_npr = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    fare_basis = models.CharField(max_length=80, blank=True)
    effective_date = models.DateField(null=True, blank=True)
    observed_on = models.DateField(null=True, blank=True)
    verification_status = models.CharField(max_length=30, default='REVIEW_REQUIRED')
    source_url = models.URLField(blank=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['route', 'fare_class', 'observed_on'], name='route_fare_observation_unique')]
