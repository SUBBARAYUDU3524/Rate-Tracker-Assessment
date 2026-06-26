# Schema

## providers

Stores one row per rate provider.

Fields:
- `id`
- `name`
- `created_at`

Constraint:
- `name` is unique.

Reasoning:
Provider names are reused across many records, so a provider table avoids repeated text and keeps provider-level joins straightforward.

## raw_rate_responses

Stores raw source payloads, including failed parses and HTTP failures.

Fields:
- `id`
- `source_url`
- `external_id`
- `payload`
- `status`
- `error_message`
- `created_at`

Indexes:
- `external_id`
- `status, created_at`

Reasoning:
Raw payload storage makes failed parses replayable and gives reviewers a way to inspect source data separately from cleaned records.

## rate_records

Stores cleaned rate data used by the API.

Fields:
- `id`
- `provider_id`
- `raw_response_id`
- `rate_type`
- `rate_value`
- `effective_date`
- `ingestion_ts`
- `source_url`
- `currency`
- `created_at`
- `updated_at`

Indexes:
- `provider, rate_type, effective_date desc, ingestion_ts desc`
- `provider, rate_type, effective_date`
- `ingestion_ts`
- `rate_type, effective_date desc`

Unique constraint:
- `provider, rate_type, rate_value, effective_date, source_url, currency`

Queries supported:
- Latest rate per provider: uses provider/type/date ordering.
- Rate change over the last 30 days: uses provider/type/effective-date lookup.
- All records ingested in a 24-hour window: uses `ingestion_ts`.

Tradeoff:
The unique key is intentionally pragmatic for this assessment. In a production source system, I would prefer a stable source-provided record identifier plus source-system versioning.
