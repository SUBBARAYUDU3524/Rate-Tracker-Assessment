from decimal import Decimal
from datetime import date

import pandas as pd
import pytest
import responses

from rates.models import RawRateResponse
from rates.services import RateParseError, fetch_rate_source, json_safe, normalize_rate_row, persist_rate


def test_normalize_rate_row_matches_known_fixture():
    row = {
        "provider": "Example Bank",
        "rate_type": "Mortgage",
        "rate_value": "6.875",
        "effective_date": "2026-06-25",
        "ingestion_ts": "2026-06-25T12:00:00Z",
        "source_url": "https://example.com/rates",
        "raw_response_id": "fixture-1",
        "currency": "usd",
    }

    parsed = normalize_rate_row(row)

    assert parsed["provider"] == "Example Bank"
    assert parsed["rate_type"] == "mortgage"
    assert parsed["rate_value"] == Decimal("6.8750")
    assert parsed["currency"] == "USD"


def test_normalize_rate_row_rejects_bad_rate():
    with pytest.raises(RateParseError):
        normalize_rate_row(
            {
                "provider": "Example Bank",
                "rate_type": "mortgage",
                "rate_value": "-1",
                "effective_date": "2026-06-25",
            }
        )


def test_json_safe_converts_parquet_scalar_values():
    payload = json_safe(
        {
            "effective_date": date(2026, 6, 25),
            "ingestion_ts": pd.Timestamp("2026-06-25T12:00:00Z"),
            "rate_value": Decimal("6.7500"),
            "missing": pd.NaT,
        }
    )

    assert payload == {
        "effective_date": "2026-06-25",
        "ingestion_ts": "2026-06-25T12:00:00+00:00",
        "rate_value": "6.7500",
        "missing": None,
    }


@pytest.mark.django_db
def test_persist_rate_is_idempotent():
    row = {
        "provider": "Example Bank",
        "rate_type": "mortgage",
        "rate_value": "6.5",
        "effective_date": "2026-06-25",
        "ingestion_ts": "2026-06-25T12:00:00Z",
        "source_url": "https://example.com/rates",
        "raw_response_id": "fixture-1",
        "currency": "USD",
    }

    first, first_created = persist_rate(row)
    second, second_created = persist_rate(row)

    assert first_created is True
    assert second_created is False
    assert second.id == first.id


@pytest.mark.django_db
@responses.activate
def test_fetch_rate_source_handles_http_success():
    responses.add(
        responses.GET,
        "https://example.com/rates",
        json={"provider": "Example Bank", "rate": 6.5},
        status=200,
    )

    raw = fetch_rate_source("https://example.com/rates")

    assert raw.status == RawRateResponse.STATUS_SUCCESS
    assert raw.payload["provider"] == "Example Bank"


@pytest.mark.django_db
@responses.activate
def test_fetch_rate_source_handles_http_error_without_crashing():
    responses.add(responses.GET, "https://example.com/rates", status=503)

    raw = fetch_rate_source("https://example.com/rates")

    assert raw.status == RawRateResponse.STATUS_FAILED
    assert "http_error" in raw.error_message
