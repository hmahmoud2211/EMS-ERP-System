"""`GET /me/bootstrap` (MODULE_REGISTRY §1, API_CONVENTIONS §2)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request

from app.core.database import DbSession
from app.core.permissions import require_authenticated
from app.core.security import CurrentPrincipal
from app.modules.settings.routers.common import TAGS
from app.modules.settings.schemas.bootstrap import BootstrapRead
from app.modules.settings.services.bootstrap import BootstrapService

router = APIRouter(prefix="/me", tags=TAGS, dependencies=[Depends(require_authenticated)])


@router.get("/bootstrap", name="settings_get_bootstrap")
async def get_bootstrap(
    session: DbSession,
    principal: CurrentPrincipal,
    request: Request,
    x_organization_id: Annotated[
        uuid.UUID | None,
        Header(alias="X-Organization-ID", description="The organization to load; optional"),
    ] = None,
) -> BootstrapRead:
    """The account, its organizations, and the active one's permissions, modules, flags, and
    branding. Allowed while a password change is required."""
    return await BootstrapService(session, request, principal).bootstrap(x_organization_id)
