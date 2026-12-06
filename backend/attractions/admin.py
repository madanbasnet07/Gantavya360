from django.contrib import admin
from .models import Attraction, AdmissionFee, OpeningHour, AccessRule
@admin.register(Attraction)
class AttractionAdmin(admin.ModelAdmin):
    list_display = ('external_id', 'name', 'planning_region', 'coordinate_status', 'itinerary_ready')
    search_fields = ('external_id', 'name')
    list_filter = ('planning_region', 'coordinate_status', 'verification_status', 'itinerary_ready')
admin.site.register([AdmissionFee, OpeningHour, AccessRule])
