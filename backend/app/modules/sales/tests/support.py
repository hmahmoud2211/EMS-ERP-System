"""Test support for quotations: the CRM's sales office, with quotations made directly (D-126).

A quotation made here is as the services would leave it, so a test of one endpoint doesn't depend
on others. Everything is synthetic.
"""

import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any, Final

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.tests.requests import request_type
from app.modules.approvals.tests.support import Person, latest_task, published_workflow, user_step
from app.modules.crm.tests.support import MODULES as CRM_MODULES
from app.modules.crm.tests.support import SalesOffice
from app.modules.crm.tests.support import switched_on as crm_switched_on
from app.modules.sales.enums import LineKind, RevisionStatus
from app.modules.sales.models import (
    QUOTATION,
    Quotation,
    QuotationLine,
    QuotationRevision,
    QuotationSection,
)
from app.modules.sales.permissions import PERMISSIONS
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import FeatureFlagDefinition
from app.shared.services.scope import Reach
from tests.support.access import Caller

MODULES: Final = (*CRM_MODULES, "sales")
ALL_PERMISSIONS: Final = tuple(definition.code for definition in PERMISSIONS)
QUOTATIONS: Final = "/api/v1/quotations"
TASKS: Final = "/api/v1/approval-tasks"
TASKS_ACT: Final = "approvals.tasks.act"

_SUBMITTED: Final = frozenset(RevisionStatus) - {RevisionStatus.DRAFT}
_APPROVED: Final = frozenset({"approved", "sent", "accepted", "declined", "expired", "superseded"})
_SENT: Final = frozenset({"sent", "accepted", "declined", "expired"})
_ANSWERED: Final = frozenset({"accepted", "declined"})


def today() -> date:
    return datetime.now(UTC).date()


def days(count: int) -> date:
    """Today, give or take."""
    return today() + timedelta(days=count)


def switched_on(registry: ModuleRegistry) -> None:
    """The modules' flags start off until Phase 4 passes its gate."""
    crm_switched_on(registry)
    flag = FeatureFlagDefinition("module.sales", default=True)
    registry.feature_flags[flag.key] = flag


def reach_of(*people: Person) -> Reach:
    """What a narrow grant covers: these people's quotations."""
    return Reach(user_ids=frozenset(person.user_id for person in people))


@dataclass(frozen=True)
class ApprovalWay:
    request_type_id: uuid.UUID
    workflow_id: uuid.UUID


@dataclass
class Quoting:
    """The sales office's quotations."""

    office: SalesOffice
    _sequence: int = field(default=0)

    @property
    def session(self) -> AsyncSession:
        return self.office.session

    @property
    def organization_id(self) -> uuid.UUID:
        return self.office.organization_id

    async def person(self, **options: Any) -> Person:
        return await self.office.person(**options)

    def caller(self, person: Person, *codes: str, over: Reach | None = None) -> Caller:
        return self.office.caller(person, *codes, over=over)

    async def quotation(
        self,
        owner: Person,
        status: str = RevisionStatus.DRAFT,
        *,
        costed: bool = True,
        **values: Any,
    ) -> uuid.UUID:
        """Of a new customer of the owner's, unless `values` say whose: one revision in `status`,
        with a section and a line of 2 at 500.00 EGP each, costing 300.00 each where `costed`.
        Its days are those its status needs, and it is valid for a month."""
        self._sequence += 1
        number = f"QUO-TEST-{uuid.uuid7().hex[-6:].upper()}-{self._sequence:03d}"
        title = values.pop("title", f"Synthetic quotation {self._sequence:03d}")
        customer_id = values.pop("customer_id", None) or await self.office.customer(owner)
        opportunity_id = values.pop("opportunity_id", None)
        quotation = Quotation(
            **self.office.ids(),
            number=number,
            customer_id=customer_id,
            opportunity_id=opportunity_id,
            owner_user_id=owner.user_id,
            revision_no=1,
            title=title,
            status=status,
            created_by_id=owner.user_id,
        )
        self.session.add(quotation)
        await self.session.flush()
        revision = QuotationRevision(
            **self.office.ids(),
            quotation_id=quotation.id,
            revision_no=1,
            created_by_id=owner.user_id,
            **(_revision_values(status, title, costed) | values),
        )
        self.session.add(revision)
        await self.session.flush()
        section = QuotationSection(
            **self.office.ids(), revision_id=revision.id, position=1, title="Synthetic section"
        )
        self.session.add(section)
        await self.session.flush()
        self.session.add(
            QuotationLine(
                **self.office.ids(),
                revision_id=revision.id,
                section_id=section.id,
                position=1,
                kind=LineKind.EQUIPMENT,
                description="Synthetic controller",
                unit="pcs",
                quantity=Decimal(2),
                unit_price=Decimal(500),
                unit_cost=Decimal(300) if costed else None,
                amount=Decimal("1000.00"),
                cost_amount=Decimal("600.00") if costed else None,
            )
        )
        await self.session.commit()
        return quotation.id

    async def approved_by(self, *approvers: Person, **workflow: Any) -> ApprovalWay:
        """The organization's request type for quotations: one step for each of the approvers."""
        workflow_id = await published_workflow(
            self.session,
            self.organization_id,
            [user_step(order, person) for order, person in enumerate(approvers, start=1)],
            entity_type=QUOTATION,
            **workflow,
        )
        kind = await request_type(
            self.session, self.organization_id, workflow_id, None, entity_type=QUOTATION
        )
        await self.session.commit()
        return ApprovalWay(kind.id, workflow_id)

    async def reload(self, quotation_id: uuid.UUID) -> Quotation:
        statement = (
            select(Quotation)
            .where(Quotation.id == quotation_id)
            .execution_options(populate_existing=True)
        )
        return (await self.session.execute(statement)).scalar_one()

    async def revisions(self, quotation_id: uuid.UUID) -> list[QuotationRevision]:
        """Oldest first."""
        statement = (
            select(QuotationRevision)
            .where(QuotationRevision.quotation_id == quotation_id)
            .order_by(QuotationRevision.revision_no)
            .execution_options(populate_existing=True)
        )
        return list((await self.session.execute(statement)).scalars())

    async def current(self, quotation_id: uuid.UUID) -> QuotationRevision:
        return (await self.revisions(quotation_id))[-1]

    async def task_of(self, person: Person) -> uuid.UUID:
        """The person's latest approval task."""
        return await latest_task(self.session, person)


def _revision_values(status: str, title: str, costed: bool) -> dict[str, Any]:
    now = datetime.now(UTC)
    return {
        "status": status,
        "title": title,
        "currency_code": "EGP",
        "valid_until": days(30),
        "subtotal": Decimal("1000.00"),
        "discount_total": Decimal(0),
        "tax_total": Decimal(0),
        "total": Decimal("1000.00"),
        "cost_total": Decimal("600.00") if costed else Decimal(0),
        "submitted_at": now if status in _SUBMITTED else None,
        "approved_at": now if status in _APPROVED else None,
        "sent_on": today() if status in _SENT else None,
        "answered_on": today() if status in _ANSWERED else None,
    }


async def act(
    client: httpx.AsyncClient,
    quoting: Quoting,
    caller: Caller,
    quotation_id: uuid.UUID,
    action: str,
    **body: Any,
) -> httpx.Response:
    """An action on the quotation, at its current version."""
    version = (await quoting.reload(quotation_id)).version
    headers = caller.headers
    if action == "accept":
        headers = headers | {"Idempotency-Key": str(uuid.uuid7())}
    return await client.post(
        f"{QUOTATIONS}/{quotation_id}/actions/{action}",
        headers=headers,
        json={"version": version} | body,
    )


async def decide(
    client: httpx.AsyncClient, quoting: Quoting, person: Person, action: str
) -> httpx.Response:
    """The person's latest approval task, decided."""
    caller = quoting.caller(person, TASKS_ACT)
    task_id = await quoting.task_of(person)
    return await client.post(
        f"{TASKS}/{task_id}/actions/{action}",
        headers=caller.headers,
        json={"comment": "Synthetic reason"},
    )
