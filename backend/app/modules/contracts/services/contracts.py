"""Contracts (D-130, BUSINESS_WORKFLOWS A6): converting an agreed quotation or tender once,
changing its terms before approval, and deleting one never approved."""

import uuid
from datetime import date
from typing import Any, Final

from app.core.exceptions import FieldErrorCode
from app.modules.contracts import permissions
from app.modules.contracts.enums import UNAPPROVED, ContractStatus
from app.modules.contracts.exceptions import ContractError, contract_error
from app.modules.contracts.models import CONTRACT, Contract
from app.modules.contracts.schemas.contracts import CustomerContractCreate, CustomerContractUpdate
from app.modules.contracts.services.access import ContractDesk
from app.modules.contracts.services.checks import check_editable, invalid
from app.modules.contracts.services.numbers import next_number
from app.modules.contracts.services.owners import check_owner, tell_owner
from app.modules.contracts.services.sources import source_of
from app.modules.documents.interface import has_documents
from app.shared.services.integrity import guarded_write
from app.shared.services.records import apply, merged

UNIQUE: Final = {"uq_contracts_quotation": "quotation_id", "uq_contracts_tender": "tender_id"}
_TERMS: Final = (
    "starts_on",
    "ends_on",
    "advance_percent",
    "retention_percent",
    "warranty_months",
    "warranty_remind_days_before",
)


class ContractService:
    def __init__(self, desk: ContractDesk) -> None:
        self.desk = desk
        self.session = desk.session
        self.organization_id = desk.organization_id

    async def create(self, payload: CustomerContractCreate) -> Contract:
        desk = self.desk
        source = await source_of(desk, payload)
        owner = payload.owner_user_id or source.owner_user_id
        await check_owner(desk, permissions.CREATE, owner)
        terms = payload.model_dump(include=set(_TERMS), exclude_none=True)
        _check_dates(terms.get("starts_on"), terms.get("ends_on"))
        agreed = source.terms
        contract = Contract(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            number=await next_number(self.session, self.organization_id),
            title=payload.title or source.title,
            customer_id=source.customer_id,
            opportunity_id=source.opportunity_id,
            owner_user_id=owner,
            quotation_id=source.quotation_id,
            revision_no=source.revision_no,
            tender_id=source.tender_id,
            currency_code=source.currency_code,
            value=source.value,
            tax_percent=agreed.tax_percent if agreed else None,
            expected_cost=agreed.cost_total if agreed else None,
            payment_terms=agreed.payment_terms if agreed else None,
            status=ContractStatus.DRAFT,
            **terms,
        )
        async with guarded_write(self.session, UNIQUE):
            self.session.add(contract)
        await tell_owner(desk, contract)
        return await self._committed(contract)

    async def update(self, contract_id: uuid.UUID, payload: CustomerContractUpdate) -> Contract:
        desk = self.desk
        contract = await desk.to_change(contract_id, permissions.UPDATE, payload.version)
        changes = payload.changes()
        owner = changes.pop("owner_user_id", contract.owner_user_id)
        new = {name: value for name, value in changes.items() if value != getattr(contract, name)}
        if new:
            check_editable(contract)
        _check_dates(*merged(contract, new, "starts_on", "ends_on").values())
        handed_over = owner != contract.owner_user_id
        if handed_over:
            await check_owner(desk, permissions.UPDATE, owner)
        apply(contract, new)
        contract.owner_user_id = owner
        if handed_over:
            await tell_owner(desk, contract)
        return await self._committed(contract)

    async def delete(self, contract_id: uuid.UUID) -> None:
        """One never approved that keeps no documents, with its milestones and guarantees. Its
        quotation or tender may become a contract again."""
        contract = await self.desk.to_change(contract_id, permissions.DELETE)
        if contract.status not in UNAPPROVED or await has_documents(
            self.session, self.organization_id, CONTRACT, contract.id
        ):
            raise contract_error(ContractError.CONTRACT_KEPT)
        await self.session.delete(contract)
        await self.session.commit()

    async def _committed(self, contract: Contract) -> Contract:
        await self.session.commit()
        await self.session.refresh(contract)
        return contract


def _check_dates(starts_on: Any, ends_on: Any) -> None:
    if isinstance(starts_on, date) and isinstance(ends_on, date) and ends_on < starts_on:
        raise invalid("ends_on", FieldErrorCode.OUT_OF_RANGE)
