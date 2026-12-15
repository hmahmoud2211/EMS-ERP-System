"""`contacts`: where, and in which language, to write to an account (D-091)."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.enums import UserStatus, UserType
from app.modules.users.interface import Contact, contacts
from app.modules.users.tests.factories import UserFactory


async def test_only_active_accounts_can_be_written_to(
    db_session: AsyncSession, users: UserFactory
) -> None:
    plain = await users.create(db_session)
    arabic = await users.create(db_session, preferred_locale="ar")
    portal = await users.create(db_session, user_type=UserType.EXTERNAL_CUSTOMER)
    suspended = await users.create(db_session, status=UserStatus.SUSPENDED)
    everyone = [plain.id, arabic.id, portal.id, suspended.id, uuid.uuid7()]
    assert await contacts(db_session, everyone) == {
        plain.id: Contact(plain.id, plain.email, "en"),
        arabic.id: Contact(arabic.id, arabic.email, "ar"),
        portal.id: Contact(portal.id, portal.email, "en"),
    }
    assert await contacts(db_session, []) == {}
