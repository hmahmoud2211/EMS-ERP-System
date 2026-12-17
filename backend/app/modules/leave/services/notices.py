"""Whom leave tells (D-091, D-107), besides what the approval engine does: once approved leave is
cancelled, the employee and their manager, but not whoever did it; and the employee, when HR
enters leave for them. Neither says what kind of leave it is.
"""

import uuid
from collections.abc import Collection
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.interface import InstanceStatus
from app.modules.employees.interface import employee_account, employee_names, manager_accounts
from app.modules.leave.events import LEAVE_CANCELLED, LEAVE_ENTERED, LeaveChanged
from app.modules.leave.models import LEAVE_REQUEST, LeaveRequest
from app.modules.leave.repositories.requests import LeaveRequestRepository
from app.shared.services.notification_types import NotificationMessage, NotificationType
from app.shared.services.outbox import Event

REQUEST_LINK: Final = "/leave/requests/{id}"


async def _request(
    session: AsyncSession, event: Event[LeaveChanged], status: InstanceStatus
) -> LeaveRequest | None:
    if event.organization_id is None:
        return None
    request = await LeaveRequestRepository(session, event.organization_id).get(
        event.payload.leave_request_id
    )
    return request if request is not None and request.status == status else None


async def _message(
    session: AsyncSession,
    event: Event[LeaveChanged],
    request: LeaveRequest,
    accounts: Collection[uuid.UUID | None],
) -> NotificationMessage | None:
    """Each language's text has the name in that language, or else in the other."""
    recipients = {each for each in accounts if each is not None} - {event.payload.by_user_id}
    if not recipients:
        return None
    names = await employee_names(session, request.organization_id, [request.employee_id])
    name = names[request.employee_id]
    return NotificationMessage(
        recipient_user_ids=frozenset(recipients),
        entity_type=LEAVE_REQUEST,
        entity_id=request.id,
        params={
            "number": request.number,
            "name_en": name.name_en or name.name_ar or "",
            "name_ar": name.name_ar or name.name_en or "",
            "starts_on": request.starts_on.isoformat(),
            "ends_on": request.ends_on.isoformat(),
        },
    )


async def _tell_of_cancellation(
    session: AsyncSession, event: Event[LeaveChanged]
) -> NotificationMessage | None:
    request = await _request(session, event, InstanceStatus.CANCELLED)
    if request is None:
        return None
    of_whom = (session, request.organization_id, request.employee_id)
    managers = await manager_accounts(*of_whom)
    accounts = [await employee_account(*of_whom), *managers[:1]]
    return await _message(session, event, request, accounts)


async def _tell_employee(
    session: AsyncSession, event: Event[LeaveChanged]
) -> NotificationMessage | None:
    request = await _request(session, event, InstanceStatus.APPROVED)
    if request is None:
        return None
    account = await employee_account(session, request.organization_id, request.employee_id)
    return await _message(session, event, request, [account])


NOTIFICATION_TYPES: Final[tuple[NotificationType[Any], ...]] = (
    NotificationType("leave.cancelled", LEAVE_CANCELLED, _tell_of_cancellation, link=REQUEST_LINK),
    NotificationType("leave.entered", LEAVE_ENTERED, _tell_employee, link=REQUEST_LINK),
)
