import json
from pathlib import Path
from typing import Any

import pytest

from app.core.exceptions import ErrorCode, FieldErrorCode
from app.core.i18n import SUPPORTED_LOCALES, has_message, negotiate_locale, translate

LOCALES_DIR = Path(__file__).resolve().parents[2] / "app" / "core" / "locales"


def flatten(node: dict[str, Any], prefix: str = "") -> set[str]:
    keys: set[str] = set()
    for key, value in node.items():
        path = f"{prefix}{key}"
        keys |= flatten(value, f"{path}.") if isinstance(value, dict) else {path}
    return keys


def test_arabic_and_english_catalogs_have_the_same_keys() -> None:
    catalogs = {
        locale: flatten(json.loads((LOCALES_DIR / f"{locale}.json").read_text("utf-8")))
        for locale in SUPPORTED_LOCALES
    }
    assert catalogs["ar"] == catalogs["en"]


def test_every_error_code_and_field_code_has_a_message() -> None:
    missing = [f"errors.{code}" for code in ErrorCode if not has_message(f"errors.{code}")]
    missing += [f"fields.{code}" for code in FieldErrorCode if not has_message(f"fields.{code}")]
    assert missing == []


def test_translates_into_arabic_and_falls_back_to_the_key() -> None:
    assert translate("errors.not_found", "ar") == "العنصر المطلوب غير موجود."
    assert translate("errors.not_found", "fr") == "The requested item was not found."
    assert translate("errors.no_such_code", "en") == "errors.no_such_code"


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        (None, "en"),
        ("", "en"),
        ("ar", "ar"),
        ("ar-EG,ar;q=0.9,en;q=0.8", "ar"),
        ("en;q=0.4, ar;q=0.9", "ar"),
        ("fr-FR,fr;q=0.9", "en"),
        ("ar;q=abc, en;q=0.5", "en"),
        ("EN-gb", "en"),
    ],
)
def test_negotiates_the_language_from_accept_language(header: str | None, expected: str) -> None:
    assert negotiate_locale(header) == expected
