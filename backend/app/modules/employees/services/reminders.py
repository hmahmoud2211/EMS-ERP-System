"""Reminders before a contract, a probation, or a certificate ends (D-101): `remind_days_before`
its last day, once per day. A new last day is reminded of again.

Nobody is reminded of what is over, of somebody who has left, or of a contract that was ended early
or that another one follows: those were decided already.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any, Final

from sqlalchemy import Update, exists, select, update
from sqlalchemy.orm import aliased

from app.modules.employees.enums import CURRENT_STATUSES
from app.modules.employees.events import (
    CERTIFICATION_EXPIRING,
    CONTRACT_ENDING,
    PROBATION_ENDING,
    LastDayNear,
)
from app.modules.employees.models import Certification, Employee, EmploymentContract
from app.modules.employees.permissions import MODULE_ID
from app.shared.services.jobs import JobContext, ScheduledJob
from app.shared.services.outbox import EventType, emit

BATCH_SIZE: Final = 200
_Later: Final = aliased(EmploymentContract)
_NOT_ENDED_EARLY: Final = EmploymentContract.ended_on.is_(None)
_LAST_CONTRACT: Final = ~exists().where(
    _Later.employee_id == EmploymentContract.employee_id,
    _Later.starts_on > EmploymentContract.starts_on,
)


@dataclass(frozen=True, slots=True)
class LastDay:
    """A day that records of a kind end on, and the column that says which was reminded of."""

    model: Any
    day: Any
    reminded_for: Any
    event_type: EventType[LastDayNear]
    conditions: Sequence[Any] = ()


LAST_DAYS: Final = (
    LastDay(
        EmploymentContract,
        EmploymentContract.ends_on,
        EmploymentContract.end_reminded_for,
        CONTRACT_ENDING,
        (_NOT_ENDED_EARLY, _LAST_CONTRACT),
    ),
    LastDay(
        EmploymentContract,
        EmploymentContract.probation_ends_on,
        EmploymentContract.probation_reminded_for,
        PROBATION_ENDING,
        (_NOT_ENDED_EARLY,),
    ),
    LastDay(
        Certification,
        Certification.expires_on,
        Certification.reminded_for,
        CERTIFICATION_EXPIRING,
    ),
)


def _remind(kind: LastDay, today: date) -> Update:
    model, day = kind.model, kind.day
    due = (
        select(model.id)
        .join(Employee, Employee.id == model.employee_id)
        .where(
            Employee.status.in_(CURRENT_STATUSES),
            day >= today,
            day - model.remind_days_before <= today,
            kind.reminded_for.is_distinct_from(day),
            *kind.conditions,
        )
        .order_by(day, model.id)
        .limit(BATCH_SIZE)
        .with_for_update(of=model, skip_locked=True)
    )
    # Not a change of the record: whoever is editing it keeps the version they read.
    return (
        update(model)
        .where(model.id.in_(due.scalar_subquery()))
        .values({kind.reminded_for: day, model.updated_at: model.updated_at})
        .returning(model.id, model.organization_id, model.employee_id, day)
        .execution_options(synchronize_session=False)
    )


async def remind_of_last_days(context: JobContext, today: date | None = None) -> int:
    """Returns how many records were reminded of, a batch per transaction."""
    today = today or datetime.now(UTC).date()
    return sum([await _remind_all(context, kind, today) for kind in LAST_DAYS])


async def _remind_all(context: JobContext, kind: LastDay, today: date) -> int:
    reminded = 0
    while True:
        async with context.sessions() as session:
            rows = (await session.execute(_remind(kind, today))).all()
            for record_id, organization_id, employee_id, last_day in rows:
                await emit(
                    session,
                    kind.event_type,
                    LastDayNear(record_id=record_id, employee_id=employee_id, last_day=last_day),
                    aggregate_id=record_id,
                    organization_id=organization_id,
                )
            await session.commit()
        reminded += len(rows)
        if len(rows) < BATCH_SIZE:
            return reminded


REMINDER_JOB: Final = ScheduledJob(
    f"{MODULE_ID}.remind_of_last_days", timedelta(hours=24), remind_of_last_days
)
