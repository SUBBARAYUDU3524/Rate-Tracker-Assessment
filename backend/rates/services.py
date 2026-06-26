from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterable

import pandas as pd
import pyarrow.parquet as pq
import requests
from django.db import IntegrityError, transaction
from django.utils import timezone

from .cache import invalidate_latest_cache
from .models import Provider, RateRecord, RawRateResponse

logger = logging.getLogger(__name__)


@dataclass
class IngestionResult:
    rows_seen: int = 0
    inserted: int = 0
    skipped: int = 0
    errors: int = 0


class RateParseError(ValueError):
    pass


def json_safe(value):
    if value is None:
        return None
    if isinstance(value, (datetime, date, pd.Timestamp)):
        if pd.isna(value):
            return None
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, dict):
        return {str(key): json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    if pd.isna(value):
        return None
    return value


def normalize_rate_row(row: dict) -> dict:
    required_fields = ["provider", "rate_type", "rate_value", "effective_date"]
    missing = [field for field in required_fields if row.get(field) in (None, "")]
    if missing:
        raise RateParseError(f"Missing required fields: {', '.join(missing)}")

    try:
        rate_value = Decimal(str(row["rate_value"]))
    except (InvalidOperation, TypeError) as exc:
        raise RateParseError("rate_value is not numeric") from exc

    if rate_value <= 0 or rate_value > 100:
        raise RateParseError("rate_value must be between 0 and 100")

    effective_date = pd.to_datetime(row["effective_date"], errors="coerce")
    if pd.isna(effective_date):
        raise RateParseError("effective_date is invalid")

    ingestion_ts = pd.to_datetime(row.get("ingestion_ts") or timezone.now(), errors="coerce", utc=True)
    if pd.isna(ingestion_ts):
        raise RateParseError("ingestion_ts is invalid")

    return {
        "provider": str(row["provider"]).strip(),
        "rate_type": str(row["rate_type"]).strip().lower(),
        "rate_value": rate_value.quantize(Decimal("0.0001")),
        "effective_date": effective_date.date(),
        "ingestion_ts": ingestion_ts.to_pydatetime(),
        "source_url": str(row.get("source_url") or ""),
        "raw_response_id": str(row.get("raw_response_id") or ""),
        "currency": str(row.get("currency") or "USD").upper()[:3],
    }


def fetch_rate_source(url: str, timeout_seconds: int = 10) -> RawRateResponse:
    try:
        response = requests.get(url, timeout=timeout_seconds)
        response.raise_for_status()
    except requests.Timeout as exc:
        return RawRateResponse.objects.create(
            source_url=url,
            status=RawRateResponse.STATUS_FAILED,
            payload={},
            error_message=f"timeout: {exc}",
        )
    except requests.RequestException as exc:
        return RawRateResponse.objects.create(
            source_url=url,
            status=RawRateResponse.STATUS_FAILED,
            payload={},
            error_message=f"http_error: {exc}",
        )

    try:
        payload = response.json()
    except ValueError:
        payload = {"body": response.text}

    return RawRateResponse.objects.create(
        source_url=url,
        status=RawRateResponse.STATUS_SUCCESS,
        payload=payload,
    )


def persist_rate(row: dict, raw_payload: dict | None = None) -> tuple[RateRecord | None, bool]:
    clean = normalize_rate_row(row)
    with transaction.atomic():
        provider, _ = Provider.objects.get_or_create(name=clean["provider"])
        raw_response = RawRateResponse.objects.create(
            source_url=clean["source_url"],
            external_id=clean["raw_response_id"],
            payload=json_safe(raw_payload or row),
            status=RawRateResponse.STATUS_SUCCESS,
        )
        try:
            record, created = RateRecord.objects.get_or_create(
                provider=provider,
                rate_type=clean["rate_type"],
                rate_value=clean["rate_value"],
                effective_date=clean["effective_date"],
                source_url=clean["source_url"],
                currency=clean["currency"],
                defaults={
                    "ingestion_ts": clean["ingestion_ts"],
                    "raw_response": raw_response,
                },
            )
        except IntegrityError:
            return None, False
    if created:
        invalidate_latest_cache()
    return record, created


def iter_parquet_rows(path: Path, batch_size: int = 5000) -> Iterable[dict]:
    parquet_file = pq.ParquetFile(path)
    for batch in parquet_file.iter_batches(batch_size=batch_size):
        frame = batch.to_pandas()
        for row in frame.to_dict(orient="records"):
            yield row


def seed_rates_from_parquet(path: str | Path, batch_size: int = 5000, limit: int | None = None) -> IngestionResult:
    path = Path(path)
    result = IngestionResult()
    logger.info("ingestion job started", extra={"event": "ingestion_start", "path": str(path)})
    try:
        rows = iter_parquet_rows(path, batch_size=batch_size)
        for row in rows:
            if limit is not None and result.rows_seen >= limit:
                break
            result.rows_seen += 1
            try:
                _, created = persist_rate(row)
                if created:
                    result.inserted += 1
                else:
                    result.skipped += 1
            except RateParseError as exc:
                result.errors += 1
                RawRateResponse.objects.create(
                    source_url=str(row.get("source_url") or ""),
                    external_id=str(row.get("raw_response_id") or ""),
                    payload=json_safe(row),
                    status=RawRateResponse.STATUS_FAILED,
                    error_message=str(exc),
                )
            except Exception:
                result.errors += 1
                logger.exception("unexpected ingestion row failure", extra={"event": "ingestion_row_error"})
    except Exception:
        logger.exception("ingestion job failed", extra={"event": "ingestion_error", "path": str(path)})
        raise
    logger.info(
        "ingestion job completed",
        extra={
            "event": "ingestion_end",
            "rows": result.rows_seen,
            "inserted": result.inserted,
            "skipped": result.skipped,
            "errors": result.errors,
        },
    )
    if result.inserted:
        invalidate_latest_cache()
    return result
