"""The CRM in global search (D-094): what the caller's own lists would show."""

from collections.abc import Callable, Sequence
from typing import Any, Final

from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.crm.models import CUSTOMER, LEAD, OPPORTUNITY, Customer, Lead, Opportunity
from app.modules.crm.permissions import VIEW
from app.modules.crm.services.access import CrmDesk, OwnedRecords
from app.shared.registries import ModuleRegistry
from app.shared.services.search import Found, SearchSource


def _source(
    entity_type: str,
    link: str,
    model: type[Customer] | type[Lead] | type[Opportunity],
    records_of: Callable[[CrmDesk], OwnedRecords[Any]],
    describe: Callable[[Any], Found],
) -> SearchSource[Any]:
    async def visible(
        session: AsyncSession, registry: ModuleRegistry, caller: Caller
    ) -> Select[Any] | None:
        if await caller.grant_for(VIEW) is None:
            return None
        records = records_of(CrmDesk(session, registry, caller))
        return records.repository.scoped(await records.visible())

    async def describe_all(_: AsyncSession, found: Sequence[Any]) -> list[Found]:
        return [describe(record) for record in found]

    return SearchSource(entity_type, link, model.id, model.search_text, visible, describe_all)


def _customer(customer: Customer) -> Found:
    return Found(customer.name_en, customer.name_ar, customer.number, customer.number)


def _lead(lead: Lead) -> Found:
    who = lead.company_name or lead.contact_name
    detail = f"{lead.number} · {who}" if who else lead.number
    return Found.plain(lead.subject, detail)


def _opportunity(opportunity: Opportunity) -> Found:
    return Found.plain(opportunity.title, opportunity.number)


SOURCES: Final = (
    _source(CUSTOMER, "/crm/customers/{id}", Customer, lambda desk: desk.customers, _customer),
    _source(LEAD, "/crm/leads/{id}", Lead, lambda desk: desk.leads, _lead),
    _source(
        OPPORTUNITY,
        "/crm/opportunities/{id}",
        Opportunity,
        lambda desk: desk.opportunities,
        _opportunity,
    ),
)
