import json
import logging
import sys

from app.core.logging import REDACTED, JsonFormatter, redact
from app.core.request_context import request_id_var


def test_redacts_sensitive_keys_at_any_depth() -> None:
    payload = {
        "email": "synthetic@example.test",
        "password": "synthetic-password",
        "nested": {"Authorization": "Bearer synthetic", "items": [{"refresh_token": "x"}]},
        "basic_salary": "1000.00",
    }
    assert redact(payload) == {
        "email": "synthetic@example.test",
        "password": REDACTED,
        "nested": {"Authorization": REDACTED, "items": [{"refresh_token": REDACTED}]},
        "basic_salary": REDACTED,
    }


def make_record(**extra: object) -> logging.LogRecord:
    record = logging.LogRecord("ems.test", logging.INFO, __file__, 1, "Signed in", None, None)
    for key, value in extra.items():
        setattr(record, key, value)
    return record


def test_formats_one_json_object_with_context_and_redacted_extras() -> None:
    token = request_id_var.set("0193b1e2-7c4a-7d10-8a2b-3c4d5e6f7a80")
    try:
        line = JsonFormatter().format(make_record(user_email="a@example.test", otp="123456"))
    finally:
        request_id_var.reset(token)

    entry = json.loads(line)
    assert entry["message"] == "Signed in"
    assert entry["level"] == "info"
    assert entry["request_id"] == "0193b1e2-7c4a-7d10-8a2b-3c4d5e6f7a80"
    assert entry["timestamp"].endswith("Z")
    assert entry["user_email"] == "a@example.test"
    assert entry["otp"] == REDACTED
    assert "123456" not in line


def test_includes_the_exception_traceback() -> None:
    try:
        raise RuntimeError("synthetic failure")
    except RuntimeError:
        exc_info = sys.exc_info()
    record = logging.LogRecord("ems.test", logging.ERROR, __file__, 1, "Failed", None, exc_info)
    entry = json.loads(JsonFormatter().format(record))
    assert "RuntimeError: synthetic failure" in entry["exception"]
