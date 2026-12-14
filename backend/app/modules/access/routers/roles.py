"""Roles: `/api/v1/roles` (PERMISSIONS §5). Group-wide templates, plus the organization's own."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.access.repositories.specs import ROLE_SPEC
from app.modules.access.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanCreateRoles,
    CanDeleteRoles,
    CanUpdateRoles,
    CanViewRoles,
)
from app.modules.access.schemas.roles import RoleCreate, RoleListItem, RoleRead, RoleUpdate
from app.modules.access.services.roles import RoleService
from app.shared.http import set_location
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/roles", tags=TAGS)
list_query = ListQueryDependency(ROLE_SPEC)


@router.get("", name="access_list_roles", openapi_extra=list_query.openapi_extra)
async def list_roles(
    session: DbSession, access: CanViewRoles, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[RoleListItem]:
    """The group-wide roles and the active organization's custom roles."""
    page = await RoleService(session, access).page(query)
    return ListResponse[RoleListItem].from_page(page, RoleListItem)


@router.get("/{role_id}", name="access_get_role")
async def get_role(role_id: uuid.UUID, session: DbSession, access: CanViewRoles) -> RoleRead:
    return RoleRead.of(await RoleService(session, access).get(role_id))


@router.post(
    "", name="access_create_role", status_code=status.HTTP_201_CREATED, responses=CONFLICT_RESPONSES
)
async def create_role(
    payload: RoleCreate,
    session: DbSession,
    access: CanCreateRoles,
    *,
    request: Request,
    response: Response,
) -> RoleRead:
    """A custom role of the active organization. Its grants can't reach other organizations."""
    role = await RoleService(session, access).create(payload)
    set_location(request, response, "access_get_role", role_id=role.id)
    return RoleRead.of(role)


@router.patch("/{role_id}", name="access_update_role", responses=CONFLICT_RESPONSES)
async def update_role(
    role_id: uuid.UUID, payload: RoleUpdate, session: DbSession, access: CanUpdateRoles
) -> RoleRead:
    """Templates need a group-wide grant; `super_admin` can't change. Nobody widens a role they
    hold themselves (SoD-06)."""
    return RoleRead.of(await RoleService(session, access).update(role_id, payload))


@router.delete(
    "/{role_id}",
    name="access_delete_role",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_role(role_id: uuid.UUID, session: DbSession, access: CanDeleteRoles) -> None:
    """Only a custom role that was never assigned can be deleted."""
    await RoleService(session, access).delete(role_id)
