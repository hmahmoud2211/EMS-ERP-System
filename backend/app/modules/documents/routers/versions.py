"""A document's versions and downloads: `/documents/{document_id}/versions`, `/downloads`
(D-092)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, status

from app.core.database import DbSession
from app.modules.documents.repositories.specs import DOWNLOAD_SPEC
from app.modules.documents.routers.common import CONFLICT_RESPONSES, TAGS, CanUpdate, Reader
from app.modules.documents.schemas.documents import (
    DocumentDownloadRead,
    DocumentRead,
    VersionCreate,
    VersionList,
)
from app.modules.documents.services.versions import VersionService
from app.modules.documents.services.views import DocumentViews
from app.shared.registries import get_registry
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/documents/{document_id}", tags=TAGS)
downloads_query = ListQueryDependency(DOWNLOAD_SPEC)


@router.get("/versions", name="documents_list_versions")
async def list_versions(
    document_id: uuid.UUID, session: DbSession, member: Reader, request: Request
) -> VersionList:
    registry = get_registry(request.app)
    versions = await VersionService(session, registry, member).of(document_id)
    return VersionList(items=await DocumentViews(session, registry, member).versions(versions))


@router.post(
    "/versions",
    name="documents_add_version",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def add_version(
    document_id: uuid.UUID,
    payload: VersionCreate,
    session: DbSession,
    access: CanUpdate,
    request: Request,
) -> DocumentRead:
    """Answers with the document, whose current version this now is."""
    registry = get_registry(request.app)
    document = await VersionService(session, registry, access).add(document_id, payload)
    return await DocumentViews(session, registry, access).read(document)


@router.get(
    "/downloads", name="documents_list_downloads", openapi_extra=downloads_query.openapi_extra
)
async def list_downloads(
    document_id: uuid.UUID,
    session: DbSession,
    access: CanUpdate,
    request: Request,
    query: Annotated[ListQuery, Depends(downloads_query)],
) -> ListResponse[DocumentDownloadRead]:
    """Who was given a download URL of any version, newest first."""
    registry = get_registry(request.app)
    page = await VersionService(session, registry, access).downloads(document_id, query)
    views = DocumentViews(session, registry, access)
    return listed(page, await views.downloads(document_id, page.items))
