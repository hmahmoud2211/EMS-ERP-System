"""Archiving and restoring a document, and what it is kept under (D-092)."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.documents import permissions
from app.modules.documents.enums import DOCUMENT
from app.modules.documents.models import Document, RetentionPolicy
from app.modules.documents.repositories.catalogs import CatalogRepository
from app.modules.documents.schemas.documents import RetentionPolicyChoice
from app.modules.documents.services.access import Caller
from app.modules.documents.services.catalogs import chosen
from app.modules.documents.services.desk import DocumentDesk
from app.shared.registries import ModuleRegistry
from app.shared.schemas.base import ActionRequest


class DocumentLifecycle:
    def __init__(self, session: AsyncSession, registry: ModuleRegistry, caller: Caller) -> None:
        self.session = session
        self.desk = DocumentDesk(session, registry, caller)
        self.policies = CatalogRepository(session, caller.organization_id, RetentionPolicy)

    async def archive(self, document_id: uuid.UUID, payload: ActionRequest) -> Document:
        document = await self.desk.to_change(document_id, payload.version, permissions.UPDATE)
        document.status = DOCUMENT.target("archive", document.status)
        return await self._saved(document)

    async def restore(self, document_id: uuid.UUID, payload: ActionRequest) -> Document:
        """To what it was: approved if its current version was, else a draft. A policy whose
        period has ended archives it again at its next run, unless it is changed first."""
        document = await self.desk.to_change(document_id, payload.version, permissions.UPDATE)
        version = await self.desk.repository.current_version(document)
        action = "restore" if version.approved_at is None else "restore_approved"
        document.status = DOCUMENT.target(action, document.status)
        document.retention_applied_at = None
        return await self._saved(document)

    async def set_policy(self, document_id: uuid.UUID, payload: RetentionPolicyChoice) -> Document:
        document = await self.desk.to_change(
            document_id, payload.version, permissions.RETENTION_MANAGE
        )
        policy_id = payload.retention_policy_id
        if policy_id is not None and policy_id != document.retention_policy_id:
            await chosen(self.policies, "retention_policy_id", policy_id)
        document.retention_policy_id = policy_id
        document.retention_applied_at = None
        return await self._saved(document)

    async def _saved(self, document: Document) -> Document:
        await self.session.commit()
        await self.session.refresh(document)
        return document
