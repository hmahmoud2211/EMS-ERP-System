"""Every endpoint of the module, with its access rule and a valid request for it (D-057).

The records are one organization's: the librarian's, who calls every endpoint. The documents belong
to a colleague, so a scope decides whether the librarian reaches them: a draft, one in review under
a workflow that can be withdrawn from, and one archived. Another of the colleague's documents is on
a shelf that the librarian looks after (`shelves.py`), which lets them read it, and only it. The
files are the librarian's own upload and the draft's. No endpoint needs storage here:
`test_files_api.py` moves real bytes.
"""

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Final

from app.modules.approvals.interface import submit
from app.modules.approvals.tests.support import Person
from app.modules.documents import permissions
from app.modules.documents.enums import DocumentStatus
from app.modules.documents.models import DOCUMENT_TYPE
from app.modules.documents.tests.shelves import SHELF, Shelves, link
from app.modules.documents.tests.support import DOCUMENTS, Library
from app.shared.registries import ModuleRegistry
from app.shared.services.approvables import ApprovalSubject
from tests.support.api import MEMBER, Endpoint
from tests.support.files import PDF


@dataclass(frozen=True)
class DocumentRecords:
    librarian: Person
    document_id: uuid.UUID
    pending_id: uuid.UUID
    archived_id: uuid.UUID
    folder_id: uuid.UUID
    category_id: uuid.UUID
    policy_id: uuid.UUID
    upload_id: uuid.UUID
    file_id: uuid.UUID
    shelf_id: uuid.UUID
    link_id: uuid.UUID

    def id_of(self, resource: str) -> uuid.UUID:
        value: uuid.UUID = getattr(self, f"{resource}_id")
        return value


def placeholder_records() -> DocumentRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    ids = [uuid.uuid7() for _ in range(10)]
    return DocumentRecords(Person(uuid.uuid7(), uuid.uuid7()), *ids)


async def document_records(
    library: Library, registry: ModuleRegistry, shelves: Shelves
) -> DocumentRecords:
    librarian, owner, approver = [await library.person() for _ in range(3)]
    way = await library.approved_by(approver, cancellable_in_review=True)
    document_id = await library.document(owner)
    pending_id = await library.document(owner, status=DocumentStatus.IN_REVIEW)
    subject = ApprovalSubject(
        entity_type=DOCUMENT_TYPE,
        entity_id=pending_id,
        organization_id=library.organization_id,
        requester_user_id=owner.user_id,
        reference="DOC-TEST-PENDING",
        facts={"confidentiality": "internal", "category": None},
        request_type_id=way.request_type_id,
    )
    await submit(library.session, registry, subject, way.workflow_id)
    file_id = await library.version(document_id, owner)
    upload_id = await library.upload(librarian)
    await library.session.commit()
    shelf_id = shelves.shelf(changers=(librarian,))
    shelved_id = await library.document(owner)
    link_id = await link(library.session, library.organization_id, shelved_id, shelf_id)
    return DocumentRecords(
        librarian,
        document_id,
        pending_id,
        await library.document(owner, status=DocumentStatus.ARCHIVED),
        await library.folder(),
        await library.category(),
        await library.policy(),
        upload_id,
        file_id,
        shelf_id,
        link_id,
    )


type DocumentEndpoint = Endpoint[DocumentRecords]
type Body = Callable[[DocumentRecords], dict[str, Any]]


def _entry(_: DocumentRecords) -> dict[str, Any]:
    return {"code": f"synthetic_{uuid.uuid7().hex[-10:]}", "name_en": "Synthetic entry"}


def _policy(records: DocumentRecords) -> dict[str, Any]:
    return _entry(records) | {"retain_days": 30, "action": "review"}


def _document(records: DocumentRecords) -> dict[str, Any]:
    return {"title": "Synthetic document", "file_id": str(records.upload_id)}


def _link(records: DocumentRecords) -> dict[str, Any]:
    return {
        "document_id": str(records.archived_id),
        "record_type": SHELF,
        "record_id": str(records.shelf_id),
    }


def _version(records: DocumentRecords) -> dict[str, Any]:
    return {"version": 1, "file_id": str(records.upload_id)}


_UNCHANGED: Body = lambda _: {"version": 1}  # noqa: E731
_RENAMED: Body = lambda _: {"version": 1, "name_ar": "تجريبي"}  # noqa: E731
_UPLOAD = {
    "purpose": "documents.version",
    "file_name": "Synthetic.pdf",
    "content_type": PDF,
    "size_bytes": 54,
}

FILES = "/api/v1/files"
FOLDERS = "/api/v1/document-folders"
CATEGORIES = "/api/v1/document-categories"
POLICIES = "/api/v1/retention-policies"
LINKS = "/api/v1/document-links"
DOCUMENT = f"{DOCUMENTS}/{{id}}"
ACTION = f"{DOCUMENT}/actions"
VIEW, CREATE, UPDATE = permissions.VIEW, permissions.CREATE, permissions.UPDATE
SHELVE, RETAIN = permissions.FOLDERS_MANAGE, permissions.RETENTION_MANAGE

ENDPOINTS: Final[list[DocumentEndpoint]] = [
    Endpoint("POST", f"{FILES}/upload-sessions", MEMBER, "file", lambda _: _UPLOAD),
    Endpoint("POST", f"{FILES}/upload-sessions/{{id}}/actions/complete", MEMBER, "upload"),
    Endpoint("GET", f"{FILES}/{{id}}", MEMBER, "file"),
    Endpoint("GET", f"{FILES}/{{id}}/download-url", MEMBER, "file"),
    Endpoint("GET", FOLDERS, VIEW, "folder"),
    Endpoint("POST", FOLDERS, SHELVE, "folder", lambda _: {"name": "Synthetic shelf"}),
    Endpoint("GET", f"{FOLDERS}/{{id}}", VIEW, "folder"),
    Endpoint(
        "PATCH", f"{FOLDERS}/{{id}}", SHELVE, "folder", lambda _: {"version": 1, "name": "Renamed"}
    ),
    Endpoint("DELETE", f"{FOLDERS}/{{id}}", SHELVE, "folder"),
    Endpoint("GET", CATEGORIES, VIEW, "category"),
    Endpoint("POST", CATEGORIES, RETAIN, "category", _entry),
    Endpoint("GET", f"{CATEGORIES}/{{id}}", VIEW, "category"),
    Endpoint("PATCH", f"{CATEGORIES}/{{id}}", RETAIN, "category", _RENAMED),
    Endpoint("GET", POLICIES, RETAIN, "policy"),
    Endpoint("POST", POLICIES, RETAIN, "policy", _policy),
    Endpoint("GET", f"{POLICIES}/{{id}}", RETAIN, "policy"),
    Endpoint("PATCH", f"{POLICIES}/{{id}}", RETAIN, "policy", _RENAMED),
    Endpoint("GET", DOCUMENTS, VIEW, "document"),
    Endpoint("POST", DOCUMENTS, CREATE, "document", _document),
    Endpoint("GET", DOCUMENT, MEMBER, "document"),
    Endpoint("PATCH", DOCUMENT, UPDATE, "document", lambda _: {"version": 1, "title": "Renamed"}),
    Endpoint("DELETE", DOCUMENT, permissions.DELETE, "document"),
    Endpoint("GET", f"{DOCUMENT}/versions", MEMBER, "document"),
    Endpoint("POST", f"{DOCUMENT}/versions", UPDATE, "document", _version),
    Endpoint("GET", f"{DOCUMENT}/downloads", UPDATE, "document"),
    Endpoint("POST", f"{ACTION}/submit", UPDATE, "document", _UNCHANGED),
    Endpoint("POST", f"{ACTION}/withdraw", UPDATE, "pending", _UNCHANGED),
    Endpoint("POST", f"{ACTION}/archive", UPDATE, "document", _UNCHANGED),
    Endpoint("POST", f"{ACTION}/restore", UPDATE, "archived", _UNCHANGED),
    Endpoint(
        "POST",
        f"{ACTION}/set-retention-policy",
        RETAIN,
        "document",
        lambda r: {"version": 1, "retention_policy_id": str(r.policy_id)},
    ),
    Endpoint("GET", LINKS, MEMBER, "shelf", query=f"record_type={SHELF}&record_id={{id}}"),
    Endpoint("POST", LINKS, MEMBER, "link", _link),
    Endpoint("DELETE", f"{LINKS}/{{id}}", MEMBER, "link"),
]
# The documents a narrow grant must reach.
DOCUMENT_RESOURCES: Final = frozenset({"document", "pending", "archived"})
