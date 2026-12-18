"""Library documents linked to other modules' records (D-125).

Whoever sees a record sees its documents that they read in the library, and its internal ones.
Linking takes a document that the caller reads in the library, for a record that they may change.
A record they don't see is `404` (`422` where a request names it), and one they see but may not
change is `403`. Unlinking leaves the document where it is, in the library.
"""

import uuid
from typing import Final

from sqlalchemy import ColumnElement, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import Caller
from app.modules.documents.models import DocumentLink
from app.modules.documents.repositories.links import LinkRepository
from app.modules.documents.schemas.links import DocumentLinkCreate
from app.modules.documents.schemas.records import LinkTo
from app.modules.documents.services.desk import DocumentDesk
from app.shared.registries import ModuleRegistry
from app.shared.services.integrity import guarded_write
from app.shared.services.query import ListQuery, Page

UNIQUE: Final = {"uq_document_links_document_id_record_type_record_id": "document_id"}


class DocumentLinks:
    def __init__(self, session: AsyncSession, registry: ModuleRegistry, caller: Caller) -> None:
        self.session = session
        self.desk = DocumentDesk(session, registry, caller)
        self.access = self.desk.access
        self.records = self.access.records
        self.organization_id = caller.organization_id
        self.repository = LinkRepository(session, self.organization_id)

    async def _visible(self) -> ColumnElement[bool]:
        """The documents that a record shows the caller."""
        return or_(await self.access.readable(), self.access.internal())

    async def page(self, record: LinkTo, query: ListQuery) -> Page[DocumentLink]:
        if not await self.records.reads(record.record_type, record.record_id):
            raise AppError(ErrorCode.NOT_FOUND)
        visible = await self._visible()
        return await self.repository.page_of(record, visible, query)

    async def check_record(self, record: LinkTo, prefix: str = "") -> None:
        """The caller may change the record. Locks it, so that it isn't deleted meanwhile."""
        if await self.records.target(record.record_type) is None:
            raise _invalid(f"{prefix}record_type")
        if not await self.records.reads(record.record_type, record.record_id):
            raise _invalid(f"{prefix}record_id")
        if not await self.records.changes(record.record_type, record.record_id):
            raise AppError(ErrorCode.PERMISSION_DENIED)

    async def create(self, payload: DocumentLinkCreate) -> DocumentLink:
        """`409 duplicate_record` if the record has the document already."""
        await self.check_record(payload)
        readable = await self.access.readable()
        if not await self.desk.repository.matches(payload.document_id, readable):
            raise _invalid("document_id")
        async with guarded_write(self.session, UNIQUE):
            link = self.add(payload.document_id, payload)
        await self.session.commit()
        await self.session.refresh(link)
        return link

    def add(self, document_id: uuid.UUID, record: LinkTo) -> DocumentLink:
        """For a record that `check_record` let through."""
        link = DocumentLink(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            document_id=document_id,
            record_type=record.record_type,
            record_id=record.record_id,
        )
        self.repository.add(link)
        return link

    async def delete(self, link_id: uuid.UUID) -> None:
        link = await self.repository.link(link_id)
        if link is None or not await self.records.reads(link.record_type, link.record_id):
            raise AppError(ErrorCode.NOT_FOUND)
        if not await self.desk.repository.matches(link.document_id, await self._visible()):
            raise AppError(ErrorCode.NOT_FOUND)
        if not await self.records.changes(link.record_type, link.record_id):
            raise AppError(ErrorCode.PERMISSION_DENIED)
        await self.session.delete(link)
        await self.session.commit()


def _invalid(field: str) -> AppError:
    detail = field_detail(field, FieldErrorCode.INVALID_REFERENCE)
    return AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
