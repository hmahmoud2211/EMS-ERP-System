"""Whom attendance tells (D-091, D-104): somebody who didn't check out, once their day is closed,
so they ask for a correction while they remember. Nobody else: their manager sees it on the board.
"""

from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.attendance.enums import AttendanceStatus
from app.modules.attendance.events import DAY_LEFT_OPEN, DayLeftOpen
from app.modules.attendance.models import AttendanceRecord
from app.modules.attendance.repositories.records import AttendanceRepository
from app.modules.employees.interface import employee_account
from app.shared.services.notification_types import NotificationMessage, NotificationType
from app.shared.services.outbox import Event


async def _tell_employee(
    session: AsyncSession, event: Event[DayLeftOpen]
) -> NotificationMessage | None:
    """Unless the check-out arrived meanwhile, or the day was corrected."""
    if event.organization_id is None:
        return None
    records = AttendanceRepository(session, event.organization_id)
    record = await records.record(event.payload.employee_id, event.payload.work_date)
    if record is None or record.status != AttendanceStatus.INCOMPLETE:
        return None
    account = await employee_account(session, event.organization_id, event.payload.employee_id)
    if account is None:
        return None
    return NotificationMessage(
        recipient_user_ids=frozenset({account}),
        entity_type=AttendanceRecord.__audit__.entity_type,
        entity_id=record.id,
        params={"date": record.work_date.isoformat()},
    )


NOTIFICATION_TYPES: Final[tuple[NotificationType[Any], ...]] = (
    NotificationType("attendance.day_left_open", DAY_LEFT_OPEN, _tell_employee, link="/attendance"),
)
