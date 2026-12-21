"""Test support for tenders: the sales office, with tenders made directly (D-129).

A tender made here is as the services would leave it, so a test of one endpoint doesn't depend on
others. Everything is synthetic.
"""

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any, Final

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.tests.support import Person
from app.modules.crm.tests.support import SalesOffice
from app.modules.documents.models import DocumentLink
from app.modules.documents.tests.support import Library
from app.modules.sales.tests.support import MODULES as SALES_MODULES
from app.modules.sales.tests.support import Quoting
from app.modules.sales.tests.support import switched_on as sales_switched_on
from app.modules.tenders.enums import CLOSED, HANDED_IN, DeadlineKind, TenderKind, TenderStatus
from app.modules.tenders.models import TENDER, Tender, TenderDeadline
from app.modules.tenders.permissions import PERMISSIONS
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import FeatureFlagDefinition
from tests.support.access import Caller

MODULES: Final = (*SALES_MODULES, "tenders")
ALL_PERMISSIONS: Final = tuple(definition.code for definition in PERMISSIONS)
TENDERS: Final = "/api/v1/tenders"
DEADLINES: Final = "/api/v1/tender-deadlines"
LINKS: Final = "/api/v1/document-links"


def soon(days: int = 14) -> datetime:
    return datetime.now(UTC).replace(microsecond=0) + timedelta(days=days)


def switched_on(registry: ModuleRegistry) -> None:
    """The modules' flags start off until Phase 4 passes its gate."""
    sales_switched_on(registry)
    flag = FeatureFlagDefinition("module.tenders", default=True)
    registry.feature_flags[flag.key] = flag


@dataclass
class Tendering:
    """The sales office's tenders, with its quotations and library."""

    quoting: Quoting
    _sequence: int = field(default=0)

    @property
    def office(self) -> SalesOffice:
        return self.quoting.office

    @property
    def session(self) -> AsyncSession:
        return self.quoting.session

    @property
    def library(self) -> Library:
        return Library(self.office.session, self.office.staff, self.office.grants)

    async def person(self, **options: Any) -> Person:
        return await self.quoting.person(**options)

    def caller(self, person: Person, *codes: str, **options: Any) -> Caller:
        return self.quoting.caller(person, *codes, **options)

    async def tender(
        self, owner: Person, status: str = TenderStatus.OPEN, **values: Any
    ) -> uuid.UUID:
        """Of a new customer of the owner's, unless `values` say whose: an RFQ due in two weeks,
        that asks for a commercial offer only, with the days and value its status needs."""
        self._sequence += 1
        due_at = values.pop("submission_due_at", soon())
        remind = values.pop("submission_remind_minutes_before", None)
        now = datetime.now(UTC)
        asked_handed_in = values.pop("handed_in", False)
        handed_in = status in HANDED_IN or asked_handed_in
        defaults: dict[str, Any] = {
            "number": f"TND-TEST-{uuid.uuid7().hex[-6:].upper()}-{self._sequence:03d}",
            "kind": TenderKind.RFQ,
            "title": f"Synthetic tender {self._sequence:03d}",
            "currency_code": "EGP",
            "needs_technical_offer": False,
            "needs_commercial_offer": True,
            "submitted_at": min(now, due_at) - timedelta(hours=1) if handed_in else None,
            "outcome_on": now.date() if status in CLOSED else None,
            "awarded_value": Decimal("900.00") if status == TenderStatus.AWARDED else None,
        }
        customer_id = values.pop("customer_id", None) or await self.office.customer(owner)
        tender = Tender(
            **self.office.ids(),
            customer_id=customer_id,
            owner_user_id=owner.user_id,
            submission_due_at=due_at,
            status=status,
            created_by_id=owner.user_id,
            **(defaults | values),
        )
        self.session.add(tender)
        await self.session.flush()
        self.session.add(
            TenderDeadline(
                **self.office.ids(),
                tender_id=tender.id,
                kind=DeadlineKind.SUBMISSION,
                due_at=due_at,
                remind_minutes_before=remind,
            )
        )
        await self.session.commit()
        return tender.id

    async def deadline(self, tender_id: uuid.UUID, **values: Any) -> uuid.UUID:
        defaults: dict[str, Any] = {"kind": DeadlineKind.SITE_VISIT, "due_at": soon(7)}
        deadline = TenderDeadline(**self.office.ids(), tender_id=tender_id, **(defaults | values))
        self.session.add(deadline)
        await self.session.commit()
        return deadline.id

    async def link(self, tender_id: uuid.UUID, owner: Person) -> uuid.UUID:
        """A document of the library, linked to the tender."""
        document_id = await self.library.document(owner, title="Synthetic technical offer")
        link = DocumentLink(
            **self.office.ids(), document_id=document_id, record_type=TENDER, record_id=tender_id
        )
        self.session.add(link)
        await self.session.commit()
        return link.id

    async def reload(self, tender_id: uuid.UUID) -> Tender:
        statement = (
            select(Tender).where(Tender.id == tender_id).execution_options(populate_existing=True)
        )
        return (await self.session.execute(statement)).scalar_one()

    async def deadlines(self, tender_id: uuid.UUID) -> list[TenderDeadline]:
        """The soonest first."""
        statement = (
            select(TenderDeadline)
            .where(TenderDeadline.tender_id == tender_id)
            .order_by(TenderDeadline.due_at)
            .execution_options(populate_existing=True)
        )
        return list((await self.session.execute(statement)).scalars())
