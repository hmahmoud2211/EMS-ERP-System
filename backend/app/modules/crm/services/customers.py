"""Customers (D-121): adding, changing, and deleting them.

A customer is entered once. One with the tax number of another is refused, whoever manages that
one, and so is one with its name, until the caller says that they are two. The ledger knows each
customer as a partner, which follows its name and status (D-095).
"""

import uuid
from typing import Any, Final

from app.core.error_handlers import field_detail
from app.core.exceptions import FieldErrorCode
from app.modules.crm import permissions
from app.modules.crm.events import CUSTOMER_ASSIGNED
from app.modules.crm.exceptions import CrmError, crm_error
from app.modules.crm.models import CUSTOMER, Customer, CustomerSegment
from app.modules.crm.repositories.customers import CustomerRepository
from app.modules.crm.schemas.customers import CustomerCreate, CustomerUpdate
from app.modules.crm.services.access import CrmDesk
from app.modules.crm.services.assignment import check_new_owner, owner_for, tell_owner
from app.modules.crm.services.documents import refuse_with_documents
from app.modules.crm.services.numbers import CUSTOMER_NUMBERS, next_number
from app.modules.crm.services.references import check_choice
from app.modules.finance.interface import PartnerKind, SourceRef, keep_partner
from app.modules.organizations.interface import RecordStatus
from app.shared.services.currencies import check_currency
from app.shared.services.integrity import delete_unreferenced, guarded_write
from app.shared.services.locks import lock_for_transaction
from app.shared.services.records import apply, change_status, ensure_named, found, merged

NAMES: Final = ("name_en", "name_ar")
CONSTRAINTS: Final = {
    "uq_customers_organization_id_tax_registration_no": "tax_registration_no",
    "fk_customers_country_code_countries": "country_code",
}


class CustomerService:
    def __init__(self, desk: CrmDesk) -> None:
        self.desk = desk
        self.session = desk.session
        self.customers = CustomerRepository(desk.session, desk.organization_id)
        self.organization_id = desk.organization_id

    async def create(self, payload: CustomerCreate) -> Customer:
        customer = await self.add(payload)
        await self.session.commit()
        return found(await self.customers.get(customer.id))

    async def add(self, payload: CustomerCreate) -> Customer:
        """In the caller's transaction."""
        values = payload.model_dump(exclude={"allow_same_name"})
        values["owner_user_id"] = await owner_for(
            self.desk, permissions.CREATE, payload.owner_user_id
        )
        ensure_named(values, *NAMES)
        await self._check_references(values)
        if not payload.allow_same_name:
            await self._check_names([values[name] for name in NAMES])
        customer = Customer(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            number=await next_number(self.session, CUSTOMER_NUMBERS, self.organization_id),
            status=RecordStatus.ACTIVE,
            **values,
        )
        await self._follow_in_ledger(customer)
        async with guarded_write(self.session, CONSTRAINTS):
            self.session.add(customer)
        await tell_owner(self.desk, CUSTOMER_ASSIGNED, customer)
        return customer

    async def update(self, customer_id: uuid.UUID, payload: CustomerUpdate) -> Customer:
        customer = await self.desk.customers.to_change(
            customer_id, permissions.UPDATE, payload.version
        )
        changes = payload.changes()
        changes.pop("allow_same_name", None)
        ensure_named(merged(customer, changes, *NAMES), *NAMES)
        if not payload.allow_same_name:
            renamed = [changes.get(name) for name in NAMES]
            old = {customer.name_en, customer.name_ar}
            await self._check_names([name for name in renamed if name not in old], customer_id)
        handed_over = await check_new_owner(self.desk, permissions.UPDATE, customer, changes)
        await self._check_references(
            {name: value for name, value in changes.items() if value != getattr(customer, name)}
        )
        async with guarded_write(self.session, CONSTRAINTS):
            apply(customer, changes)
            await self._follow_in_ledger(customer)
        if handed_over:
            await tell_owner(self.desk, CUSTOMER_ASSIGNED, customer)
        return await self._committed(customer_id)

    async def set_status(
        self, customer_id: uuid.UUID, status: RecordStatus, version: int
    ) -> Customer:
        customer = await self.desk.customers.to_change(customer_id, permissions.UPDATE)
        blocker = None
        if status is RecordStatus.INACTIVE and await self.customers.has_open_business(customer_id):
            blocker = crm_error(CrmError.OPEN_BUSINESS)
        change_status(customer, status, version, blocker)
        await self._follow_in_ledger(customer)
        return await self._committed(customer_id)

    async def delete(self, customer_id: uuid.UUID) -> None:
        """With its contacts and ratings. `409` once anything else names it, or documents are
        linked to it: deactivate it then.
        The ledger keeps its partner, out of use."""
        customer = await self.desk.customers.to_change(customer_id, permissions.DELETE)
        await refuse_with_documents(self.session, customer, CUSTOMER)
        await self._follow_in_ledger(customer, in_use=False)
        await delete_unreferenced(self.session, customer)
        await self.session.commit()

    async def _check_names(
        self, names: list[str | None], customer_id: uuid.UUID | None = None
    ) -> None:
        """Two people who enter the same customer at once take turns."""
        given = [name for name in names if name is not None]
        if not given:
            return
        await lock_for_transaction(self.session, f"{CUSTOMER}.name", self.organization_id)
        number = await self.customers.number_of(given, but=customer_id)
        if number is not None:
            detail = field_detail("name", FieldErrorCode.NOT_UNIQUE, {"number": number})
            raise crm_error(CrmError.CUSTOMER_EXISTS, [detail])

    async def _check_references(self, values: dict[str, Any]) -> None:
        segment_id = values.get("segment_id")
        await check_choice(
            self.session, self.organization_id, CustomerSegment, "segment_id", segment_id
        )
        await check_currency(self.session, values.get("currency_code"))

    async def _follow_in_ledger(self, customer: Customer, *, in_use: bool = True) -> None:
        customer.finance_partner_id = await keep_partner(
            self.session,
            self.organization_id,
            PartnerKind.CUSTOMER,
            SourceRef(CUSTOMER, customer.id),
            name_en=customer.name_en,
            name_ar=customer.name_ar,
            is_active=in_use and customer.status == RecordStatus.ACTIVE,
        )

    async def _committed(self, customer_id: uuid.UUID) -> Customer:
        await self.session.commit()
        return found(await self.customers.get(customer_id))
