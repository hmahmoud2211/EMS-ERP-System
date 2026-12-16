"""The skills and specializations an employee has: `/api/v1/employees/{employee_id}/skills`
(D-101). They are chosen from the organization's list (`skills.py`)."""

import uuid

from fastapi import APIRouter, status

from app.core.database import DbSession
from app.modules.employees.routers.common import CONFLICT_RESPONSES, TAGS, CanUpdate, CanView
from app.modules.employees.schemas.skills import (
    EmployeeSkillCreate,
    EmployeeSkillList,
    EmployeeSkillRead,
    EmployeeSkillUpdate,
)
from app.modules.employees.services.background import EmployeeSkillService

router = APIRouter(prefix="/employees/{employee_id}/skills", tags=TAGS)
ITEM = "/{employee_skill_id}"


@router.get("", name="employees_list_employee_skills")
async def list_employee_skills(
    employee_id: uuid.UUID, session: DbSession, access: CanView
) -> EmployeeSkillList:
    records = await EmployeeSkillService(session, access).of(employee_id)
    return EmployeeSkillList(items=[EmployeeSkillRead.model_validate(record) for record in records])


@router.post(
    "",
    name="employees_create_employee_skill",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_employee_skill(
    employee_id: uuid.UUID, payload: EmployeeSkillCreate, session: DbSession, access: CanUpdate
) -> EmployeeSkillRead:
    """`409 duplicate_record` for one the employee has already: change its level instead."""
    record = await EmployeeSkillService(session, access).create(employee_id, payload)
    return EmployeeSkillRead.model_validate(record)


@router.patch(ITEM, name="employees_update_employee_skill", responses=CONFLICT_RESPONSES)
async def update_employee_skill(
    employee_id: uuid.UUID,
    employee_skill_id: uuid.UUID,
    payload: EmployeeSkillUpdate,
    session: DbSession,
    access: CanUpdate,
) -> EmployeeSkillRead:
    service = EmployeeSkillService(session, access)
    return EmployeeSkillRead.model_validate(
        await service.update(employee_id, employee_skill_id, payload)
    )


@router.delete(ITEM, name="employees_delete_employee_skill", status_code=status.HTTP_204_NO_CONTENT)
async def delete_employee_skill(
    employee_id: uuid.UUID, employee_skill_id: uuid.UUID, session: DbSession, access: CanUpdate
) -> None:
    await EmployeeSkillService(session, access).delete(employee_id, employee_skill_id)
