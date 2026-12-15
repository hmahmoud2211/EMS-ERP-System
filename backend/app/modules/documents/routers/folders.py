"""Folders: `/document-folders` (D-092). Folders of a level the caller can't see look missing."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, status

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.core.permissions import AccessContext
from app.modules.documents.repositories.specs import FOLDER_SPEC
from app.modules.documents.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageFolders,
    CanView,
)
from app.modules.documents.schemas.folders import (
    FolderCreate,
    FolderListItem,
    FolderRead,
    FolderUpdate,
)
from app.modules.documents.services.access import DocumentAccess
from app.modules.documents.services.folders import FolderService
from app.shared.registries import get_registry
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/document-folders", tags=TAGS)
list_query = ListQueryDependency(FOLDER_SPEC)
ITEM = "/{folder_id}"


def _service(session: DbSession, access: AccessContext, request: Request) -> FolderService:
    return FolderService(session, DocumentAccess(session, get_registry(request.app), access))


@router.get("", name="documents_list_folders", openapi_extra=list_query.openapi_extra)
async def list_folders(
    session: DbSession,
    access: CanView,
    request: Request,
    query: Annotated[ListQuery, Depends(list_query)],
) -> ListResponse[FolderListItem]:
    """`parent_id__isnull=true` lists the top level."""
    page = await _service(session, access, request).page(query)
    return ListResponse[FolderListItem].from_page(page, FolderListItem)


@router.post(
    "",
    name="documents_create_folder",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_folder(
    payload: FolderCreate, session: DbSession, access: CanManageFolders, request: Request
) -> FolderRead:
    service = _service(session, access, request)
    return await service.read(await service.create(payload))


@router.get(ITEM, name="documents_get_folder")
async def get_folder(
    folder_id: uuid.UUID, session: DbSession, access: CanView, request: Request
) -> FolderRead:
    service = _service(session, access, request)
    return await service.read(await service.get(folder_id))


@router.patch(ITEM, name="documents_update_folder", responses=CONFLICT_RESPONSES)
async def update_folder(
    folder_id: uuid.UUID,
    payload: FolderUpdate,
    session: DbSession,
    access: CanManageFolders,
    request: Request,
) -> FolderRead:
    """Renames it, moves it with everything inside, or changes its level."""
    service = _service(session, access, request)
    return await service.read(await service.update(folder_id, payload))


@router.delete(
    ITEM,
    name="documents_delete_folder",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=error_responses(409),
)
async def delete_folder(
    folder_id: uuid.UUID, session: DbSession, access: CanManageFolders, request: Request
) -> None:
    """Only an empty one: `409 record_in_use` otherwise."""
    await _service(session, access, request).delete(folder_id)
