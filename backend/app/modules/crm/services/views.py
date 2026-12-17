"""Builds the read models of customers, with a fixed number of queries per page."""

import uuid
from collections.abc import Collection, Sequence

from app.modules.crm import permissions
from app.modules.crm.models import Customer, CustomerContact, CustomerRating, CustomerSegment
from app.modules.crm.repositories.customers import CustomerRepository
from app.modules.crm.schemas.catalogs import CrmEntrySummary
from app.modules.crm.schemas.contacts import ContactRead, ContactSummary, RatingRead
from app.modules.crm.schemas.customers import (
    CustomerListItem,
    CustomerRead,
    CustomerSummary,
    Satisfaction,
)
from app.modules.crm.services.access import CrmDesk
from app.modules.crm.services.related import Related
from app.modules.organizations.interface import RecordStatus


class CustomerViews:
    def __init__(self, desk: CrmDesk) -> None:
        self.desk = desk
        self.related = Related(desk)
        self.customers = CustomerRepository(desk.session, desk.organization_id)

    async def list_items(self, customers: Collection[Customer]) -> list[CustomerListItem]:
        segments = await self.related.of(
            CustomerSegment, CrmEntrySummary, (each.segment_id for each in customers)
        )
        owners = await self.related.users(each.owner_user_id for each in customers)
        return [
            CustomerListItem(
                **CustomerSummary.model_validate(customer).model_dump(),
                segment=segments.get(customer.segment_id),
                owner=owners.get(customer.owner_user_id),
                phone=customer.phone,
                city=customer.city,
                country_code=customer.country_code,
                status=RecordStatus(customer.status),
                version=customer.version,
                created_at=customer.created_at,
                updated_at=customer.updated_at,
            )
            for customer in customers
        ]

    async def read(self, customer: Customer) -> CustomerRead:
        [item] = await self.list_items([customer])
        contact = await self.customers.primary_contact(customer.id)
        return CustomerRead(
            **item.model_dump(),
            tax_registration_no=customer.tax_registration_no,
            commercial_registration_no=customer.commercial_registration_no,
            email=customer.email,
            website=customer.website,
            address=customer.address,
            currency_code=customer.currency_code,
            notes=customer.notes,
            primary_contact=ContactRead.model_validate(contact) if contact else None,
            satisfaction=await self._satisfaction(customer.id),
            can_update=await self.desk.customers.may(permissions.UPDATE, customer.id),
            can_delete=await self.desk.customers.may(permissions.DELETE, customer.id),
        )

    async def _satisfaction(self, customer_id: uuid.UUID) -> Satisfaction | None:
        found = await self.customers.satisfaction(customer_id)
        return None if found is None else Satisfaction(average=f"{found[0]:.1f}", count=found[1])

    async def ratings(self, ratings: Sequence[CustomerRating]) -> list[RatingRead]:
        contacts = await self.related.of(
            CustomerContact, ContactSummary, (each.contact_id for each in ratings)
        )
        authors = await self.related.users(each.created_by_id for each in ratings)
        return [
            RatingRead(
                id=rating.id,
                score=rating.score,
                rated_on=rating.rated_on,
                contact=contacts.get(rating.contact_id),
                comment=rating.comment,
                created_by=authors.get(rating.created_by_id),
                created_at=rating.created_at,
            )
            for rating in ratings
        ]
