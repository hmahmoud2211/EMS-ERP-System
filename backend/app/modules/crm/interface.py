"""Public interface of `crm`, the only part other modules may import (ARCHITECTURE §6.2).

Quotations name a customer, somebody there to address, and the opportunity they are for (D-126):

- `check_customer`: one in use that the caller sees, locked until their transaction ends;
- `check_contact`: somebody who still works at that customer, or nobody;
- `check_opportunity`: an open one of that customer that the caller sees, or none;
- `parties`: how the customers, contacts, and opportunities show on others' records, whoever's;
- `addressee`: a customer as a document is addressed to them (D-127).

Each check refuses with `422`, naming the field.
"""

import uuid
from collections.abc import Iterable
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import FieldErrorCode
from app.core.permissions import Caller
from app.modules.crm.enums import StageOutcome
from app.modules.crm.models import Customer, CustomerContact, Opportunity
from app.modules.crm.schemas.contacts import ContactSummary
from app.modules.crm.schemas.customers import CustomerSummary
from app.modules.crm.schemas.opportunities import OpportunitySummary
from app.modules.crm.services.access import CrmDesk
from app.modules.crm.services.addressees import Addressee, addressee
from app.modules.crm.services.references import check_contact as _check_contact
from app.modules.crm.services.references import chosen_customer, invalid
from app.modules.crm.services.related import Named, Related
from app.shared.registries import ModuleRegistry

__all__ = [
    "Addressee",
    "ContactSummary",
    "CustomerSummary",
    "Named",
    "OpportunitySummary",
    "Parties",
    "addressee",
    "check_contact",
    "check_customer",
    "check_opportunity",
    "parties",
]


async def check_customer(
    session: AsyncSession, registry: ModuleRegistry, caller: Caller, customer_id: uuid.UUID
) -> None:
    await chosen_customer(CrmDesk(session, registry, caller), customer_id)


async def check_contact(
    session: AsyncSession,
    registry: ModuleRegistry,
    caller: Caller,
    customer_id: uuid.UUID,
    contact_id: uuid.UUID | None,
) -> None:
    await _check_contact(CrmDesk(session, registry, caller), customer_id, contact_id)


async def check_opportunity(
    session: AsyncSession,
    registry: ModuleRegistry,
    caller: Caller,
    customer_id: uuid.UUID,
    opportunity_id: uuid.UUID | None,
) -> None:
    if opportunity_id is None:
        return
    opportunity = await CrmDesk(session, registry, caller).opportunities.seen(opportunity_id)
    if opportunity is None or opportunity.customer_id != customer_id:
        raise invalid("opportunity_id")
    if opportunity.outcome != StageOutcome.OPEN:
        raise invalid("opportunity_id", FieldErrorCode.INACTIVE_REFERENCE)


@dataclass(frozen=True)
class Parties:
    customers: Named[CustomerSummary]
    contacts: Named[ContactSummary]
    opportunities: Named[OpportunitySummary]


async def parties(
    session: AsyncSession,
    registry: ModuleRegistry,
    caller: Caller,
    customers: Iterable[uuid.UUID | None],
    *,
    contacts: Iterable[uuid.UUID | None] = (),
    opportunities: Iterable[uuid.UUID | None] = (),
) -> Parties:
    """One query for each kind."""
    related = Related(CrmDesk(session, registry, caller))
    return Parties(
        customers=await related.of(Customer, CustomerSummary, customers),
        contacts=await related.of(CustomerContact, ContactSummary, contacts),
        opportunities=await related.of(Opportunity, OpportunitySummary, opportunities),
    )
