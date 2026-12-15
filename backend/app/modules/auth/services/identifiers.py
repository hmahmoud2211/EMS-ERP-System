"""The account behind a sign-in identifier: an email address or an employee code (SECURITY §3.1).

Employee codes work only where the employee's organization allows them (`auth.employee_id_login`,
on by default, D-074). Elsewhere a code finds no account, so it fails like an unknown one.
"""

import uuid
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.interface import login_account
from app.modules.users.interface import find_user_id_by_email
from app.shared.services.configuration import ConfigurationSource, FeatureFlagDefinition

EMPLOYEE_ID_LOGIN: Final = FeatureFlagDefinition("auth.employee_id_login", default=True)
# Read by the app: whether a user may unlock it with the device's biometrics (P1-25).
BIOMETRIC_UNLOCK: Final = FeatureFlagDefinition("auth.biometric_unlock", default=True)
FLAGS: Final = (EMPLOYEE_ID_LOGIN, BIOMETRIC_UNLOCK)


def normalize_identifier(identifier: str) -> str:
    """Emails in lower case, employee codes in upper case (A-010)."""
    value = identifier.strip()
    return value.lower() if "@" in value else value.upper()


async def account_id_for(
    session: AsyncSession, identifier: str, configuration: ConfigurationSource | None
) -> uuid.UUID | None:
    """`identifier` must already be normalized."""
    if "@" in identifier:
        return await find_user_id_by_email(session, identifier)
    login = await login_account(session, identifier)
    if login is None:
        return None
    if configuration is not None:
        current = await configuration.for_organization(session, login.organization_id)
        if not current.flag(EMPLOYEE_ID_LOGIN.key):
            return None
    return login.user_id
