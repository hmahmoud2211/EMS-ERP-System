"""What the module's jobs tell whom (D-091, D-092): the document's owner, or, once the owner has
left the organization or their account is closed, whoever manages retention there.

The texts name the document by its number, never by its title. A notice that is out of date by the
time it is dispatched, such as of a document renewed meanwhile, tells nobody.
"""

import uuid
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.interface import permission_holders
from app.modules.documents.enums import DocumentStatus, RetentionAction
from app.modules.documents.events import (
    EXPIRING,
    RETENTION_ENDED,
    DocumentExpiring,
    RetentionEnded,
)
from app.modules.documents.models import DOCUMENT_TYPE, Document
from app.modules.documents.permissions import RETENTION_MANAGE
from app.modules.documents.repositories.documents import DocumentRepository
from app.modules.documents.services.retention import NOTICE
from app.modules.users.interface import active_internal_user_ids
from app.shared.registries import ModuleRegistry
from app.shared.services.membership import Memberships
from app.shared.services.notification_types import (
    Describe,
    NotificationMessage,
    NotificationType,
    Priority,
)
from app.shared.services.outbox import Event

LINK: Final = "/documents/{id}"
_NAMES: Final = {
    RetentionAction.REVIEW: "documents.retention_review",
    RetentionAction.ARCHIVE: "documents.retention_archived",
    RetentionAction.DELETE: "documents.retention_deletion",
}


class Notices:
    def __init__(self, registry: ModuleRegistry) -> None:
        # Read at dispatch: modules installed later add their own membership queries.
        self.registry = registry

    async def _recipients(self, session: AsyncSession, document: Document) -> frozenset[uuid.UUID]:
        owner, organization_id = document.owner_user_id, document.organization_id
        members = Memberships(tuple(self.registry.membership_queries))
        active = await active_internal_user_ids(session, [owner])
        if active and await members.members_among(session, organization_id, active):
            return frozenset(active)
        return frozenset(await permission_holders(session, organization_id, RETENTION_MANAGE))

    async def _message(
        self, session: AsyncSession, document: Document, **params: str
    ) -> NotificationMessage:
        return NotificationMessage(
            recipient_user_ids=await self._recipients(session, document),
            entity_type=DOCUMENT_TYPE,
            entity_id=document.id,
            params={"number": document.number, **params},
        )

    async def expiring(
        self, session: AsyncSession, event: Event[DocumentExpiring]
    ) -> NotificationMessage | None:
        document = await _document(session, event)
        expires_on = event.payload.expires_on
        if document is None or document.expires_on != expires_on:
            return None
        if document.status == DocumentStatus.ARCHIVED:
            return None
        return await self._message(session, document, date=expires_on.isoformat())

    def ended(self, action: RetentionAction) -> Describe[RetentionEnded]:
        async def describe(
            session: AsyncSession, event: Event[RetentionEnded]
        ) -> NotificationMessage | None:
            if event.payload.action is not action:
                return None
            document = await _document(session, event)
            if document is None or document.retention_applied_at is None:
                return None
            if action is not RetentionAction.DELETE:
                return await self._message(session, document)
            deleted_on = (document.retention_applied_at + NOTICE).date()
            return await self._message(session, document, date=deleted_on.isoformat())

        return describe


async def _document(
    session: AsyncSession, event: Event[DocumentExpiring] | Event[RetentionEnded]
) -> Document | None:
    if event.organization_id is None:
        return None
    repository = DocumentRepository(session, event.organization_id)
    return await repository.document(event.payload.document_id)


def notification_types(registry: ModuleRegistry) -> tuple[NotificationType[Any], ...]:
    notices = Notices(registry)
    return (
        NotificationType("documents.expiring", EXPIRING, notices.expiring, link=LINK),
        *(
            NotificationType(
                code,
                RETENTION_ENDED,
                notices.ended(action),
                link=LINK,
                priority=(Priority.HIGH if action is RetentionAction.DELETE else Priority.NORMAL),
            )
            for action, code in _NAMES.items()
        ),
    )
