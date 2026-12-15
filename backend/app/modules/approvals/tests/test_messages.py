"""Every module error code and message key is translated (API_CONVENTIONS §7)."""

import json
import re
from pathlib import Path

import pytest

from app.core.i18n import SUPPORTED_LOCALES, has_message
from app.modules.approvals.exceptions import ApprovalsError
from app.modules.approvals.permissions import PERMISSIONS

MODULE = Path(__file__).parents[1]
# Every `errors.approvals.<key>` the module's code names, such as a field problem's message.
KEYS = sorted(
    {
        key
        for source in MODULE.rglob("*.py")
        if "tests" not in source.parts
        # `f"errors.approvals.condition_{name}"` builds the condition keys, listed below.
        for key in re.findall(r"errors\.approvals\.[a-z_]+(?![a-z_{])", source.read_text())
    }
    | {
        f"errors.approvals.condition_{name}"
        for name in ("unknown_fact", "operator", "currency", "value", "too_complex")
    }
    # The form checks and the request-type checks name their keys too (D-090).
    | {
        f"errors.approvals.{name}"
        for name in (
            *("form_key_reserved", "form_amount", "form_bounds", "form_currency"),
            *("unknown_entity_type", "request_type_workflow", "request_type_form"),
        )
    }
)
LOCALES = sorted(SUPPORTED_LOCALES)


@pytest.mark.parametrize("code", list(ApprovalsError))
@pytest.mark.parametrize("locale", LOCALES)
def test_every_error_has_a_message(code: ApprovalsError, locale: str) -> None:
    assert has_message(f"errors.{code}", locale)


@pytest.mark.parametrize("key", KEYS)
@pytest.mark.parametrize("locale", LOCALES)
def test_every_message_key_the_code_uses_exists(key: str, locale: str) -> None:
    assert has_message(key, locale)


@pytest.mark.parametrize("locale", LOCALES)
def test_every_permission_is_described(locale: str) -> None:
    for definition in PERMISSIONS:
        assert has_message(f"permissions.{definition.code}", locale)


def test_both_catalogs_have_the_same_keys() -> None:
    def keys(node: dict[str, object], prefix: str = "") -> set[str]:
        found: set[str] = set()
        for name, value in node.items():
            path = f"{prefix}{name}"
            found |= keys(value, f"{path}.") if isinstance(value, dict) else {path}
        return found

    catalogs = [
        json.loads((MODULE / "locales" / f"{locale}.json").read_text()) for locale in LOCALES
    ]
    assert keys(catalogs[0]) == keys(catalogs[1])
