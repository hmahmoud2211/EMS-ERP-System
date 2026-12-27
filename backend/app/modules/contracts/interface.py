"""Public interface of `contracts`, the only part other modules may import (ARCHITECTURE §6.2).

A project carries out a signed contract (BUSINESS_WORKFLOWS A8, D-135):

- `signed`: an active contract the caller sees, or None;
- `contracts_of`: how contracts show on others' records, whoever's, with their value today;
- `billing_milestones`: what a contract bills and when (D-136). An amendment may take one off;
- `owned_among`: a query condition, the contracts that the accounts of a reach look after.
"""

import uuid
from collections.abc import Collection
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import ColumnElement, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.contracts import permissions
from app.modules.contracts.enums import ContractStatus
from app.modules.contracts.models import Contract, ContractMilestone
from app.modules.contracts.services.access import ContractDesk
from app.shared.registries import ModuleRegistry
from app.shared.repositories.records import RecordRepository
from app.shared.services.scope import Reach

__all__ = [
    "BillingMilestone",
    "ContractTerms",
    "billing_milestones",
    "contracts_of",
    "owned_among",
    "signed",
]


@dataclass(frozen=True)
class ContractTerms:
    """`value` is before tax, with every amendment so far."""

    id: uuid.UUID
    number: str
    title: str
    customer_id: uuid.UUID
    value: Decimal
    currency_code: str
    starts_on: date | None
    ends_on: date | None


async def signed(
    session: AsyncSession, registry: ModuleRegistry, caller: Caller, contract_id: uuid.UUID
) -> ContractTerms | None:
    """None unless the caller's `contracts.view` covers it, and it is signed and still running."""
    desk = ContractDesk(session, registry, caller)
    contract = await desk.contracts.one(
        Contract.id == contract_id,
        Contract.status == ContractStatus.ACTIVE,
        await desk.owned(permissions.VIEW),
    )
    return None if contract is None else _terms(contract)


async def contracts_of(
    session: AsyncSession, organization_id: uuid.UUID, contract_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, ContractTerms]:
    found = await RecordRepository(session, Contract, organization_id).among(contract_ids)
    return {each.id: _terms(each) for each in found.values()}


@dataclass(frozen=True)
class BillingMilestone:
    """`amount` is in the contract's currency, before tax."""

    id: uuid.UUID
    title: str
    due_on: date | None
    amount: Decimal


async def billing_milestones(
    session: AsyncSession, organization_id: uuid.UUID, contract_id: uuid.UUID
) -> list[BillingMilestone]:
    """In the contract's order."""
    found = await RecordRepository(session, ContractMilestone, organization_id).all(
        ContractMilestone.contract_id == contract_id,
        order_by=(ContractMilestone.position, ContractMilestone.id),
    )
    return [BillingMilestone(each.id, each.title, each.due_on, each.amount) for each in found]


def owned_among(organization_id: uuid.UUID, reach: Reach, contract_id: Any) -> ColumnElement[bool]:
    owned = select(Contract.id).where(
        Contract.organization_id == organization_id, reach.among_users(Contract.owner_user_id)
    )
    condition: ColumnElement[bool] = contract_id.in_(owned)
    return condition


def _terms(contract: Contract) -> ContractTerms:
    return ContractTerms(
        id=contract.id,
        number=contract.number,
        title=contract.title,
        customer_id=contract.customer_id,
        value=contract.value,
        currency_code=contract.currency_code,
        starts_on=contract.starts_on,
        ends_on=contract.ends_on,
    )
