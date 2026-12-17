"""Companies and legal entities: `/api/v1/organizations`."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.organizations.repositories.specs import ORGANIZATION_SPEC
from app.modules.organizations.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanCreateOrganizations,
    CanUpdateOrganizations,
    CanView,
)
from app.modules.organizations.schemas.organizations import (
    OrganizationCreate,
    OrganizationListItem,
    OrganizationRead,
    OrganizationUpdate,
)
from app.modules.organizations.services.organizations import OrganizationService
from app.shared.http import set_location
from app.shared.registries import get_registry
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency
from app.shared.services.usage import ActiveUsage

router = APIRouter(prefix="/organizations", tags=TAGS)
list_query = ListQueryDependency(ORGANIZATION_SPEC)


@router.get("", name="organizations_list_organizations", openapi_extra=list_query.openapi_extra)
async def list_organizations(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[OrganizationListItem]:
    """The active organization, or every organization for a group-wide (`all`) grant."""
    page = await OrganizationService(session, access).page(query)
    return ListResponse[OrganizationListItem].from_page(page, OrganizationListItem)


@router.get("/{organization_id}", name="organizations_get_organization")
async def get_organization(
    organization_id: uuid.UUID, session: DbSession, access: CanView
) -> OrganizationRead:
    organization = await OrganizationService(session, access).get(organization_id)
    return OrganizationRead.model_validate(organization)


@router.post(
    "",
    name="organizations_create_organization",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_organization(
    payload: OrganizationCreate,
    session: DbSession,
    access: CanCreateOrganizations,
    request: Request,
    response: Response,
) -> OrganizationRead:
    """Needs a group-wide (`all`) grant."""
    setups = get_registry(request.app).organization_setups
    organization = await OrganizationService(session, access).create(payload, setups)
    set_location(
        request, response, "organizations_get_organization", organization_id=organization.id
    )
    return OrganizationRead.model_validate(organization)


@router.patch(
    "/{organization_id}", name="organizations_update_organization", responses=CONFLICT_RESPONSES
)
async def update_organization(
    organization_id: uuid.UUID,
    payload: OrganizationUpdate,
    session: DbSession,
    access: CanUpdateOrganizations,
) -> OrganizationRead:
    """Changing `parent_organization_id` needs a group-wide (`all`) grant."""
    organization = await OrganizationService(session, access).update(organization_id, payload)
    return OrganizationRead.model_validate(organization)


@router.post(
    "/{organization_id}/actions/activate",
    name="organizations_activate_organization",
    responses=CONFLICT_RESPONSES,
)
async def activate_organization(
    organization_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanUpdateOrganizations,
) -> OrganizationRead:
    """Needs a group-wide (`all`) grant. The parent organization must be active."""
    service = OrganizationService(session, access)
    organization = await service.activate(organization_id, payload.version)
    return OrganizationRead.model_validate(organization)


@router.post(
    "/{organization_id}/actions/deactivate",
    name="organizations_deactivate_organization",
    responses=CONFLICT_RESPONSES,
)
async def deactivate_organization(
    organization_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanUpdateOrganizations,
    usage: ActiveUsage,
) -> OrganizationRead:
    """Needs a group-wide (`all`) grant. Active child organizations must be deactivated first."""
    service = OrganizationService(session, access)
    organization = await service.deactivate(organization_id, payload.version, usage)
    return OrganizationRead.model_validate(organization)
