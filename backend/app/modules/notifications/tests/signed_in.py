"""Members who really sign in, for what needs a session: devices and the live socket."""

import uuid
from dataclasses import dataclass
from typing import Any

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.auth.tests.api import Tokens, sign_in
from app.modules.notifications.tests.support import Members
from app.modules.users.tests.factories import Account, passwords_for


@dataclass(frozen=True)
class SignedIn:
    account: Account
    tokens: Tokens
    organization_id: uuid.UUID

    @property
    def headers(self) -> dict[str, str]:
        return self.tokens.acting_in(self.organization_id)


async def member_account(
    session: AsyncSession, settings: Settings, members: Members, **values: Any
) -> Account:
    """A member with the synthetic password, who hasn't signed in yet."""
    user = await members.factories.users.with_password(session, passwords_for(settings), **values)
    await members.factories.employees.placed_in(session, members.records, user_id=user.id)
    account = Account(user.id, user.email)
    await session.commit()
    return account


async def signed_in(client: httpx.AsyncClient, account: Account, members: Members) -> SignedIn:
    """The account with a new session: another phone, if it had one."""
    return SignedIn(account, await sign_in(client, account), members.organization_id)
