"""A lead that is worth pursuing becomes a customer with an opportunity (BUSINESS_WORKFLOWS, A1;
D-122): all of it in one transaction, and once.
"""

import uuid

from sqlalchemy import select, update

from app.modules.crm import permissions
from app.modules.crm.enums import LEAD_LIFECYCLE, CustomerKind
from app.modules.crm.models import CrmActivity, Customer, CustomerContact, Lead
from app.modules.crm.repositories.customers import CustomerRepository
from app.modules.crm.schemas.contacts import ContactCreate
from app.modules.crm.schemas.customers import CustomerCreate
from app.modules.crm.schemas.leads import LeadQualify
from app.modules.crm.schemas.opportunities import OpportunityCreate
from app.modules.crm.services.access import CrmDesk
from app.modules.crm.services.contacts import ContactService
from app.modules.crm.services.customers import CustomerService
from app.modules.crm.services.opportunities import OpportunityService
from app.modules.crm.services.references import chosen_customer, invalid
from app.shared.services.query import normalized


class Qualification:
    """Whoever may add records for the one who follows the lead up may qualify it."""

    def __init__(self, desk: CrmDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def qualify(self, lead_id: uuid.UUID, payload: LeadQualify) -> Lead:
        lead = await self.desk.leads.to_change(lead_id, permissions.CREATE, payload.version)
        target = LEAD_LIFECYCLE.target("qualify", lead.status)
        known_as = payload.customer_id or lead.customer_id
        if known_as is None:
            customer = await self._new_customer(lead, allow_same_name=payload.allow_same_name)
            contact_id = await self._new_contact(lead, customer)
        else:
            customer = await chosen_customer(self.desk, known_as)
            contact_id = await self._contact_at(lead, customer)
        opportunity = await OpportunityService(self.desk).add(
            OpportunityCreate(
                title=payload.title or lead.subject,
                customer_id=customer.id,
                contact_id=contact_id,
                stage_id=payload.stage_id,
                owner_user_id=lead.owner_user_id,
                expected_close_on=payload.expected_close_on,
                description=lead.notes,
            ),
            customer,
            lead,
        )
        lead.status = target
        lead.customer_id = customer.id
        await self.session.flush()
        await self._hand_over(lead, customer.id, opportunity.id)
        await self.session.commit()
        return await self.desk.leads.to_read(lead_id)

    async def _new_customer(self, lead: Lead, *, allow_same_name: bool) -> Customer:
        name = lead.company_name or lead.contact_name
        if name is None:
            raise invalid("customer_id")
        person = lead.company_name is None
        return await CustomerService(self.desk).add(
            CustomerCreate(
                kind=CustomerKind.INDIVIDUAL if person else CustomerKind.COMPANY,
                name_en=None if _is_arabic(name) else name,
                name_ar=name if _is_arabic(name) else None,
                owner_user_id=lead.owner_user_id,
                # A company's are its contact's.
                email=lead.email if person else None,
                phone=lead.phone if person else None,
                city=lead.city,
                allow_same_name=allow_same_name,
            )
        )

    async def _new_contact(self, lead: Lead, customer: Customer) -> uuid.UUID | None:
        if lead.contact_name is None or customer.kind == CustomerKind.INDIVIDUAL:
            return None
        return await self._add_contact(lead, customer, is_primary=True)

    async def _contact_at(self, lead: Lead, customer: Customer) -> uuid.UUID | None:
        """Of a customer that is kept already: the contact of the lead's name, or a new one if the
        caller may change the customer. Otherwise the lead alone names them."""
        if lead.contact_name is None:
            return None
        statement = select(CustomerContact.id).where(
            CustomerContact.organization_id == customer.organization_id,
            CustomerContact.customer_id == customer.id,
            CustomerContact.active,
            normalized(CustomerContact.name) == normalized(lead.contact_name),
        )
        known = (await self.session.execute(statement.limit(1))).scalar_one_or_none()
        if known is not None:
            return known
        if not await self.desk.customers.may(permissions.UPDATE, customer.id):
            return None
        customers = CustomerRepository(self.session, customer.organization_id)
        is_primary = await customers.primary_contact(customer.id) is None
        return await self._add_contact(lead, customer, is_primary=is_primary)

    async def _add_contact(self, lead: Lead, customer: Customer, *, is_primary: bool) -> uuid.UUID:
        payload = ContactCreate(
            name=lead.contact_name or "",
            job_title=lead.job_title,
            email=lead.email,
            mobile=lead.phone,
            is_primary=is_primary,
        )
        return (await ContactService(self.desk).add(customer, payload)).id

    async def _hand_over(
        self, lead: Lead, customer_id: uuid.UUID, opportunity_id: uuid.UUID
    ) -> None:
        """What was said and planned with the lead is the customer's history from now on. It is no
        change of an activity: whoever is editing one keeps the version they read."""
        await self.session.execute(
            update(CrmActivity)
            .where(
                CrmActivity.organization_id == lead.organization_id, CrmActivity.lead_id == lead.id
            )
            .values(
                customer_id=customer_id,
                opportunity_id=opportunity_id,
                updated_at=CrmActivity.updated_at,
            )
            .execution_options(synchronize_session=False)
        )


def _is_arabic(name: str) -> bool:
    return any("؀" <= letter <= "ۿ" for letter in name)
