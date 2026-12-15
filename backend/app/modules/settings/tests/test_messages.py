"""Every module error code is translated (API_CONVENTIONS §7)."""

import pytest

from app.core.i18n import SUPPORTED_LOCALES, has_message
from app.modules.settings.exceptions import SettingsError


@pytest.mark.parametrize("code", list(SettingsError))
@pytest.mark.parametrize("locale", sorted(SUPPORTED_LOCALES))
def test_every_error_has_a_message(code: SettingsError, locale: str) -> None:
    assert has_message(f"errors.{code}", locale)
