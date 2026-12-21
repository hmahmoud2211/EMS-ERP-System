"""Access declarations shared by the module's routers (API_CONVENTIONS §17)."""

from collections.abc import Awaitable, Callable
from typing import Annotated, Any, Final

from fastapi import Depends, Request

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, Member, require_membership, require_permission
from app.modules.contracts import permissions
from app.modules.contracts.services.access import ContractDesk
from app.shared.registries import get_registry

TAGS: list[str | Any] = ["contracts"]
CONFLICT_RESPONSES: Final = error_responses(409)
# What the routes that answer with a contract or a variation share.
OPTIONS: Final[dict[str, Any]] = {
    "response_model_exclude_unset": True,
    "responses": CONFLICT_RESPONSES,
}
ITEM: Final = "/contracts/{contract_id}"


def _desk(permission: str) -> Callable[..., Awaitable[ContractDesk]]:
    """The caller's contracts, for a route that needs the permission."""
    rule = require_permission(permission)

    async def open_desk(
        session: DbSession, access: Annotated[AccessContext, Depends(rule)], request: Request
    ) -> ContractDesk:
        return ContractDesk(session, get_registry(request.app), access)

    return open_desk


async def _reader_desk(
    session: DbSession,
    member: Annotated[Member, Depends(require_membership(permissions.MODULE_ID))],
    request: Request,
) -> ContractDesk:
    return ContractDesk(session, get_registry(request.app), member)


# Approvers read a contract, and a variation, without `contracts.view`: its own rules decide
# (`services/access`).
ReadDesk = Annotated[ContractDesk, Depends(_reader_desk)]
ViewDesk = Annotated[ContractDesk, Depends(_desk(permissions.VIEW))]
CreateDesk = Annotated[ContractDesk, Depends(_desk(permissions.CREATE))]
UpdateDesk = Annotated[ContractDesk, Depends(_desk(permissions.UPDATE))]
DeleteDesk = Annotated[ContractDesk, Depends(_desk(permissions.DELETE))]
VariationsDesk = Annotated[ContractDesk, Depends(_desk(permissions.VARIATIONS_MANAGE))]
AmendmentsDesk = Annotated[ContractDesk, Depends(_desk(permissions.AMENDMENTS_MANAGE))]
