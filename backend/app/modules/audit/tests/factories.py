"""Synthetic audit records for tests (Rule §24: no real personal data).

An organization made by the access factories already has a trail: creating its structure, staff,
roles, and accounts records events. These records add a security event and a sign-in of the
organization's member account.
"""

import uuid
from dataclasses import asdict, dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.tests.factories import AccessFactories, AccessRecords
from app.modules.auth.interface import LoginEvent, LoginEventType
from app.shared.models.audit import AuditEvent, SecurityEvent, SecurityEventType
from app.shared.services.audit import record_security_event


@dataclass(frozen=True)
class AuditRecords(AccessRecords):
    """An organization's structure, staff, and access, plus:

    - `event_id`: the first event of the organization's chain;
    - `security_event_id`: `account_locked` for the member account `user_id`;
    - `login_event_id`: a sign-in of that account.
    """

    event_id: uuid.UUID
    security_event_id: uuid.UUID
    login_event_id: uuid.UUID


async def organization_with_trail(
    session: AsyncSession, factories: AccessFactories
) -> AuditRecords:
    access = await factories.organization_with_access(session)
    record_security_event(session, SecurityEventType.ACCOUNT_LOCKED, user_id=access.user_id)
    login = LoginEvent(
        id=uuid.uuid7(), user_id=access.user_id, event_type=LoginEventType.LOGIN_SUCCESS
    )
    session.add(login)
    await session.commit()
    first = (
        select(AuditEvent.id)
        .where(AuditEvent.chain_id == access.organization_id)
        .order_by(AuditEvent.chain_seq)
        .limit(1)
    )
    security = select(SecurityEvent.id).where(SecurityEvent.user_id == access.user_id)
    return AuditRecords(
        **asdict(access),
        event_id=(await session.execute(first)).scalar_one(),
        security_event_id=(await session.execute(security)).scalar_one(),
        login_event_id=login.id,
    )
