"""Builds the module's read models, with a fixed number of queries per page."""

import uuid
from collections.abc import Collection, Iterable
from decimal import Decimal

from app.modules.inventory.interface import named_products
from app.modules.organizations.interface import RecordStatus
from app.modules.procurement import permissions
from app.modules.procurement.enums import SupplierApproval
from app.modules.procurement.models import (
    Supplier,
    SupplierBankAccount,
    SupplierEvaluation,
    SupplierPrice,
)
from app.modules.procurement.schemas.bank_accounts import SupplierBankAccountRead
from app.modules.procurement.schemas.categories import SupplierCategorySummary
from app.modules.procurement.schemas.contacts import SupplierContactRead
from app.modules.procurement.schemas.evaluations import (
    SupplierEvaluationRead,
    SupplierPerformance,
)
from app.modules.procurement.schemas.prices import SupplierPriceRead
from app.modules.procurement.schemas.suppliers import (
    SupplierListItem,
    SupplierRead,
    SupplierSummary,
)
from app.modules.procurement.services.desk import SupplierDesk, may
from app.modules.users.interface import UserSummary, user_summaries
from app.shared.models.bank_accounts import AccountNumberType
from app.shared.models.second_person import DecisionStatus
from app.shared.schemas.money import Money


class ProcurementViews:
    def __init__(self, desk: SupplierDesk) -> None:
        self.session = desk.session
        self.access = desk.access
        self.organization_id = desk.organization_id
        self.suppliers = desk.suppliers

    async def supplier_items(self, suppliers: Collection[Supplier]) -> list[SupplierListItem]:
        categories = await self.suppliers.categories_of({each.id for each in suppliers})
        return [
            SupplierListItem(
                **SupplierSummary.model_validate(supplier).model_dump(),
                categories=[
                    SupplierCategorySummary.model_validate(each) for each in categories[supplier.id]
                ],
                phone=supplier.phone,
                city=supplier.city,
                country_code=supplier.country_code,
                approval_status=SupplierApproval(supplier.approval_status),
                status=RecordStatus(supplier.status),
                version=supplier.version,
                created_at=supplier.created_at,
                updated_at=supplier.updated_at,
            )
            for supplier in suppliers
        ]

    async def supplier(self, supplier: Supplier) -> SupplierRead:
        [item] = await self.supplier_items([supplier])
        contact = await self.suppliers.primary_contact(supplier.id)
        decided_by_id = supplier.approval_decided_by_id
        people = await self._people([decided_by_id])
        return SupplierRead(
            **item.model_dump(),
            tax_registration_no=supplier.tax_registration_no,
            commercial_registration_no=supplier.commercial_registration_no,
            email=supplier.email,
            website=supplier.website,
            address=supplier.address,
            currency_code=supplier.currency_code,
            payment_terms_days=supplier.payment_terms_days,
            payment_terms_note=supplier.payment_terms_note,
            lead_time_days=supplier.lead_time_days,
            notes=supplier.notes,
            approval_decided_at=supplier.approval_decided_at,
            approval_decided_by=people.get(decided_by_id) if decided_by_id else None,
            approval_note=supplier.approval_note,
            primary_contact=SupplierContactRead.model_validate(contact) if contact else None,
            performance=await self._performance(supplier.id),
            can_manage=await may(self.access, permissions.SUPPLIERS_MANAGE),
            can_approve=await may(self.access, permissions.SUPPLIERS_APPROVE),
            can_view_prices=await may(self.access, permissions.PRICES_VIEW),
            can_manage_bank_accounts=await may(self.access, permissions.BANK_DETAILS_MANAGE),
        )

    async def _performance(self, supplier_id: uuid.UUID) -> SupplierPerformance | None:
        found = await self.suppliers.performance(supplier_id)
        if found is None:
            return None
        averages, count = found
        overall = sum(averages.values(), Decimal(0)) / len(averages)
        shown = {name: f"{average:.1f}" for name, average in averages.items()}
        return SupplierPerformance(overall=f"{overall:.1f}", count=count, **shown)

    async def evaluations(
        self, evaluations: Collection[SupplierEvaluation]
    ) -> list[SupplierEvaluationRead]:
        authors = await self._people(each.created_by_id for each in evaluations)
        return [
            SupplierEvaluationRead(
                id=each.id,
                evaluated_on=each.evaluated_on,
                quality=each.quality,
                delivery=each.delivery,
                price=each.price,
                service=each.service,
                comment=each.comment,
                created_by=authors.get(each.created_by_id) if each.created_by_id else None,
                created_at=each.created_at,
            )
            for each in evaluations
        ]

    async def prices(self, prices: Collection[SupplierPrice]) -> list[SupplierPriceRead]:
        suppliers = await self.suppliers.among({each.supplier_id for each in prices})
        products = await named_products(
            self.session, self.organization_id, {each.product_id for each in prices}
        )
        return [
            SupplierPriceRead(
                id=each.id,
                supplier=SupplierSummary.model_validate(suppliers[each.supplier_id]),
                product=products[each.product_id],
                supplier_part_number=each.supplier_part_number,
                unit_price=Money(amount=each.unit_price, currency=each.currency_code),
                min_quantity=each.min_quantity,
                lead_time_days=each.lead_time_days,
                valid_from=each.valid_from,
                valid_until=each.valid_until,
                version=each.version,
                created_at=each.created_at,
                updated_at=each.updated_at,
            )
            for each in prices
        ]

    async def price(self, price: SupplierPrice) -> SupplierPriceRead:
        [read] = await self.prices([price])
        return read

    async def bank_accounts(
        self, accounts: Collection[SupplierBankAccount]
    ) -> list[SupplierBankAccountRead]:
        """Without their numbers, which are given out one at a time."""
        suppliers = await self.suppliers.among({each.supplier_id for each in accounts})
        people = await self._people(
            person for each in accounts for person in (each.requested_by_id, each.decided_by_id)
        )
        return [
            SupplierBankAccountRead(
                id=each.id,
                supplier=SupplierSummary.model_validate(suppliers[each.supplier_id]),
                bank_name=each.bank_name,
                holder_name=each.holder_name,
                number_type=AccountNumberType(each.number_type),
                number_ending=each.number_ending,
                swift_code=each.swift_code,
                currency_code=each.currency_code,
                replaces_id=each.replaces_id,
                status=DecisionStatus(each.status),
                requested_by=people.get(each.requested_by_id),
                decided_by=people.get(each.decided_by_id) if each.decided_by_id else None,
                decided_at=each.decided_at,
                decision_note=each.decision_note,
                version=each.version,
                created_at=each.created_at,
                updated_at=each.updated_at,
            )
            for each in accounts
        ]

    async def bank_account(self, account: SupplierBankAccount) -> SupplierBankAccountRead:
        [read] = await self.bank_accounts([account])
        return read

    async def _people(self, ids: Iterable[uuid.UUID | None]) -> dict[uuid.UUID, UserSummary]:
        return await user_summaries(self.session, {each for each in ids if each is not None})
