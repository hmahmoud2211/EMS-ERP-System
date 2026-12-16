"""Where people of the active organization work: `/api/v1/business-locations` (D-103)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.organizations.repositories.specs import BUSINESS_LOCATION_SPEC
from app.modules.organizations.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageLocations,
    CanView,
)
from app.modules.organizations.schemas.business_locations import (
    BusinessLocationCreate,
    BusinessLocationRead,
    BusinessLocationUpdate,
)
from app.modules.organizations.services.business_locations import BusinessLocationService
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency
from app.shared.services.usage import ActiveUsage

router = APIRouter(prefix="/business-locations", tags=TAGS)
list_query = ListQueryDependency(BUSINESS_LOCATION_SPEC)


@router.get(
    "", name="organizations_list_business_locations", openapi_extra=list_query.openapi_extra
)
async def list_business_locations(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[BusinessLocationRead]:
    page = await BusinessLocationService(session, access).page(query)
    return ListResponse[BusinessLocationRead].from_page(page, BusinessLocationRead)


@router.get("/{location_id}", name="organizations_get_business_location")
async def get_business_location(
    location_id: uuid.UUID, session: DbSession, access: CanView
) -> BusinessLocationRead:
    return BusinessLocationRead.model_validate(
        await BusinessLocationService(session, access).get(location_id)
    )


@router.post(
    "",
    name="organizations_create_business_location",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_business_location(
    payload: BusinessLocationCreate,
    session: DbSession,
    access: CanManageLocations,
    request: Request,
    response: Response,
) -> BusinessLocationRead:
    location = await BusinessLocationService(session, access).create(payload)
    set_location(request, response, "organizations_get_business_location", location_id=location.id)
    return BusinessLocationRead.model_validate(location)


@router.patch(
    "/{location_id}", name="organizations_update_business_location", responses=CONFLICT_RESPONSES
)
async def update_business_location(
    location_id: uuid.UUID,
    payload: BusinessLocationUpdate,
    session: DbSession,
    access: CanManageLocations,
) -> BusinessLocationRead:
    return BusinessLocationRead.model_validate(
        await BusinessLocationService(session, access).update(location_id, payload)
    )


@router.post(
    "/{location_id}/actions/activate",
    name="organizations_activate_business_location",
    responses=CONFLICT_RESPONSES,
)
async def activate_business_location(
    location_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanManageLocations
) -> BusinessLocationRead:
    """The location's branch, if it has one, must be active."""
    service = BusinessLocationService(session, access)
    return BusinessLocationRead.model_validate(await service.activate(location_id, payload.version))


@router.post(
    "/{location_id}/actions/deactivate",
    name="organizations_deactivate_business_location",
    responses=CONFLICT_RESPONSES,
)
async def deactivate_business_location(
    location_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageLocations,
    usage: ActiveUsage,
) -> BusinessLocationRead:
    """Refused while somebody is to work there (`409 organizations.active_dependents`)."""
    service = BusinessLocationService(session, access)
    return BusinessLocationRead.model_validate(
        await service.deactivate(location_id, payload.version, usage)
    )


@router.delete(
    "/{location_id}",
    name="organizations_delete_business_location",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_business_location(
    location_id: uuid.UUID, session: DbSession, access: CanManageLocations
) -> None:
    """Only a location that nothing refers to can be deleted; otherwise deactivate it."""
    await BusinessLocationService(session, access).delete(location_id)
