"""The documents of other modules' records: `/document-links` (D-125). `services/links` says who
sees and changes which."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, status

from app.core.database import DbSession
from app.modules.documents.models.links import RECORD_TYPE_MAX_LENGTH
from app.modules.documents.repositories.specs import LINK_SPEC
from app.modules.documents.routers.common import CONFLICT_RESPONSES, TAGS, Own
from app.modules.documents.schemas.links import DocumentLinkCreate, DocumentLinkRead
from app.modules.documents.schemas.records import RECORD_TYPE_PATTERN, LinkTo
from app.modules.documents.services.links import DocumentLinks
from app.modules.documents.services.views import DocumentViews
from app.shared.registries import get_registry
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/document-links", tags=TAGS)
list_query = ListQueryDependency(LINK_SPEC, besides=("record_type", "record_id"))


async def _record(
    record_type: Annotated[
        str, Query(max_length=RECORD_TYPE_MAX_LENGTH, pattern=RECORD_TYPE_PATTERN)
    ],
    record_id: uuid.UUID,
) -> LinkTo:
    return LinkTo(record_type=record_type, record_id=record_id)


Record = Annotated[LinkTo, Depends(_record)]


@router.get("", name="documents_list_links", openapi_extra=list_query.openapi_extra)
async def list_links(
    record: Record,
    session: DbSession,
    member: Own,
    request: Request,
    query: Annotated[ListQuery, Depends(list_query)],
) -> ListResponse[DocumentLinkRead]:
    """A record's documents: those the caller reads in the library, and the internal ones. `404`
    for a record they don't see."""
    registry = get_registry(request.app)
    page = await DocumentLinks(session, registry, member).page(record, query)
    return listed(page, await DocumentViews(session, registry, member).links(page.items))


@router.post(
    "",
    name="documents_create_link",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_link(
    payload: DocumentLinkCreate, session: DbSession, member: Own, request: Request
) -> DocumentLinkRead:
    registry = get_registry(request.app)
    link = await DocumentLinks(session, registry, member).create(payload)
    [read] = await DocumentViews(session, registry, member).links([link])
    return read


@router.delete(
    "/{link_id}",
    name="documents_delete_link",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_link(
    link_id: uuid.UUID, session: DbSession, member: Own, request: Request
) -> None:
    """The document stays in the library."""
    await DocumentLinks(session, get_registry(request.app), member).delete(link_id)
