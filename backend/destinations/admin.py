from django.contrib import admin
from .models import Destination, DestinationTag
@admin.register(Destination)
class DestinationAdmin(admin.ModelAdmin):
    list_display = ('external_id', 'name', 'province_code', 'verification_status')
    search_fields = ('external_id', 'name')
    list_filter = ('verification_status', 'province_code')
admin.site.register(DestinationTag)
