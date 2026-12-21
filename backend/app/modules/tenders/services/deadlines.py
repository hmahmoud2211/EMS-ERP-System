"""A tender's deadlines (D-129). They change while the tender is pending: a bid opening is often
set once it was handed in. The submission deadline moves with the tender's `submission_due_at`,
only while it is open, and is never deleted. Each change moves the tender's version on.
"""

import uuid
from typing import Any

from sqlalchemy import and_, select

from app.core.exceptions import FieldErrorCode
from app.modules.tenders import permissions
from app.modules.tenders.enums import PENDING, DeadlineKind
from app.modules.tenders.exceptions import TenderError, tender_error
from app.modules.tenders.models import Tender, TenderDeadline
from app.modules.tenders.schemas.deadlines import DeadlineCreate, DeadlineUpdate
from app.modules.tenders.services.access import TenderDesk
from app.modules.tenders.services.checks import check_open, invalid, touch
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import apply, found, merged
from app.shared.services.versioning import ensure_version


class DeadlineService:
    def __init__(self, desk: TenderDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def page(self, query: ListQuery) -> Page[TenderDeadline]:
        """Every tender's that the caller sees."""
        statement = (
            select(TenderDeadline)
            .join(
                Tender,
                and_(
                    Tender.organization_id == TenderDeadline.organization_id,
                    Tender.id == TenderDeadline.tender_id,
                ),
            )
            .where(
                TenderDeadline.organization_id == self.desk.organization_id,
                await self.desk.owned(permissions.VIEW),
            )
        )
        return await paginate(self.session, statement, query)

    async def create(self, tender_id: uuid.UUID, payload: DeadlineCreate) -> TenderDeadline:
        tender = await self._pending(tender_id)
        if payload.kind == DeadlineKind.SUBMISSION:
            raise invalid("kind", FieldErrorCode.INVALID_CHOICE)
        _check_title(payload.model_dump())
        deadline = TenderDeadline(
            id=uuid.uuid7(),
            organization_id=self.desk.organization_id,
            tender_id=tender.id,
            **payload.model_dump(),
        )
        self.session.add(deadline)
        touch(tender)
        return await self._committed(deadline)

    async def update(
        self, tender_id: uuid.UUID, deadline_id: uuid.UUID, payload: DeadlineUpdate
    ) -> TenderDeadline:
        tender = await self._pending(tender_id)
        deadline = await self._of(tender, deadline_id)
        ensure_version(deadline.version, payload.version)
        changes = payload.changes()
        submission = deadline.kind == DeadlineKind.SUBMISSION
        if (changes.get("kind", deadline.kind) == DeadlineKind.SUBMISSION) != submission:
            raise invalid("kind", FieldErrorCode.INVALID_CHOICE)
        _check_title(merged(deadline, changes, "kind", "title"))
        if submission and changes.get("due_at", deadline.due_at) != deadline.due_at:
            check_open(tender)
            tender.submission_due_at = changes["due_at"]
        apply(deadline, changes)
        touch(tender)
        return await self._committed(deadline)

    async def delete(self, tender_id: uuid.UUID, deadline_id: uuid.UUID) -> None:
        tender = await self._pending(tender_id)
        deadline = await self._of(tender, deadline_id)
        if deadline.kind == DeadlineKind.SUBMISSION:
            raise tender_error(TenderError.DEADLINE_REQUIRED)
        await self.session.delete(deadline)
        touch(tender)
        await self.session.commit()

    async def _pending(self, tender_id: uuid.UUID) -> Tender:
        tender = await self.desk.to_change(tender_id, permissions.UPDATE)
        if tender.status not in PENDING:
            raise tender_error(TenderError.TENDER_CLOSED)
        return tender

    async def _of(self, tender: Tender, deadline_id: uuid.UUID) -> TenderDeadline:
        return found(
            await self.desk.deadlines.one(
                TenderDeadline.id == deadline_id, TenderDeadline.tender_id == tender.id, lock=True
            )
        )

    async def _committed(self, deadline: TenderDeadline) -> TenderDeadline:
        await self.session.commit()
        await self.session.refresh(deadline)
        return deadline


def _check_title(values: dict[str, Any]) -> None:
    """The kind names it, but for `other`."""
    if values["kind"] == DeadlineKind.OTHER and values.get("title") is None:
        raise invalid("title", FieldErrorCode.REQUIRED)
