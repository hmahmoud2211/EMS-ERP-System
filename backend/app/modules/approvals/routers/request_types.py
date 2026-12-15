"""Request types: `/request-types`, and the catalog requesters raise from: `/request-catalog`
(D-090)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, status

from app.core.database import DbSession
from app.modules.approvals.repositories.specs import REQUEST_TYPE_SPEC
from app.modules.approvals.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanCreateRequests,
    CanManageRequestTypes,
    CanViewWorkflows,
)
from app.modules.approvals.schemas.request_types import (
    CatalogForm,
    RequestCatalog,
    RequestTypeCreate,
    RequestTypeRead,
    RequestTypeUpdate,
)
from app.modules.approvals.services.request_types import RequestTypeService
from app.shared.registries import get_registry
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(tags=TAGS)
list_query = ListQueryDependency(REQUEST_TYPE_SPEC)
PREFIX = "/request-types"


@router.get("/request-catalog", name="approvals_get_request_catalog")
async def get_catalog(
    session: DbSession, access: CanCreateRequests, request: Request
) -> RequestCatalog:
    """The request types that can take a request now, in display order."""
    return await RequestTypeService(session, access, get_registry(request.app)).catalog()


@router.get("/request-catalog/{request_type_id}", name="approvals_get_request_form")
async def get_catalog_form(
    request_type_id: uuid.UUID, session: DbSession, access: CanCreateRequests, request: Request
) -> CatalogForm:
    """A generic request type with its published form, to fill in a new request."""
    service = RequestTypeService(session, access, get_registry(request.app))
    return await service.catalog_form(request_type_id)


@router.get(PREFIX, name="approvals_list_request_types", openapi_extra=list_query.openapi_extra)
async def list_request_types(
    session: DbSession,
    access: CanViewWorkflows,
    request: Request,
    query: Annotated[ListQuery, Depends(list_query)],
) -> ListResponse[RequestTypeRead]:
    page = await RequestTypeService(session, access, get_registry(request.app)).page(query)
    return ListResponse[RequestTypeRead].from_page(page, RequestTypeRead)


@router.post(
    PREFIX,
    name="approvals_create_request_type",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_request_type(
    payload: RequestTypeCreate, session: DbSession, access: CanManageRequestTypes, request: Request
) -> RequestTypeRead:
    service = RequestTypeService(session, access, get_registry(request.app))
    return RequestTypeRead.model_validate(await service.create(payload))


@router.get(f"{PREFIX}/{{request_type_id}}", name="approvals_get_request_type")
async def get_request_type(
    request_type_id: uuid.UUID, session: DbSession, access: CanViewWorkflows, request: Request
) -> RequestTypeRead:
    service = RequestTypeService(session, access, get_registry(request.app))
    return RequestTypeRead.model_validate(await service.get(request_type_id))


@router.patch(
    f"{PREFIX}/{{request_type_id}}",
    name="approvals_update_request_type",
    responses=CONFLICT_RESPONSES,
)
async def update_request_type(
    request_type_id: uuid.UUID,
    payload: RequestTypeUpdate,
    session: DbSession,
    access: CanManageRequestTypes,
    request: Request,
) -> RequestTypeRead:
    """`active: false` takes the type out of the catalog; requests already raised go on."""
    service = RequestTypeService(session, access, get_registry(request.app))
    return RequestTypeRead.model_validate(await service.update(request_type_id, payload))
