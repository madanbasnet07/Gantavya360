from django.contrib import admin
from .models import DataSource, EvidenceObservation

@admin.register(DataSource)
class DataSourceAdmin(admin.ModelAdmin):
    list_display = ('publisher', 'url', 'licence')
    search_fields = ('publisher', 'url')

@admin.register(EvidenceObservation)
class EvidenceObservationAdmin(admin.ModelAdmin):
    list_display = ('entity_type', 'entity_id', 'verification_quality', 'review_status', 'observed_on')
    list_filter = ('verification_quality', 'review_status', 'entity_type')
    search_fields = ('entity_id', 'notes')
