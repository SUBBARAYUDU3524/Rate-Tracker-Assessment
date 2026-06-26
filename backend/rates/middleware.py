import logging
import time

from django.db import connection

logger = logging.getLogger(__name__)


class QueryTimingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        def wrapper(execute, sql, params, many, context):
            start = time.perf_counter()
            try:
                return execute(sql, params, many, context)
            finally:
                duration_ms = (time.perf_counter() - start) * 1000
                if duration_ms > 200:
                    logger.warning(
                        "slow database query",
                        extra={
                            "event": "slow_query",
                            "duration_ms": round(duration_ms, 2),
                            "path": request.path,
                            "method": request.method,
                        },
                    )

        with connection.execute_wrapper(wrapper):
            response = self.get_response(request)
        return response
