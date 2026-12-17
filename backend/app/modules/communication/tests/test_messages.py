"""Every module error code and permission is translated (API_CONVENTIONS §7)."""

import json
from pathlib import Path

import pytest

from app.core.i18n import SUPPORTED_LOCALES, has_message
from app.modules.communication.exceptions import CommunicationError
from app.modules.communication.permissions import PERMISSIONS

LOCALES = sorted(SUPPORTED_LOCALES)


@pytest.mark.parametrize("locale", LOCALES)
def test_every_error_and_permission_has_a_message(locale: str) -> None:
    keys = {f"errors.{code}" for code in CommunicationError}
    keys |= {f"permissions.{definition.code}" for definition in PERMISSIONS}
    assert {key for key in keys if not has_message(key, locale)} == set()


def test_both_catalogs_have_the_same_keys() -> None:
    def keys(node: dict[str, object], prefix: str = "") -> set[str]:
        found: set[str] = set()
        for name, value in node.items():
            path = f"{prefix}{name}"
            found |= keys(value, f"{path}.") if isinstance(value, dict) else {path}
        return found

    folder = Path(__file__).parents[1] / "locales"
    catalogs = [json.loads((folder / f"{locale}.json").read_text()) for locale in LOCALES]
    assert keys(catalogs[0]) == keys(catalogs[1])
