"""Access declarations shared by the module's routers (API_CONVENTIONS §17)."""

from collections.abc import Awaitable, Callable
from typing import Annotated, Any, Final

from fastapi import Depends, Request

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, require_permission
from app.modules.tenders import permissions
from app.modules.tenders.services.access import TenderDesk
from app.shared.registries import get_registry

TAGS: list[str | Any] = ["tenders"]
CONFLICT_RESPONSES: Final = error_responses(409)
ITEM: Final = "/tenders/{tender_id}"


def _desk(permission: str) -> Callable[..., Awaitable[TenderDesk]]:
    """The caller's tenders, for a route that needs the permission."""
    rule = require_permission(permission)

    async def open_desk(
        session: DbSession, access: Annotated[AccessContext, Depends(rule)], request: Request
    ) -> TenderDesk:
        return TenderDesk(session, get_registry(request.app), access)

    return open_desk


ViewDesk = Annotated[TenderDesk, Depends(_desk(permissions.VIEW))]
CreateDesk = Annotated[TenderDesk, Depends(_desk(permissions.CREATE))]
UpdateDesk = Annotated[TenderDesk, Depends(_desk(permissions.UPDATE))]
DeleteDesk = Annotated[TenderDesk, Depends(_desk(permissions.DELETE))]
SubmitDesk = Annotated[TenderDesk, Depends(_desk(permissions.SUBMIT))]
