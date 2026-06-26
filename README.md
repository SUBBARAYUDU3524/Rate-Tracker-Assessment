# Rate Tracker

Senior full-stack assessment implementation for ingesting, storing, exposing, and visualising interest-rate data.

## Prerequisites

- Docker Desktop
- Docker Compose v2
- The provided `rates_seed.parquet` file in the repository root

## Run Locally

1. Copy the environment file:

```bash
cp .env.example .env
```

2. Replace placeholder secrets in `.env`, especially:

```text
DJANGO_SECRET_KEY
POSTGRES_PASSWORD
INGEST_BEARER_TOKEN
```

3. Start the stack:

```bash
docker compose up --build
```

The API will be available at `http://localhost:8000`.
The dashboard will be available at `http://localhost:3000`.

4. Load the seed data:

```bash
docker compose run --rm api python manage.py seed_data
```

Equivalent helper:

```bash
make seed
```

## Run Tests

```bash
docker compose run --rm api pytest
```

Equivalent helper:

```bash
make test
```

## API

### Latest rates

```http
GET /rates/latest
GET /rates/latest?type=mortgage
```

Returns the most recent rate per provider. Responses are cached for `CACHE_TTL_SECONDS`.

### Rate history

```http
GET /rates/history?provider=Example%20Bank&type=mortgage&from=2026-06-01&to=2026-06-30
```

Returns a paginated history for a provider and rate type. Unbounded result sets are avoided through DRF pagination.

### Webhook ingest

```http
POST /rates/ingest
Authorization: Bearer <INGEST_BEARER_TOKEN>
Content-Type: application/json
```

Example body:

```json
{
  "provider": "Example Bank",
  "rate_type": "mortgage",
  "rate_value": "6.7500",
  "effective_date": "2026-06-25",
  "ingestion_ts": "2026-06-25T12:00:00Z",
  "source_url": "https://example.com/rates",
  "currency": "USD"
}
```

## Architecture

- Django and DRF own the API.
- PostgreSQL stores provider, raw response, and cleaned rate records.
- Redis backs API caching and Celery.
- Celery Beat schedules ingestion locally through Docker Compose.
- Next.js connects to the real API and refreshes data every 60 seconds.

## Notes

The assessment seed file metadata is readable and reports 1,005,000 rows, but local `pyarrow` on the host raised `OSError: Repetition level histogram size mismatch` when reading row groups. The Docker image pins a stable `pyarrow` version and the ingestion command logs a clear failure if the supplied file cannot be decoded. See `DECISIONS.md` for the operational handling.
