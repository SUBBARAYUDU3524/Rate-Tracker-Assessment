# Decisions

## Assumptions

I assumed rates are percentage-like numeric values where valid values are greater than 0 and less than or equal to 100.

I assumed `provider + rate_type + effective_date` is the main access pattern for history, while `ingestion_ts` is the main operational access pattern for replay and audits.

I assumed the seed file is source data, not a perfect truth table. Invalid rows should be captured as raw responses with errors instead of crashing the whole job.

## Idempotency Strategy

The ingestion path normalizes every row before writing. A cleaned record is considered duplicate when this tuple already exists:

```text
provider, rate_type, rate_value, effective_date, source_url, currency
```

Duplicate rows are skipped by `get_or_create`, so running `python manage.py seed_data` multiple times does not create duplicate rate history. Bad rows are written to `raw_rate_responses` with `status=failed` and an error message.

The brief mentions that the seed file contains multiple issues. This implementation handles missing required fields, invalid dates, invalid timestamps, non-numeric rates, and out-of-range rate values. During local inspection, the supplied Parquet file also triggered `OSError: Repetition level histogram size mismatch` with host `pyarrow`. The Docker image pins its own Parquet reader version, and if a decode-level file error remains, the ingestion job logs `ingestion_error` with the file path and exits non-zero instead of silently succeeding.

## Cache Invalidation

`GET /rates/latest` is cached because it is likely to be the most frequently read endpoint. Cache keys include a lightweight version number. Any successful write through `POST /rates/ingest` or the seed importer increments that version so future reads use fresh keys.

## Scheduler Tradeoff

I chose Celery Beat over cron because the stack already needs Redis for caching and because Celery keeps the scheduled ingestion path inside the application runtime. This makes local `docker compose up` closer to production behavior and gives one place to configure retries/logging later.

## Conscious Tradeoff

I used a simple bearer token for the ingest webhook because the assessment explicitly allows no external auth service. A production version would rotate tokens, store hashed token records, and likely put the endpoint behind gateway-level request signing.

## With More Time

I would add a replay UI or admin action for failed `raw_rate_responses`, so operators could fix parser logic and reprocess only failed source payloads instead of re-running the full seed file.
