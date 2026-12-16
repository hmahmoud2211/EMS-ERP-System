"""The signed-in person's own HR profile: `/api/v1/me/employee-profile` (PERMISSIONS §6.2, D-101).

It needs no permission. They read what HR keeps about them, and change how to reach them and whom
to call. `404` for a member of the organization who is no employee there.
"""

import uuid

from fastapi import APIRouter, status

from app.core.database import DbSession
from app.modules.employees.routers.common import CONFLICT_RESPONSES, TAGS, Box, Own
from app.modules.employees.schemas.personal import (
    ContactDetailsUpdate,
    EmergencyContactCreate,
    EmergencyContactRead,
    EmergencyContactUpdate,
    PersonalDetailsRead,
)
from app.modules.employees.schemas.profile import OwnProfileRead
from app.modules.employees.services.emergency_contacts import EmergencyContactService
from app.modules.employees.services.personal import PersonalDetailsService
from app.modules.employees.services.profile import own_profile

router = APIRouter(prefix="/me/employee-profile", tags=TAGS)
CONTACT = "/emergency-contacts/{contact_id}"


@router.get("", name="employees_get_own_profile")
async def get_own_profile(session: DbSession, own: Own, box: Box) -> OwnProfileRead:
    """Everything at once. The national ID and the account numbers stay covered here too."""
    return OwnProfileRead.model_validate(await own_profile(session, own, box))


@router.patch(
    "/contact-details", name="employees_update_own_contact_details", responses=CONFLICT_RESPONSES
)
async def update_own_contact_details(
    payload: ContactDetailsUpdate, session: DbSession, own: Own, box: Box
) -> PersonalDetailsRead:
    """The private email, phone, and address. `version` is that of the personal details."""
    service = PersonalDetailsService(session, own, box)
    return PersonalDetailsRead.model_validate(await service.update(own.employee_id, payload))


@router.post(
    "/emergency-contacts",
    name="employees_create_own_emergency_contact",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_own_emergency_contact(
    payload: EmergencyContactCreate, session: DbSession, own: Own
) -> EmergencyContactRead:
    """Up to five."""
    contact = await EmergencyContactService(session, own).create(own.employee_id, payload)
    return EmergencyContactRead.model_validate(contact)


@router.patch(CONTACT, name="employees_update_own_emergency_contact", responses=CONFLICT_RESPONSES)
async def update_own_emergency_contact(
    contact_id: uuid.UUID, payload: EmergencyContactUpdate, session: DbSession, own: Own
) -> EmergencyContactRead:
    service = EmergencyContactService(session, own)
    contact = await service.update(own.employee_id, contact_id, payload)
    return EmergencyContactRead.model_validate(contact)


@router.delete(
    CONTACT,
    name="employees_delete_own_emergency_contact",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_own_emergency_contact(contact_id: uuid.UUID, session: DbSession, own: Own) -> None:
    await EmergencyContactService(session, own).delete(own.employee_id, contact_id)
