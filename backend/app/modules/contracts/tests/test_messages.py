"""Every module error code, permission, and notice is translated (API_CONVENTIONS §7)."""

import json
from pathlib import Path

import pytest

from app.core.i18n import SUPPORTED_LOCALES, has_message
from app.modules.contracts.exceptions import ContractError
from app.modules.contracts.permissions import PERMISSIONS
from app.modules.contracts.services.notices import NOTIFICATION_TYPES

MODULE = Path(__file__).parents[1]
LOCALES = sorted(SUPPORTED_LOCALES)


@pytest.mark.parametrize("locale", LOCALES)
def test_every_error_permission_and_notice_has_a_message(locale: str) -> None:
    for code in ContractError:
        assert has_message(f"errors.{code}", locale), code
    for definition in PERMISSIONS:
        assert has_message(f"permissions.{definition.code}", locale), definition.code
    for kind in NOTIFICATION_TYPES:
        for part in ("title", "body", "preview"):
            assert has_message(f"notifications.{kind.code}.{part}", locale), kind.code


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
