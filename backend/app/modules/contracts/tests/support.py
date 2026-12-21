"""Test support for contracts: the sales office's quotations and tenders, with contracts made
directly (D-130).

A contract made here is as the services would leave it, so a test of one endpoint doesn't depend
on others. Everything is synthetic.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from typing import Any, Final

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.tests.requests import request_type
from app.modules.approvals.tests.support import Person, published_workflow, user_step
from app.modules.contracts.enums import (
    ContractStatus,
    GuaranteeKind,
    GuaranteeStatus,
    VariationStatus,
)
from app.modules.contracts.models import (
    CONTRACT,
    VARIATION,
    Contract,
    ContractGuarantee,
    ContractMilestone,
    ContractVariation,
)
from app.modules.contracts.permissions import PERMISSIONS
from app.modules.crm.tests.support import SalesOffice
from app.modules.documents.tests.support import Library
from app.modules.sales.tests.support import ApprovalWay, Quoting
from app.modules.tenders.tests.support import MODULES as TENDER_MODULES
from app.modules.tenders.tests.support import Tendering
from app.modules.tenders.tests.support import switched_on as tenders_switched_on
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import FeatureFlagDefinition
from tests.support.access import Caller

MODULES: Final = (*TENDER_MODULES, "contracts")
ALL_PERMISSIONS: Final = tuple(definition.code for definition in PERMISSIONS)
CONTRACTS: Final = "/api/v1/contracts"
VARIATIONS: Final = "/api/v1/contract-variations"

_APPROVED: Final = frozenset({"approved", "active", "completed", "terminated"})
_SIGNED: Final = frozenset({"active", "completed", "terminated"})
_ANSWERED: Final = frozenset({VariationStatus.ACCEPTED, VariationStatus.DECLINED})
_VARIATION_APPROVED: Final = frozenset({VariationStatus.APPROVED, *_ANSWERED})


def today() -> date:
    return datetime.now(UTC).date()


def switched_on(registry: ModuleRegistry) -> None:
    """The modules' flags start off until Phase 4 passes its gate."""
    tenders_switched_on(registry)
    flag = FeatureFlagDefinition("module.contracts", default=True)
    registry.feature_flags[flag.key] = flag


@dataclass
class Contracting:
    """The sales office's contracts, with its quotations, tenders, and library."""

    tendering: Tendering

    @property
    def quoting(self) -> Quoting:
        return self.tendering.quoting

    @property
    def office(self) -> SalesOffice:
        return self.tendering.office

    @property
    def session(self) -> AsyncSession:
        return self.tendering.session

    @property
    def library(self) -> Library:
        return self.tendering.library

    async def person(self, **options: Any) -> Person:
        return await self.tendering.person(**options)

    def caller(self, person: Person, *codes: str, **options: Any) -> Caller:
        return self.tendering.caller(person, *codes, **options)

    async def contract(
        self,
        owner: Person,
        status: str = ContractStatus.DRAFT,
        *,
        milestones: tuple[str, ...] = ("400.00", "600.00"),
        **values: Any,
    ) -> uuid.UUID:
        """From a new quotation of the owner's the customer accepted, worth 1000.00 EGP before
        tax and costing 600.00, unless `values` say otherwise: running for a year from today, with
        milestones that come to its value, and the days its status needs."""
        quotation_id = await self.quoting.quotation(owner, "accepted")
        quotation = await self.quoting.reload(quotation_id)
        now = datetime.now(UTC)
        defaults: dict[str, Any] = {
            "number": f"CON-TEST-{uuid.uuid7().hex[-8:].upper()}",
            "title": "Synthetic BMS contract",
            "customer_id": quotation.customer_id,
            "quotation_id": quotation_id,
            "revision_no": 1,
            "currency_code": "EGP",
            "value": Decimal("1000.00"),
            "expected_cost": Decimal("600.00"),
            "starts_on": today(),
            "ends_on": today() + timedelta(days=365),
            "approved_at": now - timedelta(days=2) if status in _APPROVED else None,
            "signed_on": today() - timedelta(days=1) if status in _SIGNED else None,
            "completed_on": today() if status == ContractStatus.COMPLETED else None,
            "warranty_ends_on": today() if status == ContractStatus.COMPLETED else None,
            "terminated_on": today() if status == ContractStatus.TERMINATED else None,
            "termination_reason": "Synthetic" if status == ContractStatus.TERMINATED else None,
        }
        contract = Contract(
            **self.office.ids(),
            owner_user_id=owner.user_id,
            status=status,
            created_by_id=owner.user_id,
            **(defaults | values),
        )
        self.session.add(contract)
        await self.session.flush()
        for position, amount in enumerate(milestones, start=1):
            self.session.add(
                ContractMilestone(
                    **self.office.ids(),
                    contract_id=contract.id,
                    position=position,
                    title=f"Synthetic milestone {position}",
                    amount=Decimal(amount),
                )
            )
        await self.session.commit()
        return contract.id

    async def variation(
        self, contract_id: uuid.UUID, status: str = VariationStatus.DRAFT, **values: Any
    ) -> uuid.UUID:
        """Adding 200.00, costing 120.00, and 30 days, unless `values` say otherwise."""
        number = await self._next_variation_no(contract_id)
        now = datetime.now(UTC)
        defaults: dict[str, Any] = {
            "variation_no": number,
            "title": f"Synthetic variation {number}",
            "amount": Decimal("200.00"),
            "extension_days": 30,
            "cost_estimate": Decimal("120.00"),
            "submitted_at": now if status != VariationStatus.DRAFT else None,
            "approved_at": now - timedelta(days=1) if status in _VARIATION_APPROVED else None,
            "answered_on": today() if status in _ANSWERED else None,
        }
        variation = ContractVariation(
            **self.office.ids(), contract_id=contract_id, status=status, **(defaults | values)
        )
        self.session.add(variation)
        await self.session.commit()
        return variation.id

    async def guarantee(self, contract_id: uuid.UUID, **values: Any) -> uuid.UUID:
        """A performance bond of 100.00 EGP, expiring in six months."""
        defaults: dict[str, Any] = {
            "kind": GuaranteeKind.PERFORMANCE,
            "issuer": "Synthetic Bank",
            "amount": Decimal("100.00"),
            "currency_code": "EGP",
            "expires_on": today() + timedelta(days=180),
        }
        guarantee = ContractGuarantee(
            **self.office.ids(), contract_id=contract_id, **(defaults | values)
        )
        self.session.add(guarantee)
        await self.session.commit()
        return guarantee.id

    async def release(self, guarantee_id: uuid.UUID) -> None:
        guarantee = await self.session.get(ContractGuarantee, guarantee_id)
        assert guarantee is not None
        guarantee.status, guarantee.released_on = GuaranteeStatus.RELEASED, today()
        await self.session.commit()

    async def approved_by(self, *approvers: Person, variations: bool = False) -> ApprovalWay:
        """The organization's request type for contracts, or for variations: one step for each
        of the approvers."""
        entity_type = VARIATION if variations else CONTRACT
        workflow_id = await published_workflow(
            self.session,
            self.office.organization_id,
            [user_step(order, person) for order, person in enumerate(approvers, start=1)],
            entity_type=entity_type,
        )
        kind = await request_type(
            self.session, self.office.organization_id, workflow_id, None, entity_type=entity_type
        )
        await self.session.commit()
        return ApprovalWay(kind.id, workflow_id)

    async def reload(self, contract_id: uuid.UUID) -> Contract:
        return await self._fresh(Contract, contract_id)

    async def reload_variation(self, variation_id: uuid.UUID) -> ContractVariation:
        return await self._fresh(ContractVariation, variation_id)

    async def milestones(self, contract_id: uuid.UUID) -> list[ContractMilestone]:
        statement = (
            select(ContractMilestone)
            .where(ContractMilestone.contract_id == contract_id)
            .order_by(ContractMilestone.position)
            .execution_options(populate_existing=True)
        )
        return list((await self.session.execute(statement)).scalars())

    async def _fresh[T: (Contract, ContractVariation)](
        self, model: type[T], record_id: uuid.UUID
    ) -> T:
        statement = (
            select(model).where(model.id == record_id).execution_options(populate_existing=True)
        )
        return (await self.session.execute(statement)).scalar_one()

    async def _next_variation_no(self, contract_id: uuid.UUID) -> int:
        statement = select(ContractVariation.variation_no).where(
            ContractVariation.contract_id == contract_id
        )
        numbers = list((await self.session.execute(statement)).scalars())
        return max(numbers, default=0) + 1


async def act(
    client: httpx.AsyncClient,
    contracting: Contracting,
    caller: Caller,
    contract_id: uuid.UUID,
    action: str,
    **body: Any,
) -> httpx.Response:
    """An action on the contract, at its current version."""
    version = (await contracting.reload(contract_id)).version
    return await client.post(
        f"{CONTRACTS}/{contract_id}/actions/{action}",
        headers=caller.headers,
        json={"version": version} | body,
    )


async def act_on_variation(
    client: httpx.AsyncClient,
    contracting: Contracting,
    caller: Caller,
    variation_id: uuid.UUID,
    action: str,
    **body: Any,
) -> httpx.Response:
    """An action on the variation, at its current version."""
    variation = await contracting.reload_variation(variation_id)
    headers = caller.headers
    if action == "accept":
        headers = headers | {"Idempotency-Key": str(uuid.uuid7())}
    path = f"{CONTRACTS}/{variation.contract_id}/variations/{variation_id}/actions/{action}"
    return await client.post(path, headers=headers, json={"version": variation.version} | body)
