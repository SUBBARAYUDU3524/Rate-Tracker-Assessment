from django.conf import settings
from django.db.models import OuterRef, Subquery
from django.utils.dateparse import parse_date
from rest_framework import permissions, status
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from .cache import latest_cache_key, invalidate_latest_cache
from django.core.cache import cache
from .models import Provider, RateRecord
from .serializers import IngestRateSerializer, RateHistorySerializer, RateRecordSerializer
from .services import persist_rate


class LatestRatesView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        rate_type = request.query_params.get("type")
        key = latest_cache_key(rate_type)
        cached = cache.get(key)
        if cached is not None:
            return Response(cached)

        latest_ids = RateRecord.objects.filter(provider=OuterRef("pk"))
        if rate_type:
            latest_ids = latest_ids.filter(rate_type=rate_type.lower())
        latest_ids = latest_ids.order_by("-effective_date", "-ingestion_ts", "-id").values("id")[:1]
        providers = Provider.objects.annotate(latest_rate_id=Subquery(latest_ids)).exclude(latest_rate_id__isnull=True)
        records = RateRecord.objects.filter(id__in=providers.values("latest_rate_id")).select_related("provider")
        if rate_type:
            records = records.filter(rate_type=rate_type.lower())
        records = records.order_by("provider__name", "rate_type")
        payload = {
            "count": records.count(),
            "results": RateRecordSerializer(records, many=True).data,
            "cache_ttl_seconds": settings.CACHE_TTL_SECONDS,
        }
        cache.set(key, payload, settings.CACHE_TTL_SECONDS)
        return Response(payload)


class RateHistoryView(APIView):
    permission_classes = [permissions.AllowAny]
    pagination_class = PageNumberPagination

    def get(self, request):
        provider_name = request.query_params.get("provider")
        rate_type = request.query_params.get("type")
        if not provider_name or not rate_type:
            return Response(
                {"errors": {"provider": ["This query parameter is required."], "type": ["This query parameter is required."]}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        queryset = RateRecord.objects.select_related("provider").filter(
            provider__name=provider_name,
            rate_type=rate_type.lower(),
        )
        from_date = parse_date(request.query_params.get("from") or "")
        to_date = parse_date(request.query_params.get("to") or "")
        if from_date:
            queryset = queryset.filter(effective_date__gte=from_date)
        if to_date:
            queryset = queryset.filter(effective_date__lte=to_date)
        queryset = queryset.order_by("-effective_date", "-ingestion_ts")

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(queryset, request)
        return paginator.get_paginated_response(RateHistorySerializer(page, many=True).data)


class IngestRateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = IngestRateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({"status": "error", "errors": serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        record, created = persist_rate(serializer.validated_data, raw_payload=request.data)
        invalidate_latest_cache()
        response_status = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(
            {
                "status": "created" if created else "duplicate",
                "id": record.id if record else None,
            },
            status=response_status,
        )
