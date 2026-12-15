"""User accounts, maintained by administrators: `/api/v1/users` (D-064, D-072)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.core.idempotency import idempotency_unsupported
from app.modules.users.repositories.specs import USER_SPEC
from app.modules.users.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanCreate,
    CanUpdate,
    CanView,
    PasswordHasher,
)
from app.modules.users.schemas.users import UserCreate, UserListItem, UserRead, UserUpdate
from app.modules.users.services.accounts import UserAdminService
from app.shared.http import set_location
from app.shared.schemas.pagination import ListResponse
from app.shared.services.membership import MembershipsDependency
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/users", tags=TAGS)
list_query = ListQueryDependency(USER_SPEC)


@router.get("", name="users_list_users", openapi_extra=list_query.openapi_extra)
async def list_users(
    session: DbSession,
    access: CanView,
    query: Annotated[ListQuery, Depends(list_query)],
    memberships: MembershipsDependency,
) -> ListResponse[UserListItem]:
    """The accounts the grant covers, suspended ones included: every account with `all` scope,
    the active organization's members with `organization`, those in reach with a narrower one."""
    page = await UserAdminService(session, access, memberships).page(query)
    return ListResponse[UserListItem].from_page(page, UserListItem)


@router.get("/{user_id}", name="users_get_user")
async def get_user(
    user_id: uuid.UUID, session: DbSession, access: CanView, memberships: MembershipsDependency
) -> UserRead:
    user = await UserAdminService(session, access, memberships).get(user_id)
    return UserRead.model_validate(user)


@router.post(
    "",
    name="users_create_user",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
    # The body may carry an initial password (D-087).
    dependencies=[Depends(idempotency_unsupported)],
)
async def create_user(
    payload: UserCreate,
    session: DbSession,
    access: CanCreate,
    *,
    passwords: PasswordHasher,
    memberships: MembershipsDependency,
    request: Request,
    response: Response,
) -> UserRead:
    """An internal account with an initial password. Email addresses are unique, in any case."""
    user = await UserAdminService(session, access, memberships).create(payload, passwords)
    set_location(request, response, "users_get_user", user_id=user.id)
    return UserRead.model_validate(user)


@router.patch("/{user_id}", name="users_update_user", responses=CONFLICT_RESPONSES)
async def update_user(
    user_id: uuid.UUID,
    payload: UserUpdate,
    session: DbSession,
    access: CanUpdate,
    memberships: MembershipsDependency,
) -> UserRead:
    user = await UserAdminService(session, access, memberships).update(user_id, payload)
    return UserRead.model_validate(user)
