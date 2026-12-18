"""Access declarations shared by the module's routers (API_CONVENTIONS §17)."""

from collections.abc import Awaitable, Callable
from typing import Annotated, Any, Final

from fastapi import Depends, Request

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, Member, require_membership, require_permission
from app.modules.sales import permissions
from app.modules.sales.services.access import SalesDesk
from app.shared.registries import get_registry

TAGS: list[str | Any] = ["sales"]
CONFLICT_RESPONSES: Final = error_responses(409)
ITEM: Final = "/quotations/{quotation_id}"


def _desk(permission: str) -> Callable[..., Awaitable[SalesDesk]]:
    """The caller's quotations, for a route that needs the permission."""
    rule = require_permission(permission)

    async def open_desk(
        session: DbSession, access: Annotated[AccessContext, Depends(rule)], request: Request
    ) -> SalesDesk:
        return SalesDesk(session, get_registry(request.app), access)

    return open_desk


async def _reader_desk(
    session: DbSession,
    member: Annotated[Member, Depends(require_membership(permissions.MODULE_ID))],
    request: Request,
) -> SalesDesk:
    return SalesDesk(session, get_registry(request.app), member)


# Approvers read a quotation without `sales.view`, so its own rules decide (`services/access`).
ReadDesk = Annotated[SalesDesk, Depends(_reader_desk)]
ViewDesk = Annotated[SalesDesk, Depends(_desk(permissions.VIEW))]
CreateDesk = Annotated[SalesDesk, Depends(_desk(permissions.CREATE))]
UpdateDesk = Annotated[SalesDesk, Depends(_desk(permissions.UPDATE))]
DeleteDesk = Annotated[SalesDesk, Depends(_desk(permissions.DELETE))]
