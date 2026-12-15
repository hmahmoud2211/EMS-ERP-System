"""Every module error code and message key is translated (API_CONVENTIONS §7)."""

import json
import re
from pathlib import Path

import pytest

from app.core.i18n import SUPPORTED_LOCALES, has_message
from app.modules.calendar.exceptions import CalendarError
from app.modules.calendar.permissions import PERMISSIONS

MODULE = Path(__file__).parents[1]
LOCALES = sorted(SUPPORTED_LOCALES)
# Messages a service names itself: `message_key="errors.calendar.time_kind"`.
NAMED = {
    key
    for path in (MODULE / "services").glob("*.py")
    for key in re.findall(r'"(errors\.calendar\.[a-z_]+)"', path.read_text())
}


@pytest.mark.parametrize("locale", LOCALES)
def test_every_error_and_permission_has_a_message(locale: str) -> None:
    assert {"errors.calendar.time_kind"} == NAMED
    keys = NAMED | {f"errors.{code}" for code in CalendarError}
    keys |= {f"permissions.{definition.code}" for definition in PERMISSIONS}
    assert {key for key in keys if not has_message(key, locale)} == set()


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
