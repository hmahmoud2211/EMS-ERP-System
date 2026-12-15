"""Structured JSON logs on stdout with automatic redaction (SECURITY §12, ARCHITECTURE §18).

Pass data as `extra={...}` fields, never interpolated into the message: extra fields are redacted
by key, while message text cannot be redacted reliably.
"""

import json
import logging
import sys
from datetime import UTC, datetime
from typing import Any, Final, TextIO

from app.core.request_context import organization_id_var, request_id_var, user_id_var

REDACTED: Final = "[REDACTED]"
# A key is redacted when it contains any of these fragments (case-insensitive).
_SENSITIVE_KEY_FRAGMENTS: Final = (
    "password", "passwd", "secret", "token", "authorization", "cookie", "otp", "recovery_code",
    "api_key", "private_key", "credential", "salary", "iban", "account_number", "national_id",
    "passport", "medical", "payslip", "bank",
)  # fmt: skip
_RECORD_ATTRIBUTES: Final = frozenset(
    vars(logging.LogRecord("", 0, "", 0, "", None, None)).keys()
    | {"message", "asctime", "color_message"}  # Uvicorn adds an ANSI-coloured copy of the message.
)


def is_sensitive_key(key: str) -> bool:
    lowered = key.lower()
    return any(fragment in lowered for fragment in _SENSITIVE_KEY_FRAGMENTS)


def redact(value: Any) -> Any:
    """Returns a copy of value with every sensitive key masked, at any depth."""
    if isinstance(value, dict):
        return {
            key: REDACTED if is_sensitive_key(str(key)) else redact(item)
            for key, item in value.items()
        }
    if isinstance(value, list | tuple):
        return [redact(item) for item in value]
    return value


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, UTC)
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z"),
            "level": record.levelname.lower(),
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": request_id_var.get(),
            "user_id": user_id_var.get(),
            "organization_id": organization_id_var.get(),
        }
        extra = {key: value for key, value in vars(record).items() if key not in _RECORD_ATTRIBUTES}
        payload.update(redact(extra))
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str, ensure_ascii=False)


def setup_logging(level: str, stream: TextIO | None = None) -> None:
    """Routes the root logger and Uvicorn's loggers through one JSON handler, on stdout unless
    another stream is given (the command-line tools keep stdout for their result)."""
    handler = logging.StreamHandler(stream or sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level)
    for name in ("uvicorn", "uvicorn.error"):
        logger = logging.getLogger(name)
        logger.handlers.clear()
        logger.propagate = True
    # Access lines come from RequestContextMiddleware, with the route template and request id.
    logging.getLogger("uvicorn.access").disabled = True
