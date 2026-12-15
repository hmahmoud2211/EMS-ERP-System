"""What can be done with a document: `/documents/{document_id}/actions/…` (D-092)."""

import uuid

from fastapi import APIRouter, Request

from app.core.database import DbSession
from app.modules.documents.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageRetention,
    CanUpdate,
)
from app.modules.documents.schemas.documents import (
    DocumentRead,
    DocumentSubmit,
    DocumentWithdraw,
    RetentionPolicyChoice,
)
from app.modules.documents.services.approval import DocumentApprovals
from app.modules.documents.services.lifecycle import DocumentLifecycle
from app.modules.documents.services.views import DocumentViews
from app.shared.registries import get_registry
from app.shared.schemas.base import ActionRequest

router = APIRouter(prefix="/documents/{document_id}/actions", tags=TAGS)


@router.post("/submit", name="documents_submit_document", responses=CONFLICT_RESPONSES)
async def submit_document(
    document_id: uuid.UUID,
    payload: DocumentSubmit,
    session: DbSession,
    access: CanUpdate,
    request: Request,
) -> DocumentRead:
    """Sends the current version for approval. Nothing of the document changes meanwhile."""
    registry = get_registry(request.app)
    document = await DocumentApprovals(session, registry, access).submit(document_id, payload)
    return await DocumentViews(session, registry, access).read(document)


@router.post("/withdraw", name="documents_withdraw_document", responses=CONFLICT_RESPONSES)
async def withdraw_document(
    document_id: uuid.UUID,
    payload: DocumentWithdraw,
    session: DbSession,
    access: CanUpdate,
    request: Request,
) -> DocumentRead:
    """Ends its approval: once returned, or in review where the workflow allows it."""
    registry = get_registry(request.app)
    document = await DocumentApprovals(session, registry, access).withdraw(document_id, payload)
    return await DocumentViews(session, registry, access).read(document)


@router.post("/archive", name="documents_archive_document", responses=CONFLICT_RESPONSES)
async def archive_document(
    document_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanUpdate,
    request: Request,
) -> DocumentRead:
    """Takes it out of use: it can be read, but not changed."""
    registry = get_registry(request.app)
    document = await DocumentLifecycle(session, registry, access).archive(document_id, payload)
    return await DocumentViews(session, registry, access).read(document)


@router.post("/restore", name="documents_restore_document", responses=CONFLICT_RESPONSES)
async def restore_document(
    document_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanUpdate,
    request: Request,
) -> DocumentRead:
    registry = get_registry(request.app)
    document = await DocumentLifecycle(session, registry, access).restore(document_id, payload)
    return await DocumentViews(session, registry, access).read(document)


@router.post(
    "/set-retention-policy", name="documents_set_retention_policy", responses=CONFLICT_RESPONSES
)
async def set_retention_policy(
    document_id: uuid.UUID,
    payload: RetentionPolicyChoice,
    session: DbSession,
    access: CanManageRetention,
    request: Request,
) -> DocumentRead:
    """Chooses what the document is kept under, whatever its category says; null lifts it."""
    registry = get_registry(request.app)
    document = await DocumentLifecycle(session, registry, access).set_policy(document_id, payload)
    return await DocumentViews(session, registry, access).read(document)
