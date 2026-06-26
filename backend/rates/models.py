import uuid

from django.db import models
from django.utils import timezone


class Provider(models.Model):
    name = models.CharField(max_length=255, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class RawRateResponse(models.Model):
    STATUS_SUCCESS = "success"
    STATUS_FAILED = "failed"
    STATUS_PARTIAL = "partial"

    STATUS_CHOICES = [
        (STATUS_SUCCESS, "Success"),
        (STATUS_FAILED, "Failed"),
        (STATUS_PARTIAL, "Partial"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source_url = models.URLField(max_length=1000, blank=True)
    external_id = models.CharField(max_length=255, blank=True, db_index=True)
    payload = models.JSONField(default=dict)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_SUCCESS)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        indexes = [
            models.Index(fields=["status", "created_at"], name="raw_status_created_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.status}:{self.external_id or self.id}"


class RateRecord(models.Model):
    provider = models.ForeignKey(Provider, on_delete=models.CASCADE, related_name="rates")
    raw_response = models.ForeignKey(
        RawRateResponse,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cleaned_rates",
    )
    rate_type = models.CharField(max_length=100)
    rate_value = models.DecimalField(max_digits=8, decimal_places=4)
    effective_date = models.DateField()
    ingestion_ts = models.DateTimeField(db_index=True)
    source_url = models.URLField(max_length=1000, blank=True)
    currency = models.CharField(max_length=3, default="USD")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-effective_date", "-ingestion_ts", "provider__name"]
        constraints = [
            models.UniqueConstraint(
                fields=[
                    "provider",
                    "rate_type",
                    "rate_value",
                    "effective_date",
                    "source_url",
                    "currency",
                ],
                name="unique_clean_rate_record",
            )
        ]
        indexes = [
            models.Index(
                fields=["provider", "rate_type", "-effective_date", "-ingestion_ts"],
                name="rate_latest_lookup_idx",
            ),
            models.Index(
                fields=["provider", "rate_type", "effective_date"],
                name="rate_history_idx",
            ),
            models.Index(fields=["ingestion_ts"], name="rate_ingestion_window_idx"),
            models.Index(fields=["rate_type", "-effective_date"], name="rate_type_latest_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.provider} {self.rate_type} {self.rate_value} on {self.effective_date}"
