"""Document categories: `/document-categories` (D-092). They have no deletion: `active: false`
takes one out of use."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.core.database import DbSession
from app.core.permissions import AccessContext
from app.modules.documents.models import DocumentCategory
from app.modules.documents.repositories.specs import CATEGORY_SPEC
from app.modules.documents.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageRetention,
    CanView,
)
from app.modules.documents.schemas.catalogs import CategoryCreate, CategoryRead, CategoryUpdate
from app.modules.documents.services.catalogs import CatalogService
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/document-categories", tags=TAGS)
list_query = ListQueryDependency(CATEGORY_SPEC)
ITEM = "/{category_id}"


def _service(session: DbSession, access: AccessContext) -> CatalogService[DocumentCategory]:
    return CatalogService(session, access.organization_id, DocumentCategory)


@router.get("", name="documents_list_categories", openapi_extra=list_query.openapi_extra)
async def list_categories(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[CategoryRead]:
    page = await _service(session, access).page(query)
    return ListResponse[CategoryRead].from_page(page, CategoryRead)


@router.post(
    "",
    name="documents_create_category",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_category(
    payload: CategoryCreate, session: DbSession, access: CanManageRetention
) -> CategoryRead:
    return CategoryRead.model_validate(await _service(session, access).create(payload))


@router.get(ITEM, name="documents_get_category")
async def get_category(category_id: uuid.UUID, session: DbSession, access: CanView) -> CategoryRead:
    return CategoryRead.model_validate(await _service(session, access).get(category_id))


@router.patch(ITEM, name="documents_update_category", responses=CONFLICT_RESPONSES)
async def update_category(
    category_id: uuid.UUID, payload: CategoryUpdate, session: DbSession, access: CanManageRetention
) -> CategoryRead:
    """A new retention policy applies to new documents of the category."""
    record = await _service(session, access).update(category_id, payload)
    return CategoryRead.model_validate(record)
