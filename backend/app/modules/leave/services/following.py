"""Keeping the ledger and the leave in step with what changed (D-107).

A job does it for every organization, four times a day: it enters what months ended and what
expired, follows whoever joined, left, or moved to another branch, counts approved leave again
where the plan or a holiday changed, and completes the last leave year once it is over.

A changed policy doesn't wait for it: `BALANCES_DUE` has the worker do the same at once, some
employees at a time.
"""

import uuid
from collections.abc import Sequence
from datetime import datetime, timedelta
from itertools import batched
from typing import Final

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.interface import Employment, employed_during
from app.modules.leave.events import BALANCES_DUE, BalancesDue
from app.modules.leave.models import LeaveSettings, LeaveType
from app.modules.leave.permissions import MODULE_ID
from app.modules.leave.services import setup
from app.modules.leave.services.accounts import Accounts
from app.modules.leave.services.recounting import recount
from app.modules.leave.services.settling import settle
from app.modules.leave.services.setup import (
    LeaveClock,
    clock_of,
    lock_employees,
    lock_setup,
    settings_row,
)
from app.shared.services.configuration import ConfigurationSource
from app.shared.services.jobs import JobContext, ScheduledJob
from app.shared.services.outbox import Event, emit

BATCH_SIZE: Final = 100


async def follow_rules(context: JobContext, now: datetime | None = None) -> int:
    """How many entries it added, and leaves it counted again."""
    now = now or setup.present()
    async with context.sessions() as session:
        # Not only where there still is a policy: what a deleted one gave is taken back.
        organization_ids = (
            await session.execute(select(LeaveType.organization_id).distinct())
        ).scalars()
        ids = sorted(organization_ids)
    return sum([await _of(context, each, now) for each in ids])


async def _of(context: JobContext, organization_id: uuid.UUID, now: datetime) -> int:
    registry = context.registry
    source = ConfigurationSource(registry.feature_flags, registry.configuration_reader)
    async with context.sessions() as session:
        current = await source.for_organization(session, organization_id)
        if not current.module_enabled(MODULE_ID):
            return 0
        clock = await clock_of(session, organization_id, now)
        employed = await _employed(session, organization_id, clock)
    done = 0
    for some in batched(employed, BATCH_SIZE, strict=False):
        async with context.sessions() as session:
            done += await _settle(session, organization_id, some, clock)
            await session.commit()
    done += await recount(context, organization_id, clock, now)
    if clock.first_year < clock.year:
        async with context.sessions() as session:
            await _complete_last_year(session, organization_id, clock)
            await session.commit()
    return done


async def _employed(
    session: AsyncSession, organization_id: uuid.UUID, clock: LeaveClock
) -> list[Employment]:
    """On any day that still counts: whoever left this year too."""
    return await employed_during(session, organization_id, clock.first_year.start, clock.today)


async def _settle(
    session: AsyncSession,
    organization_id: uuid.UUID,
    employed: Sequence[Employment],
    clock: LeaveClock,
) -> int:
    by_id = {each.summary.id: each for each in employed}
    await lock_employees(session, by_id)
    return await settle(session, Accounts(session, organization_id, clock), by_id)


async def _complete_last_year(
    session: AsyncSession, organization_id: uuid.UUID, clock: LeaveClock
) -> None:
    await lock_setup(session, organization_id)
    settings = await settings_row(session, organization_id)
    if settings is None:
        settings = LeaveSettings(id=uuid.uuid7(), organization_id=organization_id)
        session.add(settings)
    settings.closed_through = clock.year.previous.end


async def emit_due(session: AsyncSession, organization_id: uuid.UUID) -> None:
    await emit(
        session,
        BALANCES_DUE,
        BalancesDue(),
        aggregate_id=organization_id,
        organization_id=organization_id,
    )


async def on_balances_due(session: AsyncSession, event: Event[BalancesDue]) -> None:
    """Everyone's: an event for some employees each, so each is a transaction of its own."""
    organization_id = event.organization_id
    if organization_id is None:
        return
    clock = await clock_of(session, organization_id, setup.present())
    employed = await _employed(session, organization_id, clock)
    wanted = event.payload.employee_ids
    if wanted is not None:
        some = [each for each in employed if each.summary.id in set(wanted)]
        await _settle(session, organization_id, some, clock)
        return
    for batch in batched(employed, BATCH_SIZE, strict=False):
        await emit(
            session,
            BALANCES_DUE,
            BalancesDue(employee_ids=[each.summary.id for each in batch]),
            aggregate_id=organization_id,
            organization_id=organization_id,
        )


FOLLOWING_JOB: Final = ScheduledJob(f"{MODULE_ID}.follow_rules", timedelta(hours=6), follow_rules)
