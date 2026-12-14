"""Teams of the active organization: `/api/v1/teams`."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.organizations.enums import RecordStatus
from app.modules.organizations.repositories.specs import TEAM_SPEC
from app.modules.organizations.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageTeams,
    CanView,
    set_location,
)
from app.modules.organizations.schemas.teams import TeamCreate, TeamRead, TeamUpdate
from app.modules.organizations.services.teams import TeamService
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/teams", tags=TAGS)
list_query = ListQueryDependency(TEAM_SPEC)


@router.get("", name="organizations_list_teams", openapi_extra=list_query.openapi_extra)
async def list_teams(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[TeamRead]:
    page = await TeamService(session, access).page(query)
    return ListResponse[TeamRead].from_page(page, TeamRead)


@router.get("/{team_id}", name="organizations_get_team")
async def get_team(team_id: uuid.UUID, session: DbSession, access: CanView) -> TeamRead:
    return TeamRead.model_validate(await TeamService(session, access).get(team_id))


@router.post(
    "",
    name="organizations_create_team",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_team(
    payload: TeamCreate,
    session: DbSession,
    access: CanManageTeams,
    request: Request,
    response: Response,
) -> TeamRead:
    team = await TeamService(session, access).create(payload)
    set_location(request, response, "organizations_get_team", team_id=team.id)
    return TeamRead.model_validate(team)


@router.patch("/{team_id}", name="organizations_update_team", responses=CONFLICT_RESPONSES)
async def update_team(
    team_id: uuid.UUID, payload: TeamUpdate, session: DbSession, access: CanManageTeams
) -> TeamRead:
    return TeamRead.model_validate(await TeamService(session, access).update(team_id, payload))


@router.post(
    "/{team_id}/actions/activate",
    name="organizations_activate_team",
    responses=CONFLICT_RESPONSES,
)
async def activate_team(
    team_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanManageTeams
) -> TeamRead:
    """The team's department must be active."""
    service = TeamService(session, access)
    return TeamRead.model_validate(
        await service.set_status(team_id, RecordStatus.ACTIVE, payload.version)
    )


@router.post(
    "/{team_id}/actions/deactivate",
    name="organizations_deactivate_team",
    responses=CONFLICT_RESPONSES,
)
async def deactivate_team(
    team_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanManageTeams
) -> TeamRead:
    service = TeamService(session, access)
    return TeamRead.model_validate(
        await service.set_status(team_id, RecordStatus.INACTIVE, payload.version)
    )


@router.delete(
    "/{team_id}",
    name="organizations_delete_team",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_team(team_id: uuid.UUID, session: DbSession, access: CanManageTeams) -> None:
    """Only a team that nothing refers to can be deleted; otherwise deactivate it."""
    await TeamService(session, access).delete(team_id)
