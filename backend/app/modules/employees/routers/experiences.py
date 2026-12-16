"""The jobs an employee had elsewhere: `/api/v1/employees/{employee_id}/experiences` (D-101)."""

import uuid

from fastapi import APIRouter, status

from app.core.database import DbSession
from app.modules.employees.routers.common import CONFLICT_RESPONSES, TAGS, CanUpdate, CanView
from app.modules.employees.schemas.background import (
    ExperienceCreate,
    ExperienceList,
    ExperienceRead,
    ExperienceUpdate,
)
from app.modules.employees.services.background import ExperienceService

router = APIRouter(prefix="/employees/{employee_id}/experiences", tags=TAGS)
ITEM = "/{experience_id}"


@router.get("", name="employees_list_experiences")
async def list_experiences(
    employee_id: uuid.UUID, session: DbSession, access: CanView
) -> ExperienceList:
    records = await ExperienceService(session, access).of(employee_id)
    return ExperienceList(items=[ExperienceRead.model_validate(record) for record in records])


@router.post(
    "",
    name="employees_create_experience",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_experience(
    employee_id: uuid.UUID, payload: ExperienceCreate, session: DbSession, access: CanUpdate
) -> ExperienceRead:
    record = await ExperienceService(session, access).create(employee_id, payload)
    return ExperienceRead.model_validate(record)


@router.patch(ITEM, name="employees_update_experience", responses=CONFLICT_RESPONSES)
async def update_experience(
    employee_id: uuid.UUID,
    experience_id: uuid.UUID,
    payload: ExperienceUpdate,
    session: DbSession,
    access: CanUpdate,
) -> ExperienceRead:
    service = ExperienceService(session, access)
    return ExperienceRead.model_validate(await service.update(employee_id, experience_id, payload))


@router.delete(ITEM, name="employees_delete_experience", status_code=status.HTTP_204_NO_CONTENT)
async def delete_experience(
    employee_id: uuid.UUID, experience_id: uuid.UUID, session: DbSession, access: CanUpdate
) -> None:
    await ExperienceService(session, access).delete(employee_id, experience_id)
