"""Sending a document for approval, and what its outcome does (D-089, D-092).

The organization sets up a request type for documents, with its workflow. A workflow may route by
the document's level (`confidentiality`, the stricter of its own and its folder's) and by its
`category` code. Whoever uploaded the current version can't approve it, nor can whoever submits it.
"""

import uuid
from datetime import UTC, datetime
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.approvals import interface as approvals
from app.modules.documents import permissions
from app.modules.documents.enums import DOCUMENT, Confidentiality, DocumentStatus
from app.modules.documents.exceptions import DocumentsError, documents_error
from app.modules.documents.models import DOCUMENT_TYPE, Document, DocumentCategory
from app.modules.documents.repositories.catalogs import CatalogRepository
from app.modules.documents.repositories.documents import DocumentRepository
from app.modules.documents.schemas.documents import DocumentSubmit, DocumentWithdraw
from app.modules.documents.services.access import Caller
from app.modules.documents.services.desk import DocumentDesk
from app.shared.models.files import FileStatus
from app.shared.registries import ModuleRegistry
from app.shared.services.approvables import (
    ApprovableType,
    ApprovalOutcome,
    ApprovalSubject,
    Fact,
    FactKind,
    Outcome,
)
from app.shared.services.configuration import ConfigurationSource
from app.shared.services.files.attachments import files_by_id

_ACTIONS: Final = {
    Outcome.APPROVED: "approve",
    Outcome.REJECTED: "reject",
    Outcome.RETURNED: "return",
    Outcome.CANCELLED: "withdraw",
}


class DocumentApprovals:
    def __init__(self, session: AsyncSession, registry: ModuleRegistry, caller: Caller) -> None:
        self.session = session
        self.registry = registry
        self.organization_id = caller.organization_id
        self.user_id = caller.principal.user_id
        self.desk = DocumentDesk(session, registry, caller)
        self.repository = self.desk.repository

    async def submit(self, document_id: uuid.UUID, payload: DocumentSubmit) -> Document:
        """A draft starts an approval. A returned document goes back into its own, under the same
        workflow version and for the same requester."""
        document = await self.desk.to_change(document_id, payload.version, permissions.UPDATE)
        returned = document.status == DocumentStatus.RETURNED
        status = DOCUMENT.target("submit", document.status)
        version = await self.repository.current_version(document)
        files = await files_by_id(self.session, self.organization_id, [version.file_id])
        if files[version.file_id].status != FileStatus.AVAILABLE:
            raise documents_error(DocumentsError.FILE_NOT_READY)
        uploader = version.created_by_id or document.owner_user_id
        if returned:
            subject = await self._resubmission(document, uploader)
        else:
            chosen = await self._request_type(payload.request_type_id)
            subject = await self._subject(document, self.user_id, uploader, chosen.id)
        document.status = status
        await self.session.flush()  # Before the engine, whose outcome may already move it on.
        if returned:
            await approvals.resubmit(self.session, self.registry, subject, self.user_id)
        else:
            await approvals.submit(
                self.session, self.registry, subject, chosen.workflow_definition_id
            )
        await self.session.commit()
        await self.session.refresh(document)
        return document

    async def withdraw(self, document_id: uuid.UUID, payload: DocumentWithdraw) -> Document:
        """Once returned, or in review where its workflow allows it: a draft again."""
        document = await self.desk.to_change(document_id, payload.version, permissions.UPDATE)
        DOCUMENT.target("withdraw", document.status)
        subject = await self._resubmission(document, document.owner_user_id)
        await approvals.cancel(self.session, self.registry, subject, self.user_id, payload.comment)
        await self.session.commit()
        await self.session.refresh(document)
        return document

    async def _request_type(self, request_type_id: uuid.UUID | None) -> approvals.AvailableType:
        available = {
            kind.id: kind
            for kind in await approvals.available_types(
                self.session, self.organization_id, DOCUMENT_TYPE
            )
        }
        if not available or not await self._approvals_on():
            raise documents_error(DocumentsError.APPROVAL_UNAVAILABLE)
        if request_type_id is None and len(available) == 1:
            return next(iter(available.values()))
        if request_type_id not in available:
            missing = request_type_id is None
            code = FieldErrorCode.REQUIRED if missing else FieldErrorCode.INVALID_REFERENCE
            raise AppError(
                ErrorCode.VALIDATION_ERROR, details=[field_detail("request_type_id", code)]
            )
        return available[request_type_id]

    async def _approvals_on(self) -> bool:
        """With the approvals module off, nobody could decide."""
        source = ConfigurationSource(
            self.registry.feature_flags, self.registry.configuration_reader
        )
        current = await source.for_organization(self.session, self.organization_id)
        return current.module_enabled("approvals")

    async def _resubmission(self, document: Document, uploader: uuid.UUID) -> ApprovalSubject:
        """The document as its approval in progress knows it: same requester, same request type."""
        state = await approvals.current_approval(
            self.session, self.organization_id, DOCUMENT_TYPE, document.id
        )
        if state is None:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        return await self._subject(
            document, state.requester_user_id, uploader, state.request_type_id
        )

    async def _subject(
        self,
        document: Document,
        requester: uuid.UUID,
        uploader: uuid.UUID,
        request_type_id: uuid.UUID | None,
    ) -> ApprovalSubject:
        category = None
        if document.category_id is not None:
            categories = CatalogRepository(self.session, self.organization_id, DocumentCategory)
            category = await categories.get(document.category_id)
        others = [each for each in (uploader, document.owner_user_id) if each != requester]
        return ApprovalSubject(
            entity_type=DOCUMENT_TYPE,
            entity_id=document.id,
            organization_id=self.organization_id,
            requester_user_id=requester,
            reference=document.number,
            prepared_by_user_id=others[0] if others else None,
            facts={
                "confidentiality": await self.repository.effective_level(document),
                "category": category.code if category is not None else None,
            },
            request_type_id=request_type_id,
        )


async def apply_outcome(session: AsyncSession, outcome: ApprovalOutcome) -> None:
    """Moves the document to its approval's outcome, and marks an approved version. `submit`
    moved it into review itself."""
    action = _ACTIONS.get(outcome.outcome)
    if action is None:
        return
    repository = DocumentRepository(session, outcome.organization_id)
    document = await repository.document(outcome.entity_id, lock=True)
    if document is None:
        msg = "An approval outlived its document"
        raise LookupError(msg)
    document.status = DOCUMENT.target(action, document.status)
    if outcome.outcome is Outcome.APPROVED:
        (await repository.current_version(document)).approved_at = datetime.now(UTC)


APPROVABLE_DOCUMENT: Final = ApprovableType(
    DOCUMENT_TYPE,
    hook=apply_outcome,
    facts=(
        Fact("confidentiality", FactKind.CHOICE, tuple(Confidentiality)),
        Fact("category", FactKind.STRING),
    ),
    link="/documents/{id}",
)
