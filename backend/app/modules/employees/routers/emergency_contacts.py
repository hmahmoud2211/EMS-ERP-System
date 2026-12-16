"""Whom to call for an employee: `/api/v1/employees/{employee_id}/emergency-contacts` (D-100).
They are personal data too, under the same permissions as the personal details."""

import uuid

from fastapi import APIRouter, status

from app.core.database import DbSession
from app.modules.employees.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManagePersonalDetails,
    CanViewPersonalDetails,
)
from app.modules.employees.schemas.personal import (
    EmergencyContactCreate,
    EmergencyContactList,
    EmergencyContactRead,
    EmergencyContactUpdate,
)
from app.modules.employees.services.emergency_contacts import EmergencyContactService

router = APIRouter(prefix="/employees/{employee_id}/emergency-contacts", tags=TAGS)
ITEM = "/{contact_id}"


@router.get("", name="employees_list_emergency_contacts")
async def list_emergency_contacts(
    employee_id: uuid.UUID, session: DbSession, access: CanViewPersonalDetails
) -> EmergencyContactList:
    contacts = await EmergencyContactService(session, access).of(employee_id)
    return EmergencyContactList(
        items=[EmergencyContactRead.model_validate(contact) for contact in contacts]
    )


@router.post(
    "",
    name="employees_create_emergency_contact",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_emergency_contact(
    employee_id: uuid.UUID,
    payload: EmergencyContactCreate,
    session: DbSession,
    access: CanManagePersonalDetails,
) -> EmergencyContactRead:
    """Up to five for an employee."""
    contact = await EmergencyContactService(session, access).create(employee_id, payload)
    return EmergencyContactRead.model_validate(contact)


@router.patch(ITEM, name="employees_update_emergency_contact", responses=CONFLICT_RESPONSES)
async def update_emergency_contact(
    employee_id: uuid.UUID,
    contact_id: uuid.UUID,
    payload: EmergencyContactUpdate,
    session: DbSession,
    access: CanManagePersonalDetails,
) -> EmergencyContactRead:
    service = EmergencyContactService(session, access)
    return EmergencyContactRead.model_validate(
        await service.update(employee_id, contact_id, payload)
    )


@router.delete(
    ITEM, name="employees_delete_emergency_contact", status_code=status.HTTP_204_NO_CONTENT
)
async def delete_emergency_contact(
    employee_id: uuid.UUID,
    contact_id: uuid.UUID,
    session: DbSession,
    access: CanManagePersonalDetails,
) -> None:
    await EmergencyContactService(session, access).delete(employee_id, contact_id)
