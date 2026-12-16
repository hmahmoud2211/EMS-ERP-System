"""The organization's specializations and skills: `/api/v1/skills` (D-101). Whoever may see
employees may read the list."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.employees.repositories.specs import SKILL_SPEC
from app.modules.employees.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageSkills,
    CanView,
)
from app.modules.employees.schemas.skills import (
    SkillCreate,
    SkillRead,
    SkillUpdate,
)
from app.modules.employees.services.skills import SkillService
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/skills", tags=TAGS)
list_query = ListQueryDependency(SKILL_SPEC)
ITEM = "/{skill_id}"


@router.get("", name="employees_list_skills", openapi_extra=list_query.openapi_extra)
async def list_skills(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[SkillRead]:
    page = await SkillService(session, access).page(query)
    return ListResponse[SkillRead].from_page(page, SkillRead)


@router.get(ITEM, name="employees_get_skill")
async def get_skill(skill_id: uuid.UUID, session: DbSession, access: CanView) -> SkillRead:
    record = await SkillService(session, access).get(skill_id)
    return SkillRead.model_validate(record)


@router.post(
    "",
    name="employees_create_skill",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_skill(
    payload: SkillCreate,
    session: DbSession,
    access: CanManageSkills,
    request: Request,
    response: Response,
) -> SkillRead:
    record = await SkillService(session, access).create(payload)
    set_location(request, response, "employees_get_skill", skill_id=record.id)
    return SkillRead.model_validate(record)


@router.patch(ITEM, name="employees_update_skill", responses=CONFLICT_RESPONSES)
async def update_skill(
    skill_id: uuid.UUID,
    payload: SkillUpdate,
    session: DbSession,
    access: CanManageSkills,
) -> SkillRead:
    record = await SkillService(session, access).update(skill_id, payload)
    return SkillRead.model_validate(record)


@router.post(
    f"{ITEM}/actions/activate",
    name="employees_activate_skill",
    responses=CONFLICT_RESPONSES,
)
async def activate_skill(
    skill_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageSkills,
) -> SkillRead:
    service = SkillService(session, access)
    record = await service.activate(skill_id, payload.version)
    return SkillRead.model_validate(record)


@router.post(
    f"{ITEM}/actions/deactivate",
    name="employees_deactivate_skill",
    responses=CONFLICT_RESPONSES,
)
async def deactivate_skill(
    skill_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageSkills,
) -> SkillRead:
    """It can't be newly given to anybody. Whoever has it keeps it."""
    service = SkillService(session, access)
    record = await service.deactivate(skill_id, payload.version)
    return SkillRead.model_validate(record)


@router.delete(
    ITEM,
    name="employees_delete_skill",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_skill(skill_id: uuid.UUID, session: DbSession, access: CanManageSkills) -> None:
    """Only one that nobody has; otherwise deactivate it."""
    await SkillService(session, access).delete(skill_id)
