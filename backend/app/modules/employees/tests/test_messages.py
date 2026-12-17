"""Every module error code and permission is translated (API_CONVENTIONS §7)."""

import pytest

from app.core.i18n import SUPPORTED_LOCALES, has_message
from app.modules.employees.exceptions import EmployeesError
from app.modules.employees.permissions import PERMISSIONS
from app.modules.employees.services.imports.problems import ImportProblem


@pytest.mark.parametrize("locale", sorted(SUPPORTED_LOCALES))
def test_every_error_and_permission_has_a_message(locale: str) -> None:
    keys = {f"errors.{code}" for code in (*EmployeesError, *ImportProblem)}
    keys |= {f"permissions.{definition.code}" for definition in PERMISSIONS}
    assert {key for key in keys if not has_message(key, locale)} == set()
