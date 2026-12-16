"""An employee's degrees and other qualifications:
`/api/v1/employees/{employee_id}/qualifications` (D-101).
"""

import uuid

from fastapi import APIRouter, status

from app.core.database import DbSession
from app.modules.employees.routers.common import CONFLICT_RESPONSES, TAGS, CanUpdate, CanView
from app.modules.employees.schemas.background import (
    QualificationCreate,
    QualificationList,
    QualificationRead,
    QualificationUpdate,
)
from app.modules.employees.services.background import QualificationService

router = APIRouter(prefix="/employees/{employee_id}/qualifications", tags=TAGS)
ITEM = "/{qualification_id}"


@router.get("", name="employees_list_qualifications")
async def list_qualifications(
    employee_id: uuid.UUID, session: DbSession, access: CanView
) -> QualificationList:
    records = await QualificationService(session, access).of(employee_id)
    return QualificationList(items=[QualificationRead.model_validate(record) for record in records])


@router.post(
    "",
    name="employees_create_qualification",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_qualification(
    employee_id: uuid.UUID, payload: QualificationCreate, session: DbSession, access: CanUpdate
) -> QualificationRead:
    """The scan of the certificate is an upload for `employees.paper`, given by its id."""
    record = await QualificationService(session, access).create(employee_id, payload)
    return QualificationRead.model_validate(record)


@router.patch(ITEM, name="employees_update_qualification", responses=CONFLICT_RESPONSES)
async def update_qualification(
    employee_id: uuid.UUID,
    qualification_id: uuid.UUID,
    payload: QualificationUpdate,
    session: DbSession,
    access: CanUpdate,
) -> QualificationRead:
    service = QualificationService(session, access)
    return QualificationRead.model_validate(
        await service.update(employee_id, qualification_id, payload)
    )


@router.delete(ITEM, name="employees_delete_qualification", status_code=status.HTTP_204_NO_CONTENT)
async def delete_qualification(
    employee_id: uuid.UUID, qualification_id: uuid.UUID, session: DbSession, access: CanUpdate
) -> None:
    await QualificationService(session, access).delete(employee_id, qualification_id)
