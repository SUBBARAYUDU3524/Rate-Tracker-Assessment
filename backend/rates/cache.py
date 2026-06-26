from django.core.cache import cache

LATEST_CACHE_VERSION_KEY = "rates:latest:version"


def latest_cache_key(rate_type: str | None) -> str:
    version = cache.get(LATEST_CACHE_VERSION_KEY, 1)
    normalized_type = (rate_type or "all").lower()
    return f"rates:latest:v{version}:{normalized_type}"


def invalidate_latest_cache() -> None:
    try:
        cache.incr(LATEST_CACHE_VERSION_KEY)
    except ValueError:
        cache.set(LATEST_CACHE_VERSION_KEY, 2, None)
