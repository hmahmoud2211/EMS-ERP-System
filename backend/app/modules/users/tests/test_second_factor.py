"""Second-factor checks through the interface `auth` uses (SECURITY §3.7, §8)."""

import logging

import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.users.interface import verify_second_factor
from app.modules.users.models import MfaFactor
from app.modules.users.tests.factories import UserFactory
from app.modules.users.tests.mfa import code, enable_totp


async def test_a_secret_copied_to_another_account_does_not_open(
    db_session: AsyncSession,
    settings: Settings,
    users: UserFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    owner, other = await users.create(db_session), await users.create(db_session)
    setup = await enable_totp(db_session, settings, owner.id)
    await enable_totp(db_session, settings, other.id)
    sealed = select(MfaFactor.secret_encrypted).where(MfaFactor.user_id == owner.id)
    copied = (await db_session.execute(sealed)).scalar_one()
    await db_session.execute(
        update(MfaFactor).where(MfaFactor.user_id == other.id).values(secret_encrypted=copied)
    )
    with caplog.at_level(logging.ERROR, logger="ems.mfa"):
        check = await verify_second_factor(
            db_session, settings, other.id, code(setup.secret), allow_recovery_code=False
        )
    assert not check.ok
    logged = [record.getMessage() for record in caplog.records if record.name == "ems.mfa"]
    assert logged == ["TOTP secret can't be opened"]


async def test_an_unconfirmed_factor_does_not_count(
    db_session: AsyncSession, settings: Settings, users: UserFactory
) -> None:
    user = await users.create(db_session)
    setup = await enable_totp(db_session, settings, user.id)
    await db_session.execute(
        update(MfaFactor).where(MfaFactor.user_id == user.id).values(confirmed_at=None)
    )
    check = await verify_second_factor(
        db_session, settings, user.id, code(setup.secret), allow_recovery_code=True
    )
    assert not check.ok
