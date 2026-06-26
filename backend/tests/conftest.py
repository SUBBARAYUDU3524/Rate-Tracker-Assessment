import os

os.environ.setdefault("DJANGO_SECRET_KEY", "test-secret")
os.environ.setdefault("INGEST_BEARER_TOKEN", "test-token")
os.environ.setdefault("POSTGRES_DB", "rate_tracker")
os.environ.setdefault("POSTGRES_USER", "rate_tracker")
os.environ.setdefault("POSTGRES_PASSWORD", "rate_tracker")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
