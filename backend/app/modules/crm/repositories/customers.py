"""Queries for customers. Repositories never commit (Rule §11)."""

import uuid
from decimal import Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.crm.enums import OPEN_LEADS, StageOutcome
from app.modules.crm.models import Customer, CustomerContact, CustomerRating, Lead, Opportunity
from app.shared.repositories.records import RecordRepository
from app.shared.services.query import normalized


class CustomerRepository(RecordRepository[Customer]):
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        super().__init__(session, Customer, organization_id)

    async def number_of(self, names: list[str], *, but: uuid.UUID | None = None) -> str | None:
        """The number of a customer with one of the names, in either language, as a search would
        match them. `but` is the one that is being renamed."""
        same = [
            normalized(column) == normalized(name)
            for column in (Customer.name_en, Customer.name_ar)
            for name in names
        ]
        statement = (
            select(Customer.number)
            .where(Customer.organization_id == self.organization_id, or_(*same))
            .order_by(Customer.id)
            .limit(1)
        )
        if but is not None:
            statement = statement.where(Customer.id != but)
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def has_open_business(self, customer_id: uuid.UUID) -> bool:
        """Whether somebody still works on a lead or an opportunity of it."""
        leads = RecordRepository(self.session, Lead, self.organization_id)
        opportunities = RecordRepository(self.session, Opportunity, self.organization_id)
        return await leads.any(
            Lead.customer_id == customer_id, Lead.status.in_(OPEN_LEADS)
        ) or await opportunities.any(
            Opportunity.customer_id == customer_id, Opportunity.outcome == StageOutcome.OPEN
        )

    async def primary_contact(self, customer_id: uuid.UUID) -> CustomerContact | None:
        statement = select(CustomerContact).where(
            CustomerContact.organization_id == self.organization_id,
            CustomerContact.customer_id == customer_id,
            CustomerContact.is_primary,
        )
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def satisfaction(self, customer_id: uuid.UUID) -> tuple[Decimal, int] | None:
        """The average of its scores, and how many there are."""
        statement = select(func.avg(CustomerRating.score), func.count()).where(
            CustomerRating.organization_id == self.organization_id,
            CustomerRating.customer_id == customer_id,
        )
        average, count = (await self.session.execute(statement)).one()
        return (average, count) if count else None
