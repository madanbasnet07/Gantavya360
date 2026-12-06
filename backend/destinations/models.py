from django.db import models

# Create your models here.
from django.db import models
from geography.models import Province


class Destination(models.Model):
    external_id = models.CharField(max_length=80, unique=True)
    name = models.CharField(max_length=240)
    province = models.ForeignKey(Province, null=True, blank=True, on_delete=models.PROTECT, related_name='destinations')
    province_code = models.CharField(max_length=20, blank=True)
    province_name = models.CharField(max_length=160, blank=True)
    culture = models.PositiveSmallIntegerField(null=True, blank=True)
    adventure = models.PositiveSmallIntegerField(null=True, blank=True)
    wildlife = models.PositiveSmallIntegerField(null=True, blank=True)
    sightseeing = models.PositiveSmallIntegerField(null=True, blank=True)
    history = models.PositiveSmallIntegerField(null=True, blank=True)
    tags = models.JSONField(default=list, blank=True)
    verification_status = models.CharField(max_length=40, default='unknown')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        indexes = [models.Index(fields=['province_code']), models.Index(fields=['name'])]
    def __str__(self): return self.name


class DestinationTag(models.Model):
    destination = models.ForeignKey(Destination, on_delete=models.CASCADE, related_name='tag_rows')
    tag = models.CharField(max_length=80)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['destination', 'tag'], name='destination_tag_unique')]
