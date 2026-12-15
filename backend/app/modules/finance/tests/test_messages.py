"""Every module error code and message key is translated (API_CONVENTIONS §7)."""

import json
import re
from pathlib import Path

import pytest

from app.core.i18n import SUPPORTED_LOCALES, has_message
from app.modules.finance.exceptions import FinanceError
from app.modules.finance.permissions import PERMISSIONS

MODULE = Path(__file__).parents[1]
LOCALES = sorted(SUPPORTED_LOCALES)
# Messages a service names itself: `message_key="errors.finance.no_rate"`, or the third argument of
# `problem(field, code, "not_postable")`.
SERVICES = "\n".join(path.read_text() for path in (MODULE / "services").glob("*.py"))
NAMED = set(re.findall(r'"(errors\.finance\.[a-z_]+)"', SERVICES)) | {
    f"errors.finance.{name}" for name in re.findall(r'problem\([^()]*?, "([a-z_]+)"', SERVICES)
}


@pytest.mark.parametrize("locale", LOCALES)
def test_every_error_and_permission_has_a_message(locale: str) -> None:
    assert len(NAMED) == 12
    keys = NAMED | {f"errors.{code}" for code in FinanceError}
    keys |= {f"permissions.{definition.code}" for definition in PERMISSIONS}
    assert {key for key in keys if not has_message(key, locale)} == set()


def test_the_catalogs_have_the_same_keys_and_no_others() -> None:
    def keys(node: dict[str, object], prefix: str = "") -> set[str]:
        found: set[str] = set()
        for name, value in node.items():
            path = f"{prefix}{name}"
            found |= keys(value, f"{path}.") if isinstance(value, dict) else {path}
        return found

    catalogs = [
        keys(json.loads((MODULE / "locales" / f"{locale}.json").read_text())) for locale in LOCALES
    ]
    assert catalogs[0] == catalogs[1]
    used = NAMED | {f"errors.{code}" for code in FinanceError}
    used |= {f"permissions.{definition.code}" for definition in PERMISSIONS}
    assert catalogs[0] == used
