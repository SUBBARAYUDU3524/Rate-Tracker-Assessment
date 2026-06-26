import json
import logging
import traceback


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key in ("event", "duration_ms", "path", "method", "rows", "inserted", "skipped", "errors"):
            if hasattr(record, key):
                payload[key] = getattr(record, key)
        if record.exc_info:
            exc_type, exc_value, _exc_tb = record.exc_info
            payload["exception"] = "".join(traceback.format_exception_only(exc_type, exc_value)).strip()
        return json.dumps(payload, default=str)
