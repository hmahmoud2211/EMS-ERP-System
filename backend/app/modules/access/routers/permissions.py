"""The permission catalogue: `/api/v1/permissions` (PERMISSIONS §4)."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.database import DbSession
from app.modules.access.repositories.catalogue import PermissionRepository
from app.modules.access.repositories.specs import PERMISSION_SPEC
from app.modules.access.routers.common import TAGS, CanViewPermissions
from app.modules.access.schemas.permissions import PermissionRead
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/permissions", tags=TAGS)
list_query = ListQueryDependency(PERMISSION_SPEC)


@router.get("", name="access_list_permissions", openapi_extra=list_query.openapi_extra)
async def list_permissions(
    session: DbSession, _: CanViewPermissions, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[PermissionRead]:
    """Every current permission, with its descriptions. Deprecated ones are left out."""
    page = await PermissionRepository(session).page(query)
    return ListResponse[PermissionRead].from_page(page, PermissionRead)
