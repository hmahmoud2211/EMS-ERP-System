"""The authenticated principal (ARCHITECTURE §6.1, SECURITY §3).

The kernel defines what a principal is and how a route obtains one. The auth module (P1-09)
registers the authenticator that verifies access tokens. Until an authenticator is registered,
every protected route answers 401: the API fails closed.
"""

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import DbSession
from app.core.exceptions import AppError, ErrorCode
from app.core.request_context import user_id_var
from app.shared.registries import get_registry


@dataclass(frozen=True)
class Principal:
    """The user a request acts for. Authorization data comes from the permission resolver."""

    user_id: uuid.UUID


# Returns the principal for valid credentials, or None when there are none or they are invalid.
type Authenticator = Callable[[Request, AsyncSession], Awaitable[Principal | None]]


async def get_principal(request: Request, session: DbSession) -> Principal:
    authenticator = get_registry(request.app).authenticator
    principal = await authenticator(request, session) if authenticator is not None else None
    if principal is None:
        raise AppError(ErrorCode.AUTHENTICATION_REQUIRED, headers={"WWW-Authenticate": "Bearer"})
    user_id_var.set(str(principal.user_id))
    return principal


CurrentPrincipal = Annotated[Principal, Depends(get_principal)]
