"""An employee's professional and safety certificates:
`/api/v1/employees/{employee_id}/certifications` (D-101).
"""

import uuid

from fastapi import APIRouter, status

from app.core.database import DbSession
from app.modules.employees.routers.common import CONFLICT_RESPONSES, TAGS, CanUpdate, CanView
from app.modules.employees.schemas.background import (
    CertificationCreate,
    CertificationList,
    CertificationRead,
    CertificationUpdate,
)
from app.modules.employees.services.background import CertificationService

router = APIRouter(prefix="/employees/{employee_id}/certifications", tags=TAGS)
ITEM = "/{certification_id}"


@router.get("", name="employees_list_certifications")
async def list_certifications(
    employee_id: uuid.UUID, session: DbSession, access: CanView
) -> CertificationList:
    records = await CertificationService(session, access).of(employee_id)
    return CertificationList(items=[CertificationRead.model_validate(record) for record in records])


@router.post(
    "",
    name="employees_create_certification",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_certification(
    employee_id: uuid.UUID, payload: CertificationCreate, session: DbSession, access: CanUpdate
) -> CertificationRead:
    """`remind_days_before` it expires, the employee hears of it, and so does HR."""
    record = await CertificationService(session, access).create(employee_id, payload)
    return CertificationRead.model_validate(record)


@router.patch(ITEM, name="employees_update_certification", responses=CONFLICT_RESPONSES)
async def update_certification(
    employee_id: uuid.UUID,
    certification_id: uuid.UUID,
    payload: CertificationUpdate,
    session: DbSession,
    access: CanUpdate,
) -> CertificationRead:
    service = CertificationService(session, access)
    return CertificationRead.model_validate(
        await service.update(employee_id, certification_id, payload)
    )


@router.delete(ITEM, name="employees_delete_certification", status_code=status.HTTP_204_NO_CONTENT)
async def delete_certification(
    employee_id: uuid.UUID, certification_id: uuid.UUID, session: DbSession, access: CanUpdate
) -> None:
    await CertificationService(session, access).delete(employee_id, certification_id)
