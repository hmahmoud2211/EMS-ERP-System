"""Documents: `/documents` (D-092). `services/access` says who reads which."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, status

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.modules.documents.repositories.specs import DOCUMENT_SPEC
from app.modules.documents.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanCreate,
    CanDelete,
    CanUpdate,
    CanView,
    Reader,
)
from app.modules.documents.schemas.documents import (
    DocumentCreate,
    DocumentListItem,
    DocumentRead,
    DocumentUpdate,
)
from app.modules.documents.services.documents import DocumentService
from app.modules.documents.services.views import DocumentViews
from app.shared.registries import get_registry
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/documents", tags=TAGS)
list_query = ListQueryDependency(DOCUMENT_SPEC)
ITEM = "/{document_id}"


@router.get("", name="documents_list_documents", openapi_extra=list_query.openapi_extra)
async def list_documents(
    session: DbSession,
    access: CanView,
    request: Request,
    query: Annotated[ListQuery, Depends(list_query)],
) -> ListResponse[DocumentListItem]:
    """The documents the caller may read. Those they were only asked to approve are in their
    approval inbox."""
    registry = get_registry(request.app)
    page = await DocumentService(session, registry, access).page(query)
    return listed(page, await DocumentViews(session, registry, access).list_items(page.items))


@router.post(
    "",
    name="documents_create_document",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_document(
    payload: DocumentCreate, session: DbSession, access: CanCreate, request: Request
) -> DocumentRead:
    registry = get_registry(request.app)
    document = await DocumentService(session, registry, access).create(payload)
    return await DocumentViews(session, registry, access).read(document)


@router.get(ITEM, name="documents_get_document")
async def get_document(
    document_id: uuid.UUID, session: DbSession, member: Reader, request: Request
) -> DocumentRead:
    """Also for the document's approvers, while its approval is in progress."""
    views = DocumentViews(session, get_registry(request.app), member)
    return await views.read(await views.desk.to_read(document_id))


@router.patch(ITEM, name="documents_update_document", responses=CONFLICT_RESPONSES)
async def update_document(
    document_id: uuid.UUID,
    payload: DocumentUpdate,
    session: DbSession,
    access: CanUpdate,
    request: Request,
) -> DocumentRead:
    registry = get_registry(request.app)
    document = await DocumentService(session, registry, access).update(document_id, payload)
    return await DocumentViews(session, registry, access).read(document)


@router.delete(
    ITEM,
    name="documents_delete_document",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=error_responses(409),
)
async def delete_document(
    document_id: uuid.UUID, session: DbSession, access: CanDelete, request: Request
) -> None:
    """For good, with every version. `409 documents.retained` while its retention period runs."""
    await DocumentService(session, get_registry(request.app), access).delete(document_id)
