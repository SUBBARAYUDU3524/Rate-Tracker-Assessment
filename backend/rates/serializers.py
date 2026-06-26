from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from .models import RateRecord


class RateRecordSerializer(serializers.ModelSerializer):
    provider = serializers.CharField(source="provider.name")
    last_updated = serializers.DateTimeField(source="ingestion_ts")

    class Meta:
        model = RateRecord
        fields = [
            "id",
            "provider",
            "rate_type",
            "rate_value",
            "effective_date",
            "last_updated",
            "source_url",
            "currency",
        ]


class RateHistorySerializer(serializers.ModelSerializer):
    provider = serializers.CharField(source="provider.name")

    class Meta:
        model = RateRecord
        fields = [
            "id",
            "provider",
            "rate_type",
            "rate_value",
            "effective_date",
            "ingestion_ts",
            "currency",
        ]


class IngestRateSerializer(serializers.Serializer):
    provider = serializers.CharField(max_length=255)
    rate_type = serializers.CharField(max_length=100)
    rate_value = serializers.DecimalField(max_digits=8, decimal_places=4)
    effective_date = serializers.DateField()
    ingestion_ts = serializers.DateTimeField(required=False)
    source_url = serializers.URLField(max_length=1000, required=False, allow_blank=True)
    raw_response_id = serializers.CharField(max_length=255, required=False, allow_blank=True)
    currency = serializers.CharField(max_length=3, required=False, default="USD")

    def validate_rate_value(self, value: Decimal) -> Decimal:
        if value <= 0:
            raise serializers.ValidationError("Rate value must be greater than 0.")
        if value > 100:
            raise serializers.ValidationError("Rate value must be less than or equal to 100.")
        return value

    def validate_currency(self, value: str) -> str:
        value = value.upper()
        if len(value) != 3:
            raise serializers.ValidationError("Currency must be a three-letter ISO code.")
        return value

    def validate(self, attrs):
        attrs["provider"] = attrs["provider"].strip()
        attrs["rate_type"] = attrs["rate_type"].strip().lower()
        attrs["currency"] = attrs.get("currency", "USD").upper()
        attrs.setdefault("ingestion_ts", timezone.now())
        if not attrs["provider"]:
            raise serializers.ValidationError({"provider": "Provider cannot be blank."})
        if not attrs["rate_type"]:
            raise serializers.ValidationError({"rate_type": "Rate type cannot be blank."})
        return attrs
