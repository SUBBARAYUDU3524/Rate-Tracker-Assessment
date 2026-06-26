from decimal import Decimal

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from rates.models import Provider, RateRecord


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def sample_rates(db):
    provider = Provider.objects.create(name="Example Bank")
    RateRecord.objects.create(
        provider=provider,
        rate_type="mortgage",
        rate_value=Decimal("6.5000"),
        effective_date="2026-06-24",
        ingestion_ts="2026-06-24T12:00:00Z",
        source_url="https://example.com/rates",
        currency="USD",
    )
    RateRecord.objects.create(
        provider=provider,
        rate_type="mortgage",
        rate_value=Decimal("6.7500"),
        effective_date="2026-06-25",
        ingestion_ts="2026-06-25T12:00:00Z",
        source_url="https://example.com/rates",
        currency="USD",
    )
    return provider


@pytest.mark.django_db
def test_latest_rates_is_public(api_client, sample_rates):
    response = api_client.get(reverse("rates-latest"))

    assert response.status_code == 200
    assert response.data["count"] == 1
    assert response.data["results"][0]["rate_value"] == "6.7500"


@pytest.mark.django_db
def test_history_requires_provider_and_type(api_client):
    response = api_client.get(reverse("rates-history"))

    assert response.status_code == 400
    assert "provider" in response.data["errors"]


@pytest.mark.django_db
def test_history_returns_paginated_records(api_client, sample_rates):
    response = api_client.get(
        reverse("rates-history"),
        {"provider": "Example Bank", "type": "mortgage", "from": "2026-06-01", "to": "2026-06-30"},
    )

    assert response.status_code == 200
    assert response.data["count"] == 2


@pytest.mark.django_db
def test_ingest_requires_bearer_token(api_client):
    response = api_client.post(reverse("rates-ingest"), {}, format="json")

    assert response.status_code in {401, 403}


@pytest.mark.django_db
def test_ingest_accepts_valid_bearer_token(api_client, settings):
    settings.INGEST_BEARER_TOKEN = "test-token"
    payload = {
        "provider": "Webhook Bank",
        "rate_type": "savings",
        "rate_value": "4.25",
        "effective_date": "2026-06-25",
        "ingestion_ts": "2026-06-25T12:00:00Z",
        "source_url": "https://example.com/webhook",
        "currency": "USD",
    }

    response = api_client.post(
        reverse("rates-ingest"),
        payload,
        format="json",
        HTTP_AUTHORIZATION="Bearer test-token",
    )

    assert response.status_code == 201
    assert response.data["status"] == "created"
