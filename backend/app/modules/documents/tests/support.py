"""Test support for documents: a library of one organization's records, made directly (D-092).

Records are as the services would leave them, so a test of one endpoint doesn't depend on others.
Their files are rows without bytes; `test_files_api.py` uses real storage. Everything is synthetic.
"""

import uuid
from dataclasses import dataclass, field
from typing import Any, Final

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.tests.factories import AccessRecords
from app.modules.approvals.tests.requests import request_type
from app.modules.approvals.tests.support import (
    Person,
    Staff,
    latest_task,
    published_workflow,
    user_step,
)
from app.modules.documents.enums import Confidentiality, DocumentStatus, RetentionAction
from app.modules.documents.models import (
    DOCUMENT_TYPE,
    Document,
    DocumentCategory,
    DocumentFolder,
    DocumentLink,
    DocumentVersion,
    RetentionPolicy,
)
from app.modules.documents.services.files import VERSION_FILE
from app.modules.organizations.interface import Department
from app.shared.models.files import StoredFile
from app.shared.services.scope import Reach
from tests.support.access import Caller, GrantTable
from tests.support.files import stored_file

MODULES: Final = (
    *("users", "organizations", "employees", "access", "settings"),
    *("approvals", "notifications", "documents"),
)
DOCUMENTS: Final = "/api/v1/documents"


def reach_of(*people: Person) -> Reach:
    """What a narrow grant covers: these people's records."""
    return Reach(user_ids=frozenset(person.user_id for person in people))


@dataclass(frozen=True)
class ApprovalWay:
    """A request type documents can be submitted under."""

    request_type_id: uuid.UUID
    workflow_id: uuid.UUID


@dataclass
class Library:
    session: AsyncSession
    staff: Staff
    grants: GrantTable
    _sequence: int = field(default=0)

    @property
    def records(self) -> AccessRecords:
        return self.staff.records

    @property
    def organization_id(self) -> uuid.UUID:
        return self.staff.records.organization_id

    async def person(self, **options: Any) -> Person:
        return await self.staff.person(**options)

    def caller(self, person: Person, *codes: str) -> Caller:
        """The person as an API caller, holding the codes over the whole organization."""
        self.grants.grant(person.user_id, self.organization_id, *codes)
        return Caller(person.user_id, self.organization_id)

    def _next(self) -> int:
        self._sequence += 1
        return self._sequence

    async def department_reach(self, department_id: uuid.UUID) -> Reach:
        department = await self.session.get_one(Department, department_id)
        return Reach(department_paths=frozenset({department.path}))

    async def upload(self, person: Person, **values: Any) -> uuid.UUID:
        """An inspected file the person uploaded for a document version, in no record yet."""
        values = {"purpose": VERSION_FILE.code} | values
        return await stored_file(self.session, self.organization_id, person.user_id, **values)

    async def document(
        self, owner: Person, *, file: dict[str, Any] | None = None, **values: Any
    ) -> uuid.UUID:
        """The owner's document at version 1, by default an internal draft. `file` sets columns of
        its file."""
        number = self._next()
        defaults: dict[str, Any] = {
            "number": f"DOC-TEST-{uuid.uuid7().hex[-6:].upper()}-{number:03d}",
            "title": f"Synthetic document {number:03d}",
            "confidentiality": Confidentiality.INTERNAL,
            "status": DocumentStatus.DRAFT,
            "owner_user_id": owner.user_id,
            "tags": [],
        }
        document = Document(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            current_version_no=0,
            **(defaults | values),
        )
        self.session.add(document)
        await self.session.flush()
        await self.version(document.id, owner, file=file)
        await self.session.commit()
        return document.id

    async def version(
        self,
        document_id: uuid.UUID,
        uploader: Person,
        *,
        file: dict[str, Any] | None = None,
        **values: Any,
    ) -> uuid.UUID:
        """Another version, now the current one; returns its file's id."""
        document = await self.session.get_one(Document, document_id)
        attached = {"entity_type": DOCUMENT_TYPE, "entity_id": document_id}
        file_id = await self.upload(uploader, **(attached | (file or {})))
        version_no = document.current_version_no + 1
        self.session.add(
            DocumentVersion(
                id=uuid.uuid7(),
                organization_id=self.organization_id,
                document_id=document_id,
                version_no=version_no,
                file_id=file_id,
                created_by_id=uploader.user_id,
                **values,
            )
        )
        # Not through the mapper, which would count it as a change by somebody.
        await self.session.execute(
            update(Document).where(Document.id == document_id).values(current_version_no=version_no)
        )
        await self.session.flush()
        return file_id

    async def folder(
        self,
        name: str = "Synthetic folder",
        parent_id: uuid.UUID | None = None,
        level: str = Confidentiality.INTERNAL,
    ) -> uuid.UUID:
        folder = DocumentFolder(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            parent_id=parent_id,
            name=name,
            confidentiality=level,
        )
        self.session.add(folder)
        await self.session.commit()
        return folder.id

    async def policy(
        self, action: RetentionAction = RetentionAction.REVIEW, days: int = 365, **values: Any
    ) -> uuid.UUID:
        return await self._catalog(RetentionPolicy, retain_days=days, action=action, **values)

    async def category(self, **values: Any) -> uuid.UUID:
        return await self._catalog(DocumentCategory, **values)

    async def _catalog(
        self, model: type[RetentionPolicy] | type[DocumentCategory], **values: Any
    ) -> uuid.UUID:
        defaults = {"code": f"synthetic_{self._next()}", "name_en": "Synthetic entry"}
        record = model(id=uuid.uuid7(), organization_id=self.organization_id, **(defaults | values))
        self.session.add(record)
        await self.session.commit()
        return record.id

    async def approved_by(self, *approvers: Person, **workflow: Any) -> ApprovalWay:
        """The organization's request type for documents: one step for each of the approvers."""
        workflow_id = await published_workflow(
            self.session,
            self.organization_id,
            [user_step(order, person) for order, person in enumerate(approvers, start=1)],
            entity_type=DOCUMENT_TYPE,
            **workflow,
        )
        kind = await request_type(
            self.session, self.organization_id, workflow_id, None, entity_type=DOCUMENT_TYPE
        )
        way = ApprovalWay(kind.id, workflow_id)
        await self.session.commit()
        return way

    async def reload(self, document_id: uuid.UUID) -> Document:
        statement = (
            select(Document)
            .where(Document.id == document_id)
            .execution_options(populate_existing=True)
        )
        return (await self.session.execute(statement)).scalar_one()

    async def link(
        self, document_id: uuid.UUID, record_type: str, record_id: uuid.UUID
    ) -> uuid.UUID:
        """The document linked to another module's record, as its API would leave it."""
        link = DocumentLink(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            document_id=document_id,
            record_type=record_type,
            record_id=record_id,
        )
        self.session.add(link)
        await self.session.commit()
        return link.id

    async def linked(self, record_type: str) -> list[uuid.UUID]:
        """The records of the type that documents are linked to, the earliest link first."""
        statement = (
            select(DocumentLink.record_id)
            .where(
                DocumentLink.organization_id == self.organization_id,
                DocumentLink.record_type == record_type,
            )
            .order_by(DocumentLink.id)
        )
        return list((await self.session.execute(statement)).scalars())

    async def exists(self, document_id: uuid.UUID) -> bool:
        statement = select(select(Document.id).where(Document.id == document_id).exists())
        return bool((await self.session.execute(statement)).scalar_one())

    async def file(self, file_id: uuid.UUID) -> StoredFile:
        statement = (
            select(StoredFile)
            .where(StoredFile.id == file_id)
            .execution_options(populate_existing=True)
        )
        return (await self.session.execute(statement)).scalar_one()

    async def task_of(self, person: Person) -> uuid.UUID:
        """The person's latest approval task."""
        return await latest_task(self.session, person)
