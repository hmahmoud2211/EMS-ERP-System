"""Files of every module: `/files` (API_CONVENTIONS §11, D-092).

The bytes never pass through the API: the app sends them to storage with a signed URL, and reads
them with another. Any member uploads; what a file may become part of, and who may download it
then, is for the module of that record to say.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, status

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.core.idempotency import idempotency_unsupported
from app.core.resources import Resources
from app.modules.documents.permissions import SCAN_FLAG
from app.modules.documents.routers.common import CONFLICT_RESPONSES, TAGS, Own
from app.modules.documents.schemas.files import (
    DownloadUrlRead,
    UploadSessionCreate,
    UploadSessionRead,
)
from app.shared.registries import get_registry
from app.shared.schemas.files import FileRead
from app.shared.services.configuration import ConfigurationDependency
from app.shared.services.files.downloads import FileDownloads
from app.shared.services.files.uploads import FileUploads

router = APIRouter(prefix="/files", tags=TAGS)


async def _uploads(
    session: DbSession,
    member: Own,
    resources: Resources,
    request: Request,
    configuration: ConfigurationDependency,
) -> FileUploads:
    current = await configuration.for_organization(session, member.organization_id)
    return FileUploads(
        session,
        resources.storage,
        get_registry(request.app).files,
        resources.settings,
        member.organization_id,
        member.principal.user_id,
        scan=current.flag(SCAN_FLAG.key),
    )


def _downloads(
    session: DbSession, member: Own, resources: Resources, request: Request
) -> FileDownloads:
    return FileDownloads(session, resources.storage, get_registry(request.app).files, member)


# The routes' access rule, membership, is declared once: by these.
Uploads = Annotated[FileUploads, Depends(_uploads)]
Downloads = Annotated[FileDownloads, Depends(_downloads)]


@router.post(
    "/upload-sessions",
    name="documents_start_upload",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(idempotency_unsupported)],
    responses=error_responses(422),
)
async def start_upload(payload: UploadSessionCreate, uploads: Uploads) -> UploadSessionRead:
    """Takes no `Idempotency-Key`: the signed URL would be stored with one. A session that is
    never completed is deleted after a day."""
    upload = await uploads.start(
        payload.purpose, payload.file_name, payload.content_type, payload.size_bytes
    )
    return UploadSessionRead(
        upload_session_id=upload.file.id,
        upload_url=upload.url,
        required_headers=upload.headers,
        expires_at=upload.expires_at,
    )


@router.post(
    "/upload-sessions/{upload_session_id}/actions/complete",
    name="documents_complete_upload",
    responses=CONFLICT_RESPONSES,
)
async def complete_upload(upload_session_id: uuid.UUID, uploads: Uploads) -> FileRead:
    """Inspects the bytes. `409 conflict` while they haven't arrived; `422 file_rejected`, with a
    `reason`, when they aren't what was declared. The file's id is the session's."""
    return FileRead.model_validate(await uploads.complete(upload_session_id))


@router.get("/{file_id}", name="documents_get_file")
async def get_file(file_id: uuid.UUID, downloads: Downloads) -> FileRead:
    return FileRead.model_validate(await downloads.get(file_id))


@router.get(
    "/{file_id}/download-url", name="documents_get_download_url", responses=error_responses(409)
)
async def get_download_url(file_id: uuid.UUID, downloads: Downloads) -> DownloadUrlRead:
    """A URL that works for a few minutes, for whoever has it: don't store or share it. Every one
    handed out is recorded. `409 conflict` while the file waits for its malware scan."""
    download = await downloads.url(file_id)
    return DownloadUrlRead(url=download.url, expires_at=download.expires_at)
