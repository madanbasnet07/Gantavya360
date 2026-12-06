"""Explicit public catalog contracts; no internal notes or arbitrary payloads."""
from django.db.models import Q
from rest_framework import serializers, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.routers import SimpleRouter
from geography.models import Province, District, LocalUnit
from destinations.models import Destination, DestinationTag
from attractions.models import Attraction, AdmissionFee, OpeningHour, AccessRule
from transportation.models import TransportRoute, FareObservation
from common.models import DataSource, EvidenceObservation


class Pagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


class PublicViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    pagination_class = Pagination
    filters = {}
    search_fields = ()
    ordering_fields = ('id',)

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params
        allowed = set(self.filters) | {'page', 'page_size', 'ordering', 'search', 'format'}
        for key in params:
            if key not in allowed or len(params.getlist(key)) != 1:
                raise ValidationError({key: 'Unsupported or repeated parameter.'})
        for key in ('page', 'page_size'):
            if key in params and (not params[key].isdigit() or int(params[key]) < 1):
                raise ValidationError({key: 'Use a positive integer.'})
        for key, lookup in self.filters.items():
            if key in params:
                if not params[key].strip() or len(params[key]) > 200:
                    raise ValidationError({key: 'Use 1–200 characters.'})
                qs = qs.filter(**{lookup: params[key]})
        search = params.get('search', '')
        if len(search) > 200:
            raise ValidationError({'search': 'Maximum 200 characters.'})
        if search:
            if not self.search_fields:
                raise ValidationError({'search': 'Search is unsupported here.'})
            query = Q()
            for field in self.search_fields:
                query |= Q(**{field + '__icontains': search})
            qs = qs.filter(query)
        ordering = params.get('ordering', 'id').split(',')
        if any(field.lstrip('-') not in self.ordering_fields for field in ordering):
            raise ValidationError({'ordering': 'Unsupported ordering field.'})
        return qs.order_by(*ordering, 'pk')


router = SimpleRouter()


def register(path, model, fields, filters=None, search=(), related=None, extra=None):
    """Construct named serializers/viewsets from explicit field allowlists."""
    attributes = dict(extra or {})
    attributes['Meta'] = type('Meta', (), {'model': model, 'fields': fields})
    serializer = type(model.__name__ + 'PublicSerializer', (serializers.ModelSerializer,), attributes)
    qs = model.objects.all()
    if related:
        qs = qs.select_related(*related)
    view = type(model.__name__ + 'PublicViewSet', (PublicViewSet,), {
        'queryset': qs, 'serializer_class': serializer, 'filters': filters or {},
        'search_fields': search, 'ordering_fields': tuple(f for f in ('id', 'name', 'external_id', 'source_id', 'origin', 'destination') if f in fields),
    })
    router.register(path, view, basename=path.replace('/', '-'))
    return view


register('provinces', Province, ('id','source_id','name','name_local','verification_status','source_url'), {'verification_status':'verification_status'}, ('name',))
register('districts', District, ('id','source_id','name','name_local','province','province_name','verification_status'), {'province':'province__source_id','verification_status':'verification_status'}, ('name',), ('province',), {'province_name':serializers.CharField(source='province.name', read_only=True)})
register('local-units', LocalUnit, ('id','source_id','name','district','district_name','verification_status'), {'province':'district__province__source_id','district':'district__source_id','local_unit':'source_id','verification_status':'verification_status'}, ('name',), ('district',), {'district_name':serializers.CharField(source='district.name',read_only=True)})
register('destinations', Destination, ('id','external_id','name','province_code','province_name','culture','adventure','wildlife','sightseeing','history','tags','verification_status'), {'province':'province_code','verification_status':'verification_status'}, ('name','tags'))
register('destination-tags', DestinationTag, ('id','destination','destination_id_source','tag'), {'destination':'destination__external_id'}, ('tag',), ('destination',), {'destination_id_source':serializers.CharField(source='destination.external_id',read_only=True)})
register('attractions', Attraction, ('id','external_id','name','planning_region','category','latitude','longitude','coordinate_status','visit_duration_minutes','visit_duration_status','itinerary_ready','verification_status'), {'planning_region':'planning_region','category':'category','verification_status':'verification_status'}, ('name',))
register('admission-fees', AdmissionFee, ('id','attraction','attraction_source_id','visitor_class','amount_npr','currency','basis','status','observed_on','source_url'), {'attraction':'attraction__external_id','visitor_class':'visitor_class','status':'status'}, related=('attraction',), extra={'attraction_source_id':serializers.CharField(source='attraction.external_id',read_only=True)})
register('opening-hours', OpeningHour, ('id','attraction','weekday','opens','closes','closed','season','status','source_observation'), {'attraction':'attraction__external_id','status':'status'})
register('access-rules', AccessRule, ('id','attraction','rule_type','text','applies_to','status','source_observation'), {'attraction':'attraction__external_id','status':'status'})
register('transport/routes', TransportRoute, ('id','external_id','origin','destination','distance_km','travel_time_minutes','currency','status','source_url','observed_on'), {'origin':'origin__icontains','destination':'destination__icontains','status':'status'})
register('transport/fares', FareObservation, ('id','route','route_source_id','fare_class','amount_npr','fare_basis','effective_date','observed_on','verification_status','source_url'), {'route':'route__external_id','verification_status':'verification_status'}, related=('route',), extra={'route_source_id':serializers.CharField(source='route.external_id',read_only=True)})
register('sources', DataSource, ('id','publisher','url','licence','version'), search=('publisher',))
register('evidence', EvidenceObservation, ('id','source','entity_type','entity_id','observed_on','verification_quality','review_status'), {'entity_type':'entity_type','entity_id':'entity_id','verification_quality':'verification_quality'})
