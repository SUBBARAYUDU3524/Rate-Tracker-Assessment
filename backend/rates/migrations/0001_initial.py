# Generated for the Rate Tracker assessment.
import uuid

import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Provider",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=255, unique=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["name"]},
        ),
        migrations.CreateModel(
            name="RawRateResponse",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("source_url", models.URLField(blank=True, max_length=1000)),
                ("external_id", models.CharField(blank=True, db_index=True, max_length=255)),
                ("payload", models.JSONField(default=dict)),
                (
                    "status",
                    models.CharField(
                        choices=[("success", "Success"), ("failed", "Failed"), ("partial", "Partial")],
                        default="success",
                        max_length=20,
                    ),
                ),
                ("error_message", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(db_index=True, default=django.utils.timezone.now)),
            ],
        ),
        migrations.CreateModel(
            name="RateRecord",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("rate_type", models.CharField(max_length=100)),
                ("rate_value", models.DecimalField(decimal_places=4, max_digits=8)),
                ("effective_date", models.DateField()),
                ("ingestion_ts", models.DateTimeField(db_index=True)),
                ("source_url", models.URLField(blank=True, max_length=1000)),
                ("currency", models.CharField(default="USD", max_length=3)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "provider",
                    models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="rates", to="rates.provider"),
                ),
                (
                    "raw_response",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="cleaned_rates",
                        to="rates.rawrateresponse",
                    ),
                ),
            ],
            options={
                "ordering": ["-effective_date", "-ingestion_ts", "provider__name"],
                "indexes": [
                    models.Index(fields=["provider", "rate_type", "-effective_date", "-ingestion_ts"], name="rate_latest_lookup_idx"),
                    models.Index(fields=["provider", "rate_type", "effective_date"], name="rate_history_idx"),
                    models.Index(fields=["ingestion_ts"], name="rate_ingestion_window_idx"),
                    models.Index(fields=["rate_type", "-effective_date"], name="rate_type_latest_idx"),
                ],
                "constraints": [
                    models.UniqueConstraint(
                        fields=["provider", "rate_type", "rate_value", "effective_date", "source_url", "currency"],
                        name="unique_clean_rate_record",
                    )
                ],
            },
        ),
        migrations.AddIndex(
            model_name="rawrateresponse",
            index=models.Index(fields=["status", "created_at"], name="raw_status_created_idx"),
        ),
    ]
