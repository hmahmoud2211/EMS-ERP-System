"""Whom the reminders tell (D-091, D-101).

- The end of a contract or a probation: whoever manages contracts in the organization. Not the
  employee, nor their manager, who sees no contracts.
- A certificate that expires: the employee, and whoever keeps the employees' records.

The app's texts name the person and the day; email and push name neither. A reminder that is out of
date by the time it is dispatched, such as of a contract extended meanwhile, tells nobody.
"""

import uuid
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.interface import permission_holders
from app.modules.employees.enums import CURRENT_STATUSES
from app.modules.employees.events import (
    CERTIFICATION_EXPIRING,
    CONTRACT_ENDING,
    PROBATION_ENDING,
    LastDayNear,
)
from app.modules.employees.models import Certification, Employee, EmploymentContract
from app.modules.employees.permissions import CONTRACTS_MANAGE, UPDATE
from app.shared.repositories.records import RecordRepository
from app.shared.services.notification_types import (
    Describe,
    NotificationMessage,
    NotificationType,
)
from app.shared.services.outbox import Event

# Parts of their page in the directory, which the app opens at their record for whoever may see
# that, and of one's own profile.
CONTRACTS_LINK: Final = "/directory/{id}/contracts"
CAREER_LINK: Final = "/directory/{id}/career"
OWN_CAREER_LINK: Final = "/profile/employment/career"


async def _still_true[ModelT](
    session: AsyncSession, event: Event[LastDayNear], model: type[ModelT], day: str
) -> tuple[ModelT, Employee] | None:
    """The record and its employee, if it still ends that day and they still work there."""
    if event.organization_id is None:
        return None
    record = await RecordRepository(session, model, event.organization_id).get(
        event.payload.record_id
    )
    if record is None or getattr(record, day) != event.payload.last_day:
        return None
    employees = RecordRepository(session, Employee, event.organization_id)
    employee = await employees.get(event.payload.employee_id)
    if employee is None or employee.status not in CURRENT_STATUSES:
        return None
    return record, employee


def _message(
    event: Event[LastDayNear], employee: Employee, recipients: set[uuid.UUID], **params: str
) -> NotificationMessage:
    """Each language's text has the name in that language, or else in the other."""
    names = {
        "name_en": employee.full_name_en or employee.full_name_ar or "",
        "name_ar": employee.full_name_ar or employee.full_name_en or "",
    }
    return NotificationMessage(
        recipient_user_ids=frozenset(recipients),
        entity_type=Employee.__audit__.entity_type,
        entity_id=employee.id,
        params={**names, "date": event.payload.last_day.isoformat(), **params},
    )


def _contract_day(day: str) -> Describe[LastDayNear]:
    async def describe(
        session: AsyncSession, event: Event[LastDayNear]
    ) -> NotificationMessage | None:
        current = await _still_true(session, event, EmploymentContract, day)
        if current is None or current[0].ended_on is not None:
            return None
        _, employee = current
        holders = await permission_holders(session, employee.organization_id, CONTRACTS_MANAGE)
        return _message(event, employee, set(holders))

    return describe


async def _certificate_for_hr(
    session: AsyncSession, event: Event[LastDayNear]
) -> NotificationMessage | None:
    current = await _still_true(session, event, Certification, "expires_on")
    if current is None:
        return None
    certificate, employee = current
    holders = set(await permission_holders(session, employee.organization_id, UPDATE))
    # Whoever keeps the records hears of their own certificate once, as everyone does.
    recipients = {user_id for user_id in holders if user_id != employee.user_id}
    return _message(event, employee, recipients, certificate=certificate.name)


async def _certificate_for_its_holder(
    session: AsyncSession, event: Event[LastDayNear]
) -> NotificationMessage | None:
    current = await _still_true(session, event, Certification, "expires_on")
    if current is None or current[1].user_id is None:
        return None
    certificate, employee = current
    return _message(event, employee, {current[1].user_id}, certificate=certificate.name)


NOTIFICATION_TYPES: Final[tuple[NotificationType[Any], ...]] = (
    NotificationType(
        "employees.contract_ending",
        CONTRACT_ENDING,
        _contract_day("ends_on"),
        link=CONTRACTS_LINK,
    ),
    NotificationType(
        "employees.probation_ending",
        PROBATION_ENDING,
        _contract_day("probation_ends_on"),
        link=CONTRACTS_LINK,
    ),
    NotificationType(
        "employees.certification_expiring",
        CERTIFICATION_EXPIRING,
        _certificate_for_hr,
        link=CAREER_LINK,
    ),
    NotificationType(
        "employees.own_certification_expiring",
        CERTIFICATION_EXPIRING,
        _certificate_for_its_holder,
        link=OWN_CAREER_LINK,
    ),
)
