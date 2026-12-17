"""The people to talk to at a customer, and how satisfied it is (D-121).

They are read with the customer, and changed by whoever may change it. Changes to one customer's
contacts wait for each other on the customer's row, so it has one primary contact at most.
"""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from typing import Final

from sqlalchemy import func, select

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.crm import permissions
from app.modules.crm.exceptions import CrmError, crm_error
from app.modules.crm.models import Customer, CustomerContact, CustomerRating
from app.modules.crm.repositories.customers import CustomerRepository
from app.modules.crm.schemas.contacts import ContactCreate, ContactUpdate, RatingCreate
from app.modules.crm.services.access import CrmDesk
from app.shared.repositories.records import RecordRepository
from app.shared.services.integrity import delete_unreferenced
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import apply, found
from app.shared.services.versioning import ensure_version

# Far more than anybody keeps for one customer: one response carries them all.
MAX_CONTACTS: Final = 100


class ContactService:
    def __init__(self, desk: CrmDesk) -> None:
        self.desk = desk
        self.session = desk.session
        self.organization_id = desk.organization_id
        self.contacts = RecordRepository(desk.session, CustomerContact, desk.organization_id)
        self.ratings = RecordRepository(desk.session, CustomerRating, desk.organization_id)

    async def of(self, customer_id: uuid.UUID) -> Sequence[CustomerContact]:
        """The primary one first, and those who have left last."""
        await self.desk.customers.to_read(customer_id)
        return await self.contacts.all(
            CustomerContact.customer_id == customer_id,
            order_by=(
                CustomerContact.active.desc(),
                CustomerContact.is_primary.desc(),
                CustomerContact.name,
                CustomerContact.id,
            ),
        )

    async def create(self, customer_id: uuid.UUID, payload: ContactCreate) -> CustomerContact:
        customer = await self.desk.customers.to_change(customer_id, permissions.UPDATE)
        contact = await self.add(customer, payload)
        await self.session.commit()
        return found(await self.contacts.get(contact.id))

    async def add(self, customer: Customer, payload: ContactCreate) -> CustomerContact:
        """In the caller's transaction, with the customer locked."""
        of_customer = CustomerContact.customer_id == customer.id
        count = select(func.count()).select_from(self.contacts.scoped(of_customer).subquery())
        if (await self.session.execute(count)).scalar_one() >= MAX_CONTACTS:
            raise crm_error(CrmError.LIST_FULL)
        if payload.is_primary:
            await self._step_down(customer.id)
        contact = CustomerContact(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            customer_id=customer.id,
            **payload.model_dump(),
        )
        self.session.add(contact)
        await self.session.flush()
        return contact

    async def update(
        self, customer_id: uuid.UUID, contact_id: uuid.UUID, payload: ContactUpdate
    ) -> CustomerContact:
        contact = await self._to_change(customer_id, contact_id)
        ensure_version(contact.version, payload.version)
        changes = payload.changes()
        if not changes.get("active", contact.active):
            changes["is_primary"] = False
        if changes.get("is_primary", False) and not contact.is_primary:
            await self._step_down(customer_id)
        apply(contact, changes)
        await self.session.commit()
        return found(await self.contacts.get(contact_id))

    async def delete(self, customer_id: uuid.UUID, contact_id: uuid.UUID) -> None:
        """`409` once anything names them: mark somebody who has left as inactive instead."""
        await delete_unreferenced(self.session, await self._to_change(customer_id, contact_id))
        await self.session.commit()

    async def _to_change(self, customer_id: uuid.UUID, contact_id: uuid.UUID) -> CustomerContact:
        await self.desk.customers.to_change(customer_id, permissions.UPDATE)
        return found(await self._contact(customer_id, contact_id))

    async def _contact(
        self, customer_id: uuid.UUID, contact_id: uuid.UUID
    ) -> CustomerContact | None:
        of_customer = CustomerContact.customer_id == customer_id
        return await self.contacts.one(CustomerContact.id == contact_id, of_customer)

    async def _step_down(self, customer_id: uuid.UUID) -> None:
        """Before another is the primary contact: the database allows one at a time."""
        primary = await CustomerRepository(self.session, self.organization_id).primary_contact(
            customer_id
        )
        if primary is not None:
            primary.is_primary = False
            await self.session.flush()

    async def ratings_of(self, customer_id: uuid.UUID, query: ListQuery) -> Page[CustomerRating]:
        await self.desk.customers.to_read(customer_id)
        of_customer = CustomerRating.customer_id == customer_id
        return await paginate(self.session, self.ratings.scoped(of_customer), query)

    async def rate(self, customer_id: uuid.UUID, payload: RatingCreate) -> CustomerRating:
        await self.desk.customers.to_change(customer_id, permissions.UPDATE)
        # Today, wherever the customer is.
        if payload.rated_on > (datetime.now(UTC) + timedelta(days=1)).date():
            raise _invalid("rated_on", FieldErrorCode.OUT_OF_RANGE)
        if payload.contact_id is not None and not await self._contact(
            customer_id, payload.contact_id
        ):
            raise _invalid("contact_id", FieldErrorCode.INVALID_REFERENCE)
        rating = CustomerRating(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            customer_id=customer_id,
            **payload.model_dump(),
        )
        self.session.add(rating)
        await self.session.commit()
        await self.session.refresh(rating)
        return rating

    async def remove_rating(self, customer_id: uuid.UUID, rating_id: uuid.UUID) -> None:
        """One entered by mistake."""
        await self.desk.customers.to_change(customer_id, permissions.UPDATE)
        of_customer = CustomerRating.customer_id == customer_id
        rating = found(await self.ratings.one(CustomerRating.id == rating_id, of_customer))
        await self.session.delete(rating)
        await self.session.commit()


def _invalid(field: str, code: FieldErrorCode) -> AppError:
    return AppError(ErrorCode.VALIDATION_ERROR, details=[field_detail(field, code)])
