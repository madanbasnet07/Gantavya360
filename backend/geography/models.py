from django.db import models

# Create your models here.
from django.db import models


class Province(models.Model):
    source_id = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=160)
    name_local = models.CharField(max_length=160, blank=True)
    verification_status = models.CharField(max_length=40, default='unknown')
    source_url = models.URLField(blank=True)
    class Meta:
        ordering = ['name']
    def __str__(self): return self.name


class District(models.Model):
    source_id = models.CharField(max_length=64, unique=True)
    province = models.ForeignKey(Province, on_delete=models.PROTECT, related_name='districts')
    name = models.CharField(max_length=160)
    name_local = models.CharField(max_length=160, blank=True)
    verification_status = models.CharField(max_length=40, default='unknown')
    source_url = models.URLField(blank=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['province', 'name'], name='district_name_per_province')]
    def __str__(self): return self.name


class LocalUnit(models.Model):
    source_id = models.CharField(max_length=64, unique=True)
    district = models.ForeignKey(District, on_delete=models.PROTECT, related_name='local_units')
    name = models.CharField(max_length=160)
    name_local = models.CharField(max_length=160, blank=True)
    verification_status = models.CharField(max_length=40, default='unknown')
    source_url = models.URLField(blank=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['district', 'name'], name='local_unit_name_per_district')]
    def __str__(self): return self.name
