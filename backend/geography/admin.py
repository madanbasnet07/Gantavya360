from django.contrib import admin
from .models import Province, District, LocalUnit
admin.site.register([Province, District, LocalUnit])
