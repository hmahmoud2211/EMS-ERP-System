"""Assertions on the audit trail, for module tests (SECURITY §13, §14)."""

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.models.audit import AuditEvent, SecurityEvent


async def audited_actions(
    session: AsyncSession, entity_type: str, entity_id: uuid.UUID
) -> list[str]:
    """The record's audited actions, such as `settings.password_policy.updated`, oldest first."""
    statement = (
        select(AuditEvent.action)
        .where(AuditEvent.entity_type == entity_type, AuditEvent.entity_id == entity_id)
        .order_by(AuditEvent.occurred_at, AuditEvent.id)
    )
    return list((await session.execute(statement)).scalars())


async def security_events_of(session: AsyncSession, user_id: uuid.UUID) -> list[str]:
    """The types of the security events about an account, oldest first."""
    statement = (
        select(SecurityEvent.event_type)
        .where(SecurityEvent.user_id == user_id)
        .order_by(SecurityEvent.occurred_at, SecurityEvent.id)
    )
    return list((await session.execute(statement)).scalars())


async def security_details(session: AsyncSession, event_type: str) -> list[dict[str, Any]]:
    """The details of every security event of a type, oldest first."""
    statement = (
        select(SecurityEvent.details)
        .where(SecurityEvent.event_type == event_type)
        .order_by(SecurityEvent.occurred_at, SecurityEvent.id)
    )
    return [details or {} for details in (await session.execute(statement)).scalars()]
