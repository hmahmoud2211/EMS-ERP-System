import json
import re
from pathlib import Path
from typing import Any

import pytest

from app.core.exceptions import ErrorCode, FieldErrorCode
from app.core.i18n import (
    SUPPORTED_LOCALES,
    CatalogError,
    _module_messages,
    has_message,
    negotiate_locale,
    translate,
)

APP_DIR = Path(__file__).resolve().parents[2] / "app"
LOCALES_DIR = APP_DIR / "core" / "locales"
MODULE_CATALOG_DIRS = sorted(path.parent for path in APP_DIR.glob("modules/*/locales/en.json"))


# A date beside Arabic letters: its parts trade places unless it is isolated (U+2066 to U+2069).
ISOLATED = re.compile("\u2066[^\u2069]*\u2069")
DATE = re.compile(r"\d-\d+-\d")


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


@pytest.mark.parametrize("directory", MODULE_CATALOG_DIRS, ids=lambda path: path.parent.name)
def test_each_module_catalog_has_the_same_keys_in_both_languages(directory: Path) -> None:
    catalogs = {
        locale: flatten(json.loads((directory / f"{locale}.json").read_text("utf-8")))
        for locale in SUPPORTED_LOCALES
    }
    assert catalogs["ar"] == catalogs["en"]


@pytest.mark.parametrize(
    "directory", [LOCALES_DIR, *MODULE_CATALOG_DIRS], ids=lambda path: path.parent.name
)
def test_dates_keep_their_order_in_arabic_texts(directory: Path) -> None:
    """Without isolation 2026-01-31 is read as 31-01-2026."""
    texts = json.dumps(json.loads((directory / "ar.json").read_text("utf-8")), ensure_ascii=False)
    assert not DATE.search(ISOLATED.sub("", texts))


@pytest.mark.parametrize(
    ("locale", "shown"),
    [
        ("en", "from 2026-12-27 to 2026-12-29"),
        ("ar", "من \u20662026-12-27\u2069 إلى \u20662026-12-29\u2069"),
    ],
    ids=["en", "ar"],
)
def test_a_date_put_into_a_message_keeps_its_order(locale: str, shown: str) -> None:
    values = {"number": "LVE-2026-00004", "starts_on": "2026-12-27", "ends_on": "2026-12-29"}
    text = translate("notifications.leave.entered.body", locale, values)
    assert shown in text
    assert " LVE-2026-00004 " in text, "a number that starts with letters needs no help"


def test_module_messages_are_merged_under_their_own_namespace() -> None:
    assert MODULE_CATALOG_DIRS, "the organizations module ships a catalog"
    for directory in MODULE_CATALOG_DIRS:
        module_id = directory.parent.name
        for locale in SUPPORTED_LOCALES:
            data = json.loads((directory / f"{locale}.json").read_text("utf-8"))
            for section, content in data.items():
                for key in flatten(content[module_id]):
                    assert has_message(f"{section}.{module_id}.{key}", locale)


@pytest.mark.parametrize(
    "data",
    [
        {"errors": {"other_module": {"code": "Message"}}},
        {"errors": {"organizations": {}, "not_found": "Replaces a core message"}},
        {"errors": {"organizations": {}}, "fields": {"required": "Replaces a core message"}},
        {"errors": "not an object"},
        {"emails": {"other_module": {"subject": "Message"}}},
        {},
    ],
)
def test_a_module_catalog_cannot_leave_its_namespace(data: dict[str, Any]) -> None:
    with pytest.raises(CatalogError):
        _module_messages("organizations", data)


def test_fills_message_parameters_only_when_every_placeholder_has_a_value() -> None:
    key = "fields.current_version"
    assert translate(key, "en", {"current_version": 4}) == "The current version is 4."
    assert translate(key, "ar", {"current_version": 4}) == "الإصدار الحالي هو 4."
    assert translate(key, "en") == "The current version is {current_version}."
    assert translate(key, "en", {"other": 1}) == "The current version is {current_version}."
    assert translate("errors.not_found", "en", {"unused": 1}) == translate("errors.not_found", "en")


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
