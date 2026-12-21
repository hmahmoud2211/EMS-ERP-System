"""Reminders (D-130): `remind_days_before` an active guarantee expires, and before a completed
contract's warranty ends, its owner hears of it, once for each day. One that moves is reminded of
again. The days are UTC dates."""

import uuid
from collections.abc import Awaitable, Callable
from datetime import UTC, date, datetime, timedelta
from typing import Final

from sqlalchemy import Update, and_, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.contracts.enums import GUARANTEED, ContractStatus, GuaranteeStatus
from app.modules.contracts.events import (
    GUARANTEE_EXPIRING,
    WARRANTY_ENDING,
    GuaranteeExpiring,
    WarrantyEnding,
)
from app.modules.contracts.models import Contract, ContractGuarantee
from app.shared.services.jobs import JobContext, ScheduledJob
from app.shared.services.outbox import emit

BATCH_SIZE: Final = 200


def _guarantees(today: date) -> Update:
    days = ContractGuarantee.remind_days_before
    due = (
        select(ContractGuarantee.id)
        .join(
            Contract,
            and_(
                Contract.organization_id == ContractGuarantee.organization_id,
                Contract.id == ContractGuarantee.contract_id,
            ),
        )
        .where(
            days.is_not(None),
            ContractGuarantee.status == GuaranteeStatus.ACTIVE,
            ContractGuarantee.expires_on >= today,
            ContractGuarantee.expires_on - days <= today,
            or_(
                ContractGuarantee.reminded_for.is_(None),
                ContractGuarantee.reminded_for != ContractGuarantee.expires_on,
            ),
            Contract.status.in_(GUARANTEED),
        )
        .order_by(ContractGuarantee.expires_on)
        .limit(BATCH_SIZE)
        .with_for_update(of=ContractGuarantee, skip_locked=True)
    )
    # Not a change of the guarantee: whoever is editing it keeps the version they read.
    return (
        update(ContractGuarantee)
        .where(ContractGuarantee.id.in_(due.scalar_subquery()))
        .values(
            reminded_for=ContractGuarantee.expires_on,
            updated_at=ContractGuarantee.updated_at,
        )
        .returning(
            ContractGuarantee.id, ContractGuarantee.organization_id, ContractGuarantee.expires_on
        )
        .execution_options(synchronize_session=False)
    )


def _warranties(today: date) -> Update:
    days = Contract.warranty_remind_days_before
    due = (
        select(Contract.id)
        .where(
            days.is_not(None),
            Contract.status == ContractStatus.COMPLETED,
            Contract.warranty_ends_on >= today,
            Contract.warranty_ends_on - days <= today,
            or_(
                Contract.warranty_reminded_for.is_(None),
                Contract.warranty_reminded_for != Contract.warranty_ends_on,
            ),
        )
        .order_by(Contract.warranty_ends_on)
        .limit(BATCH_SIZE)
        .with_for_update(skip_locked=True)
    )
    return (
        update(Contract)
        .where(Contract.id.in_(due.scalar_subquery()))
        .values(warranty_reminded_for=Contract.warranty_ends_on, updated_at=Contract.updated_at)
        .returning(Contract.id, Contract.organization_id, Contract.warranty_ends_on)
        .execution_options(synchronize_session=False)
    )


async def remind(context: JobContext, now: datetime | None = None) -> int:
    """Returns how many were reminded of, a batch per transaction."""
    today = (now or datetime.now(UTC)).date()
    reminded = await _run(context, _guarantees(today), _guarantee_expiring)
    return reminded + await _run(context, _warranties(today), _warranty_ending)


type _Emit = Callable[[AsyncSession, uuid.UUID, uuid.UUID, date], Awaitable[None]]


async def _guarantee_expiring(
    session: AsyncSession, record_id: uuid.UUID, organization_id: uuid.UUID, on: date
) -> None:
    await emit(
        session,
        GUARANTEE_EXPIRING,
        GuaranteeExpiring(guarantee_id=record_id, expires_on=on),
        aggregate_id=record_id,
        organization_id=organization_id,
    )


async def _warranty_ending(
    session: AsyncSession, record_id: uuid.UUID, organization_id: uuid.UUID, on: date
) -> None:
    await emit(
        session,
        WARRANTY_ENDING,
        WarrantyEnding(contract_id=record_id, ends_on=on),
        aggregate_id=record_id,
        organization_id=organization_id,
    )


async def _run(context: JobContext, statement: Update, tell: _Emit) -> int:
    reminded = 0
    while True:
        async with context.sessions() as session:
            rows = (await session.execute(statement)).all()
            for record_id, organization_id, on in rows:
                await tell(session, record_id, organization_id, on)
            await session.commit()
        reminded += len(rows)
        if len(rows) < BATCH_SIZE:
            return reminded


REMINDER_JOB: Final = ScheduledJob("contracts.remind", timedelta(hours=1), remind)
