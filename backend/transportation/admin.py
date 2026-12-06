from django.contrib import admin
from .models import TransportRoute, FareObservation
@admin.register(TransportRoute)
class TransportRouteAdmin(admin.ModelAdmin):
    list_display = ('external_id', 'origin', 'destination', 'status')
    search_fields = ('external_id', 'origin', 'destination')
admin.site.register(FareObservation)
