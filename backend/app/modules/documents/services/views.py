"""Builds the read models of documents, with a fixed number of queries per page."""

import uuid
from collections.abc import Collection

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.approvals.interface import RecordApproval, current_approval
from app.modules.documents import permissions
from app.modules.documents.enums import Confidentiality, DocumentStatus
from app.modules.documents.models import (
    DOCUMENT_TYPE,
    Document,
    DocumentCategory,
    DocumentLink,
    DocumentVersion,
    RetentionPolicy,
)
from app.modules.documents.repositories.catalogs import CatalogRepository
from app.modules.documents.repositories.folders import FolderRepository
from app.modules.documents.schemas.catalogs import CatalogSummary, RetentionPolicySummary
from app.modules.documents.schemas.documents import (
    DocumentDownloadRead,
    DocumentListItem,
    DocumentRead,
    VersionRead,
)
from app.modules.documents.schemas.folders import FolderSummary
from app.modules.documents.schemas.links import DocumentLinkRead
from app.modules.documents.services.desk import DocumentDesk
from app.modules.documents.services.retention import retained_until
from app.modules.users.interface import user_summaries
from app.shared.models.files import FileDownload, StoredFile
from app.shared.registries import ModuleRegistry
from app.shared.schemas.files import FileRead
from app.shared.services.files.attachments import files_by_id


class DocumentViews:
    def __init__(self, session: AsyncSession, registry: ModuleRegistry, caller: Caller) -> None:
        self.session = session
        self.organization_id = caller.organization_id
        self.desk = DocumentDesk(session, registry, caller)
        self.repository = self.desk.repository

    async def _files(self, file_ids: Collection[uuid.UUID]) -> dict[uuid.UUID, StoredFile]:
        return await files_by_id(self.session, self.organization_id, file_ids)

    async def list_items(self, documents: Collection[Document]) -> list[DocumentListItem]:
        versions = await self.repository.current_versions(documents)
        files = await self._files([each.file_id for each in versions.values()])
        owners = await user_summaries(self.session, {each.owner_user_id for each in documents})
        catalog = CatalogRepository(self.session, self.organization_id, DocumentCategory)
        categories = await catalog.by_id(
            {each.category_id for each in documents if each.category_id is not None}
        )
        items = []
        for document in documents:
            category = categories.get(document.category_id) if document.category_id else None
            items.append(
                DocumentListItem(
                    id=document.id,
                    number=document.number,
                    title=document.title,
                    folder_id=document.folder_id,
                    category=CatalogSummary.model_validate(category) if category else None,
                    confidentiality=Confidentiality(document.confidentiality),
                    status=DocumentStatus(document.status),
                    tags=document.tags,
                    expires_on=document.expires_on,
                    owner=owners.get(document.owner_user_id),
                    current_version_no=document.current_version_no,
                    file=FileRead.model_validate(files[versions[document.id].file_id]),
                    version=document.version,
                    created_at=document.created_at,
                    updated_at=document.updated_at,
                )
            )
        return items

    async def links(self, links: Collection[DocumentLink]) -> list[DocumentLinkRead]:
        documents = await self.repository.by_id({each.document_id for each in links})
        items = {each.id: each for each in await self.list_items(list(documents.values()))}
        linkers = {each.created_by_id for each in links if each.created_by_id is not None}
        users = await user_summaries(self.session, linkers)
        return [
            DocumentLinkRead(
                id=link.id,
                record_type=link.record_type,
                record_id=link.record_id,
                document=items[link.document_id],
                created_by=users.get(link.created_by_id) if link.created_by_id else None,
                created_at=link.created_at,
            )
            for link in links
        ]

    async def read(self, document: Document) -> DocumentRead:
        [item] = await self.list_items([document])
        approval = await current_approval(
            self.session, self.organization_id, DOCUMENT_TYPE, document.id
        )
        return DocumentRead(
            **item.model_dump(),
            description=document.description,
            remind_days_before=document.remind_days_before,
            folder=await self._folder(document.folder_id),
            effective_confidentiality=await self.repository.effective_level(document),
            retention_policy=await self._policy(document.retention_policy_id),
            retained_until=await retained_until(self.session, document),
            approval=RecordApproval.model_validate(approval) if approval else None,
            can_update=await self.desk.allows(document.id, permissions.UPDATE),
            can_delete=await self.desk.allows(document.id, permissions.DELETE),
        )

    async def _folder(self, folder_id: uuid.UUID | None) -> FolderSummary | None:
        """Null also where the caller doesn't see the folder, such as the owner of a document in
        a confidential one."""
        if folder_id is None:
            return None
        levels = await self.desk.access.levels()
        folders = FolderRepository(self.session, self.organization_id, levels)
        folder = await folders.folder(folder_id)
        return FolderSummary.model_validate(folder) if folder is not None else None

    async def _policy(self, policy_id: uuid.UUID | None) -> RetentionPolicySummary | None:
        if policy_id is None:
            return None
        policies = CatalogRepository(self.session, self.organization_id, RetentionPolicy)
        policy = await policies.get(policy_id)
        return RetentionPolicySummary.model_validate(policy) if policy is not None else None

    async def versions(self, versions: Collection[DocumentVersion]) -> list[VersionRead]:
        files = await self._files([each.file_id for each in versions])
        uploaders = {each.created_by_id for each in versions if each.created_by_id is not None}
        users = await user_summaries(self.session, uploaders)
        return [
            VersionRead(
                version_no=version.version_no,
                file=FileRead.model_validate(files[version.file_id]),
                change_note=version.change_note,
                approved_at=version.approved_at,
                created_by=users.get(version.created_by_id) if version.created_by_id else None,
                created_at=version.created_at,
            )
            for version in versions
        ]

    async def downloads(
        self, document_id: uuid.UUID, downloads: Collection[FileDownload]
    ) -> list[DocumentDownloadRead]:
        versions = {each.file_id: each for each in await self.repository.versions(document_id)}
        files = await self._files({each.file_id for each in downloads})
        users = await user_summaries(self.session, {each.user_id for each in downloads})
        return [
            DocumentDownloadRead(
                id=each.id,
                version_no=versions[each.file_id].version_no,
                file_name=files[each.file_id].file_name,
                user=users.get(each.user_id),
                occurred_at=each.occurred_at,
            )
            for each in downloads
        ]
