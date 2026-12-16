"""An employee's personal details: `/api/v1/employees/{employee_id}/personal-details` (D-100).

Restricted data (SECURITY §7): the app keeps none of it on the device.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.database import DbSession
from app.core.permissions import AccessContext
from app.core.resources import Resources
from app.modules.employees.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManagePersonalDetails,
    CanViewNationalId,
    CanViewPersonalDetails,
)
from app.modules.employees.schemas.personal import (
    NationalIdRead,
    PersonalDetailsRead,
    PersonalDetailsUpdate,
)
from app.modules.employees.services.personal import PersonalDetailsService
from app.shared.services.encryption import SecretBox, secret_box_for

router = APIRouter(prefix="/employees/{employee_id}", tags=TAGS)


def _box(resources: Resources) -> SecretBox:
    return secret_box_for(resources.settings)


Box = Annotated[SecretBox, Depends(_box)]


def _service(session: DbSession, access: AccessContext, box: SecretBox) -> PersonalDetailsService:
    return PersonalDetailsService(session, access, box)


@router.get("/personal-details", name="employees_get_personal_details")
async def get_personal_details(
    employee_id: uuid.UUID, session: DbSession, access: CanViewPersonalDetails, box: Box
) -> PersonalDetailsRead:
    details = await _service(session, access, box).details(employee_id)
    return PersonalDetailsRead.model_validate(details)


@router.patch(
    "/personal-details", name="employees_update_personal_details", responses=CONFLICT_RESPONSES
)
async def update_personal_details(
    employee_id: uuid.UUID,
    payload: PersonalDetailsUpdate,
    session: DbSession,
    access: CanManagePersonalDetails,
    box: Box,
) -> PersonalDetailsRead:
    """Also records them for the first time, with `version` 0."""
    details = await _service(session, access, box).update(employee_id, payload)
    return PersonalDetailsRead.model_validate(details)


@router.get("/national-id", name="employees_get_national_id", responses=CONFLICT_RESPONSES)
async def get_national_id(
    employee_id: uuid.UUID, session: DbSession, access: CanViewNationalId, box: Box
) -> NationalIdRead:
    """The number itself. Every time it is given out is in the audit trail."""
    return NationalIdRead(national_id=await _service(session, access, box).national_id(employee_id))
