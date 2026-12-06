from django.shortcuts import render
from rest_framework import serializers
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from .service import get_engine

class RecommendationRequest(serializers.Serializer):
    culture = serializers.FloatField(min_value=0, max_value=5)
    adventure = serializers.FloatField(min_value=0, max_value=5)
    wildlife = serializers.FloatField(min_value=0, max_value=5)
    sightseeing = serializers.FloatField(min_value=0, max_value=5)
    history = serializers.FloatField(min_value=0, max_value=5)
    keywords = serializers.CharField(default='', allow_blank=True, max_length=500)
    province = serializers.CharField(default='All Nepal', max_length=80)
    top_k = serializers.IntegerField(default=5, min_value=1, max_value=20)

class RecommendationView(APIView):
    permission_classes = [AllowAny]
    def post(self, request):
        form = RecommendationRequest(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        try:
            engine = get_engine()
        except Exception:
            return Response({'detail':'Recommendation service unavailable.'}, status=503)
        try:
            results = engine.recommend([data[k] for k in engine.features], data['keywords'], data['province'], data['top_k'])
        except ValueError as exc:
            raise serializers.ValidationError({'detail':str(exc)})
        for row in results:
            row.pop('match_percentage', None)
            row['model_version'] = engine.model_version
        return Response({'model_version':engine.model_version,'results':results})

# Create your views here.
