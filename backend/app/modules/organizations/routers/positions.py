"""Job positions of the active organization: `/api/v1/job-positions`."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.organizations.repositories.specs import JOB_POSITION_SPEC
from app.modules.organizations.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManagePositions,
    CanView,
)
from app.modules.organizations.schemas.positions import (
    JobPositionCreate,
    JobPositionRead,
    JobPositionUpdate,
)
from app.modules.organizations.services.positions import JobPositionService
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency
from app.shared.services.usage import ActiveUsage

router = APIRouter(prefix="/job-positions", tags=TAGS)
list_query = ListQueryDependency(JOB_POSITION_SPEC)


@router.get("", name="organizations_list_job_positions", openapi_extra=list_query.openapi_extra)
async def list_job_positions(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[JobPositionRead]:
    page = await JobPositionService(session, access).page(query)
    return ListResponse[JobPositionRead].from_page(page, JobPositionRead)


@router.get("/{position_id}", name="organizations_get_job_position")
async def get_job_position(
    position_id: uuid.UUID, session: DbSession, access: CanView
) -> JobPositionRead:
    position = await JobPositionService(session, access).get(position_id)
    return JobPositionRead.model_validate(position)


@router.post(
    "",
    name="organizations_create_job_position",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_job_position(
    payload: JobPositionCreate,
    session: DbSession,
    access: CanManagePositions,
    request: Request,
    response: Response,
) -> JobPositionRead:
    position = await JobPositionService(session, access).create(payload)
    set_location(request, response, "organizations_get_job_position", position_id=position.id)
    return JobPositionRead.model_validate(position)


@router.patch(
    "/{position_id}", name="organizations_update_job_position", responses=CONFLICT_RESPONSES
)
async def update_job_position(
    position_id: uuid.UUID,
    payload: JobPositionUpdate,
    session: DbSession,
    access: CanManagePositions,
) -> JobPositionRead:
    position = await JobPositionService(session, access).update(position_id, payload)
    return JobPositionRead.model_validate(position)


@router.post(
    "/{position_id}/actions/activate",
    name="organizations_activate_job_position",
    responses=CONFLICT_RESPONSES,
)
async def activate_job_position(
    position_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManagePositions,
) -> JobPositionRead:
    """The position's department, if it has one, must be active."""
    service = JobPositionService(session, access)
    position = await service.activate(position_id, payload.version)
    return JobPositionRead.model_validate(position)


@router.post(
    "/{position_id}/actions/deactivate",
    name="organizations_deactivate_job_position",
    responses=CONFLICT_RESPONSES,
)
async def deactivate_job_position(
    position_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManagePositions,
    usage: ActiveUsage,
) -> JobPositionRead:
    service = JobPositionService(session, access)
    position = await service.deactivate(position_id, payload.version, usage)
    return JobPositionRead.model_validate(position)


@router.delete(
    "/{position_id}",
    name="organizations_delete_job_position",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_job_position(
    position_id: uuid.UUID, session: DbSession, access: CanManagePositions
) -> None:
    """Only a position that nothing refers to can be deleted; otherwise deactivate it."""
    await JobPositionService(session, access).delete(position_id)
