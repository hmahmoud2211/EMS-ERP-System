"""Documents (D-092): creating, changing, and deleting them.

Every document has a number from the `documents.document` sequence. Its number is what approvals
and notifications show, so a confidential title stays with those who may read the document.
"""

import uuid
from datetime import UTC, datetime
from typing import Any, Final

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.documents import permissions
from app.modules.documents.enums import IN_APPROVAL, LOCKED, DocumentStatus
from app.modules.documents.exceptions import DocumentsError, documents_error
from app.modules.documents.models import (
    DOCUMENT_TYPE,
    Document,
    DocumentCategory,
    RetentionPolicy,
)
from app.modules.documents.repositories.catalogs import CatalogRepository
from app.modules.documents.repositories.folders import FolderRepository
from app.modules.documents.schemas.documents import DocumentCreate, DocumentUpdate
from app.modules.documents.services.access import Caller
from app.modules.documents.services.catalogs import chosen
from app.modules.documents.services.desk import DocumentDesk
from app.modules.documents.services.files import add_version
from app.modules.documents.services.retention import remove, retained_until
from app.modules.settings.interface import allocate_number
from app.modules.users.interface import User, active_internal_user_ids
from app.shared.registries import ModuleRegistry
from app.shared.services.membership import Memberships
from app.shared.services.numbering import DocumentType, NumberFormat, ResetPolicy
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import apply

DOCUMENT_NUMBERS: Final = DocumentType(
    DOCUMENT_TYPE, NumberFormat("DOC-{YYYY}-", 5, ResetPolicy.YEARLY)
)


class DocumentService:
    def __init__(self, session: AsyncSession, registry: ModuleRegistry, caller: Caller) -> None:
        self.session = session
        self.desk = DocumentDesk(session, registry, caller)
        self.access = self.desk.access
        self.repository = self.desk.repository
        self.organization_id = caller.organization_id
        self.user_id = caller.principal.user_id
        self.members = Memberships(tuple(registry.membership_queries), registry.placement_provider)
        self.policies = CatalogRepository(session, self.organization_id, RetentionPolicy)

    async def page(self, query: ListQuery) -> Page[Document]:
        return await self.repository.page(await self.access.readable(), query)

    async def create(self, payload: DocumentCreate) -> Document:
        values = payload.model_dump(exclude={"file_id"})
        category = await self._check(values)
        today = datetime.now(UTC).date()
        document = Document(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            number=await allocate_number(
                self.session, DOCUMENT_NUMBERS, self.organization_id, today
            ),
            owner_user_id=self.user_id,
            status=DocumentStatus.DRAFT,
            current_version_no=1,
            retention_policy_id=await self._policy_of(category),
            **values,
        )
        self.repository.add(document)
        await self.session.flush()
        await add_version(self.session, document, payload.file_id, None, self.user_id)
        await self.session.commit()
        await self.session.refresh(document)
        return document

    async def update(self, document_id: uuid.UUID, payload: DocumentUpdate) -> Document:
        document = await self.desk.to_change(document_id, payload.version, permissions.UPDATE)
        if document.status in LOCKED:
            raise documents_error(DocumentsError.NOT_EDITABLE)
        changes = payload.changes()
        category = await self._check(changes)
        if document.retention_policy_id is None:
            document.retention_policy_id = await self._policy_of(category)
        apply(document, changes)
        await self.session.commit()
        await self.session.refresh(document)
        return document

    async def delete(self, document_id: uuid.UUID) -> None:
        """For good, with every version. Not while it is in approval or retained."""
        document = await self.desk.to_change(document_id, None, permissions.DELETE)
        if document.status in IN_APPROVAL:
            raise documents_error(DocumentsError.NOT_EDITABLE)
        until = await retained_until(self.session, document)
        if until is not None and until > datetime.now(UTC):
            detail = field_detail(
                "retained_until", FieldErrorCode.OUT_OF_RANGE, {"until": until.isoformat()}
            )
            raise documents_error(DocumentsError.RETAINED, [detail])
        await remove(self.session, document)
        await self.session.commit()

    async def _policy_of(self, category: DocumentCategory | None) -> uuid.UUID | None:
        """The category's policy, unless it has been switched off."""
        if category is None or category.retention_policy_id is None:
            return None
        policy = await self.policies.get(category.retention_policy_id)
        return policy.id if policy is not None and policy.active else None

    async def _check(self, values: dict[str, Any]) -> DocumentCategory | None:
        """The folder, category, and owner a request names; returns the category."""
        folder_id, owner_id = values.get("folder_id"), values.get("owner_user_id")
        if folder_id is not None:
            levels = await self.access.levels()
            folders = FolderRepository(self.session, self.organization_id, levels)
            if await folders.folder(folder_id) is None:
                raise _invalid("folder_id")
        if owner_id is not None and not await self._may_own(owner_id):
            raise _invalid("owner_user_id")
        if values.get("category_id") is None:
            return None
        categories = CatalogRepository(self.session, self.organization_id, DocumentCategory)
        return await chosen(categories, "category_id", values["category_id"])

    async def _may_own(self, user_id: uuid.UUID) -> bool:
        """An active member whom the caller's `documents.update` covers."""
        if not await active_internal_user_ids(self.session, [user_id]):
            return False
        if not await self.members.members_among(self.session, self.organization_id, [user_id]):
            return False
        covered = await self.access.covers(permissions.UPDATE, User.id)
        statement = select(select(User.id).where(User.id == user_id, covered).exists())
        return bool((await self.session.execute(statement)).scalar_one())


def _invalid(field: str) -> AppError:
    detail = field_detail(field, FieldErrorCode.INVALID_REFERENCE)
    return AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
