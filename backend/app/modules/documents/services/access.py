"""Who may read and change which documents (D-092, PERMISSIONS §3).

A caller with `documents.view` reads a document when:

- it is their own; or
- its owner is in the reach of their `documents.view`, and of the permission its level needs:
  `documents.confidential.view`, or `documents.restricted.view`, which covers both levels.

A document in a folder needs the folder's level too, so moving it into a confidential folder, or
raising the folder's level, closes it at once. Whoever is asked to approve a document may read it
while its approval is in progress, whatever its level: the routing chose them.

A folder is seen by whoever holds its level's permission, at any scope. Changing a document needs
`documents.update` (or `documents.delete`) over its owner, besides reading it.
"""

import uuid
from typing import Final, Protocol

from sqlalchemy import ColumnElement, and_, false, or_, select, true
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from app.core.permissions import Grant
from app.core.security import Principal
from app.modules.approvals.interface import reviews
from app.modules.documents import permissions
from app.modules.documents.enums import Confidentiality
from app.modules.documents.models import DOCUMENT_TYPE, Document, DocumentFolder
from app.shared.registries import ModuleRegistry
from app.shared.services.scope import OrgScope

# The permissions that open each level, besides `documents.view`.
OPENED_BY: Final = {
    Confidentiality.CONFIDENTIAL: (permissions.CONFIDENTIAL_VIEW, permissions.RESTRICTED_VIEW),
    Confidentiality.RESTRICTED: (permissions.RESTRICTED_VIEW,),
}


class Caller(Protocol):
    """An `AccessContext` or a `Member`: who is asking, in which organization."""

    @property
    def principal(self) -> Principal: ...

    @property
    def organization_id(self) -> uuid.UUID: ...

    async def grant_for(self, permission: str) -> Grant | None: ...


class DocumentAccess:
    def __init__(self, session: AsyncSession, registry: ModuleRegistry, caller: Caller) -> None:
        self.session = session
        self.caller = caller
        self.organization_id = caller.organization_id
        self.user_id = caller.principal.user_id
        self.placements = registry.placement_provider

    async def covers(
        self, permission: str, user_column: InstrumentedAttribute[uuid.UUID]
    ) -> ColumnElement[bool]:
        """The accounts in the reach of the caller's grant, or none without one."""
        grant = await self.caller.grant_for(permission)
        if grant is None:
            return false()
        reach = OrgScope(self.organization_id, grant.scope, grant.reach).narrow_reach
        if reach is None:
            return true()
        within = [reach.among_users(user_column)]
        if self.placements is not None:
            within.append(user_column.in_(self.placements.user_ids(self.organization_id, reach)))
        return or_(*within)

    async def readable(self) -> ColumnElement[bool]:
        if await self.caller.grant_for(permissions.VIEW) is None:
            return false()
        owner = Document.owner_user_id
        opened = {
            level: or_(*[await self.covers(permission, owner) for permission in needed])
            for level, needed in OPENED_BY.items()
        }

        def open_at(level: InstrumentedAttribute[str]) -> ColumnElement[bool]:
            return or_(
                level == Confidentiality.INTERNAL,
                *[and_(level == name, condition) for name, condition in opened.items()],
            )

        folder_open = (
            select(DocumentFolder.id)
            .where(
                DocumentFolder.organization_id == self.organization_id,
                DocumentFolder.id == Document.folder_id,
                open_at(DocumentFolder.confidentiality),
            )
            .exists()
        )
        return or_(
            owner == self.user_id,
            and_(
                await self.covers(permissions.VIEW, owner),
                open_at(Document.confidentiality),
                or_(Document.folder_id.is_(None), folder_open),
            ),
        )

    async def levels(self) -> frozenset[Confidentiality]:
        """The folder levels the caller sees."""
        held = {Confidentiality.INTERNAL}
        for level, needed in OPENED_BY.items():
            if any([await self.caller.grant_for(permission) for permission in needed]):
                held.add(level)
        return frozenset(held)

    async def reviewing(self, document_id: uuid.UUID) -> bool:
        return await reviews(
            self.session, self.organization_id, self.user_id, DOCUMENT_TYPE, document_id
        )
