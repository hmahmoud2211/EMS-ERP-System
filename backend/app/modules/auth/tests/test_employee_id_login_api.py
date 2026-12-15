"""`auth.employee_id_login`: signing in by employee code, per organization (SECURITY §3.1, D-074).

Where the employee's organization turns it off, a code fails like an unknown account, for sign-in
and for password reset alike. The email always works.
"""

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.services.identifiers import EMPLOYEE_ID_LOGIN
from app.modules.auth.tests.api import failure_of, login
from app.modules.employees.tests.api import link_account
from app.modules.employees.tests.factories import StaffFactories
from app.modules.settings.tests.configuration import choose_flag
from app.modules.users.tests.factories import Account
from tests.support.api import error_code
from tests.support.mailpit import emails_to

RESET = "/api/v1/auth/password-reset/request"


async def test_a_code_fails_like_an_unknown_account_where_the_flag_is_off(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    staff = await StaffFactories().organization_with_staff(db_session)
    code = await link_account(db_session, staff.employee_id, member.id)
    await choose_flag(db_session, staff.organization_id, EMPLOYEE_ID_LOGIN.key, enabled=False)

    refused = await login(client, code)
    assert error_code(refused) == (401, "invalid_credentials")
    unknown = await login(client, "SYN-UNKNOWN-1")
    assert failure_of(refused) == failure_of(unknown)
    assert (await login(client, member.email)).status_code == 200


async def test_a_code_sends_no_reset_email_where_the_flag_is_off(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    staff = await StaffFactories().organization_with_staff(db_session)
    code = await link_account(db_session, staff.employee_id, member.id)
    await choose_flag(db_session, staff.organization_id, EMPLOYEE_ID_LOGIN.key, enabled=False)

    response = await client.post(RESET, json={"identifier": code})
    assert (response.status_code, response.content) == (202, b"")
    assert await emails_to(member.email, expected=0) == []


async def test_the_deployment_can_turn_codes_off_and_an_organization_back_on(
    client: httpx.AsyncClient, db_session: AsyncSession, member: Account
) -> None:
    staff = await StaffFactories().organization_with_staff(db_session)
    code = await link_account(db_session, staff.employee_id, member.id)
    await choose_flag(db_session, None, EMPLOYEE_ID_LOGIN.key, enabled=False)
    await choose_flag(db_session, staff.organization_id, EMPLOYEE_ID_LOGIN.key, enabled=True)
    assert (await login(client, code)).status_code == 200
