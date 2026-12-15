"""`bootstrap-admin`: the first super admin, once (SECURITY §3, PERMISSIONS §5; D-075)."""

import uuid

import pytest
from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.cli.bootstrap_admin import bootstrap_admin
from app.cli.inputs import CliError
from app.cli.runtime import Runtime
from app.core.exceptions import AppError
from app.modules.access.models import Role, RoleAssignment
from app.modules.access.services.effective import effective_access
from app.modules.access.services.provisioning import system_role_holders
from app.modules.organizations.models import Organization
from app.modules.organizations.tests.factories import OrganizationFactory
from app.modules.users.models import User
from app.modules.users.services.passwords import passwords_for
from app.shared.models.audit import SecurityEvent, SecurityEventType
from tests.cli.conftest import ADMIN, ORGANIZATION, PASSWORD, given

EMAIL = ADMIN["EMS_ADMIN_EMAIL"].lower()


async def count(session: AsyncSession, model: type[object]) -> int:
    return int((await session.execute(select(func.count()).select_from(model))).scalar_one())


async def admin(session: AsyncSession) -> User:
    return (await session.execute(select(User).where(User.email == EMAIL))).scalar_one()


async def test_creates_the_organization_the_account_and_the_system_role(
    runtime: Runtime, db_session: AsyncSession
) -> None:
    message = await bootstrap_admin(runtime, given(**ADMIN, **ORGANIZATION))

    assert f"Created the super admin {EMAIL} in organization SYN-FIRST" in message
    assert PASSWORD not in message
    organization = (
        await db_session.execute(select(Organization).where(Organization.code == "SYN-FIRST"))
    ).scalar_one()
    assert organization.legal_name_en == "Synthetic First Organization"
    assert organization.legal_name_ar is None
    user = await admin(db_session)
    assert user.display_name == "Synthetic First Admin"
    assert not user.must_change_password
    assert user.password_hash is not None
    assert await passwords_for(runtime.settings).verify(user.password_hash, PASSWORD)

    assignment = (
        await db_session.execute(
            select(RoleAssignment, Role.code).join(Role).where(RoleAssignment.user_id == user.id)
        )
    ).one()
    assert assignment[1] == "super_admin"
    assert assignment[0].organization_id == organization.id
    assert assignment[0].scope_type == "organization"
    assert await system_role_holders(db_session) == [user.id]
    event = (
        await db_session.execute(
            select(SecurityEvent).where(
                SecurityEvent.event_type == SecurityEventType.ROLE_ASSIGNED,
                SecurityEvent.user_id == user.id,
            )
        )
    ).scalar_one()
    assert event.organization_id == organization.id
    assert event.details is not None
    assert event.details["role_code"] == "super_admin"


async def test_until_mfa_is_on_the_super_admin_is_refused_everything(
    runtime: Runtime, db_session: AsyncSession
) -> None:
    await bootstrap_admin(runtime, given(**ADMIN, **ORGANIZATION))
    user = await admin(db_session)
    (organization_id,) = await system_role_holders_organizations(db_session, user.id)

    access = await effective_access(db_session, runtime.registry, user.id, organization_id)

    assert access.mfa_enrollment_required
    assert access.permissions == {}


async def system_role_holders_organizations(
    session: AsyncSession, user_id: uuid.UUID
) -> list[uuid.UUID]:
    statement = select(RoleAssignment.organization_id).where(RoleAssignment.user_id == user_id)
    return list((await session.execute(statement)).scalars())


async def test_a_second_run_with_the_same_email_changes_nothing(
    runtime: Runtime, db_session: AsyncSession
) -> None:
    await bootstrap_admin(runtime, given(**ADMIN, **ORGANIZATION))
    before = [await count(db_session, model) for model in (Organization, User, RoleAssignment)]

    # No password or organization this time: nothing is asked for that isn't needed.
    message = await bootstrap_admin(runtime, given(EMS_ADMIN_EMAIL=EMAIL.upper()))

    assert message.endswith(f"{EMAIL} is already a super admin. Nothing else changed.")
    assert "Permissions are up to date" in message
    after = [await count(db_session, model) for model in (Organization, User, RoleAssignment)]
    assert after == before


async def test_another_email_is_refused_once_a_super_admin_exists(runtime: Runtime) -> None:
    await bootstrap_admin(runtime, given(**ADMIN, **ORGANIZATION))
    other = {**ADMIN, "EMS_ADMIN_EMAIL": "second.admin@ems-test.example"}

    with pytest.raises(CliError, match="A super admin already exists"):
        await bootstrap_admin(runtime, given(**other, **ORGANIZATION))


async def test_an_existing_account_is_not_taken_over(
    runtime: Runtime, db_session: AsyncSession
) -> None:
    await bootstrap_admin(runtime, given(**ADMIN, **ORGANIZATION))
    await db_session.execute(delete(RoleAssignment))
    users = await count(db_session, User)

    with pytest.raises(CliError, match="already exists"):
        await bootstrap_admin(runtime, given(**ADMIN, **ORGANIZATION))
    assert await count(db_session, User) == users


async def test_uses_the_only_organization(runtime: Runtime, db_session: AsyncSession) -> None:
    existing = await OrganizationFactory().create(db_session, code="SYN-ONLY")

    message = await bootstrap_admin(runtime, given(**ADMIN))

    assert "in organization SYN-ONLY" in message
    assert await count(db_session, Organization) == 1
    user = await admin(db_session)
    assert await system_role_holders_organizations(db_session, user.id) == [existing.id]


async def test_with_several_organizations_the_code_chooses(
    runtime: Runtime, db_session: AsyncSession
) -> None:
    factory = OrganizationFactory()
    await factory.create(db_session, code="SYN-ONE")
    chosen = await factory.create(db_session, code="SYN-TWO")

    with pytest.raises(CliError, match="set EMS_ORGANIZATION_CODE"):
        await bootstrap_admin(runtime, given(**ADMIN))
    with pytest.raises(CliError, match="No active organization has the code SYN-NONE"):
        await bootstrap_admin(runtime, given(**ADMIN, EMS_ORGANIZATION_CODE="syn-none"))

    await bootstrap_admin(runtime, given(**ADMIN, EMS_ORGANIZATION_CODE="syn-two"))
    user = await admin(db_session)
    assert await system_role_holders_organizations(db_session, user.id) == [chosen.id]


async def test_a_weak_password_is_refused_and_a_rerun_completes(
    runtime: Runtime, db_session: AsyncSession
) -> None:
    weak = {**ADMIN, "EMS_ADMIN_PASSWORD": "copper-41-x"}  # 11 characters; the policy wants 12

    with pytest.raises(AppError):
        await bootstrap_admin(runtime, given(**weak, **ORGANIZATION))
    assert await system_role_holders(db_session) == []
    assert await count(db_session, User) == 0

    # The organization made by the first run is the only one, so the second run uses it.
    await bootstrap_admin(runtime, given(**ADMIN))
    assert await count(db_session, Organization) == 1
    assert len(await system_role_holders(db_session)) == 1


async def test_missing_values_name_their_variables(runtime: Runtime) -> None:
    with pytest.raises(CliError, match="set EMS_ADMIN_EMAIL"):
        await bootstrap_admin(runtime, given())
    without_country = {k: v for k, v in ORGANIZATION.items() if k != "EMS_ORGANIZATION_COUNTRY"}
    with pytest.raises(CliError, match="set EMS_ORGANIZATION_COUNTRY"):
        await bootstrap_admin(runtime, given(**ADMIN, **without_country))
    without_password = {k: v for k, v in ADMIN.items() if k != "EMS_ADMIN_PASSWORD"}
    with pytest.raises(CliError, match="set EMS_ADMIN_PASSWORD"):
        await bootstrap_admin(runtime, given(**without_password, **ORGANIZATION))


async def test_a_revoked_super_admin_no_longer_counts(
    runtime: Runtime, db_session: AsyncSession
) -> None:
    """With no live super admin left, the deployment can be recovered with a new account."""
    await bootstrap_admin(runtime, given(**ADMIN, **ORGANIZATION))
    await db_session.execute(update(RoleAssignment).values(revoked_at=func.now()))
    other = {**ADMIN, "EMS_ADMIN_EMAIL": "second.admin@ems-test.example"}

    message = await bootstrap_admin(runtime, given(**other))

    assert "Created the super admin second.admin@ems-test.example" in message
    assert len(await system_role_holders(db_session)) == 1
