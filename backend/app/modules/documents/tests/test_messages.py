"""Every module error code and message key is translated (API_CONVENTIONS §7)."""

import json
import re
from pathlib import Path

import pytest

from app.core.i18n import SUPPORTED_LOCALES, has_message
from app.modules.documents.exceptions import DocumentsError
from app.modules.documents.permissions import PERMISSIONS

MODULE = Path(__file__).parents[1]
# The folder service names its problems: `_refused(field, code, "folder_loop")`.
FOLDER_KEYS = sorted(
    set(re.findall(r'"(folder_[a-z_]+)"', (MODULE / "services" / "folders.py").read_text()))
    - {"folder_id"}
)
LOCALES = sorted(SUPPORTED_LOCALES)


@pytest.mark.parametrize("locale", LOCALES)
def test_every_error_and_problem_has_a_message(locale: str) -> None:
    for code in DocumentsError:
        assert has_message(f"errors.{code}", locale), code
    assert len(FOLDER_KEYS) == 4
    for key in FOLDER_KEYS:
        assert has_message(f"errors.documents.{key}", locale), key


@pytest.mark.parametrize("locale", LOCALES)
def test_every_permission_is_described(locale: str) -> None:
    for definition in PERMISSIONS:
        assert has_message(f"permissions.{definition.code}", locale), definition.code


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
