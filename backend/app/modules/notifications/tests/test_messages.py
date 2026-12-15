"""The module's catalogs, and the texts of every installed notification type (D-091)."""

import json
import string
from pathlib import Path
from typing import Any

import pytest

from app.core.i18n import SUPPORTED_LOCALES, has_message, translate
from app.main import build_registry
from app.modules.notifications.permissions import PERMISSIONS
from app.modules.notifications.services import rendering
from app.modules.notifications.services.delivery import EMAIL

LOCALES = sorted(SUPPORTED_LOCALES)
TYPES = build_registry().notifications
each_locale = pytest.mark.parametrize("locale", LOCALES)


def _placeholders(text: str) -> set[str]:
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


@each_locale
def test_every_text_the_code_uses_exists(locale: str) -> None:
    keys = [f"permissions.{definition.code}" for definition in PERMISSIONS]
    keys += [f"{rendering.FALLBACK}.{part}" for part in ("title", "body", "preview")]
    keys += [f"{EMAIL}.body", f"{EMAIL}.action"]
    for key in keys:
        assert has_message(key, locale), key


@each_locale
@pytest.mark.parametrize("code", sorted(TYPES.types))
def test_every_installed_type_has_texts_and_its_preview_names_nothing(
    code: str, locale: str
) -> None:
    """A type added without texts, or whose email could show a value, fails here."""
    kind = TYPES.types[code]
    for part in ("title", "body", "preview"):
        assert has_message(kind.text_key(part), locale), kind.text_key(part)
    assert _placeholders(translate(kind.text_key("preview"), locale)) == set()


def test_the_values_a_notification_stores_stay_in_the_app() -> None:
    values = {"reference": "SYN-1"}
    code = "approvals.task_assigned"
    assert rendering.body(TYPES, code, "en", values) == "SYN-1 is waiting for your approval."
    assert "SYN-1" not in rendering.preview(TYPES, code, "en")
    # Values are shown as they are: braces in one are not read as a placeholder.
    assert "{id}" in rendering.body(TYPES, code, "en", {"reference": "{id}"})


def test_both_catalogs_have_the_same_keys() -> None:
    def keys(node: dict[str, Any], prefix: str = "") -> set[str]:
        found: set[str] = set()
        for name, value in node.items():
            path = f"{prefix}{name}"
            found |= keys(value, f"{path}.") if isinstance(value, dict) else {path}
        return found

    folder = Path(__file__).parents[1] / "locales"
    first, second = [json.loads((folder / f"{locale}.json").read_text()) for locale in LOCALES]
    assert keys(first) == keys(second)
