"""Builds the read models of contracts, with a fixed number of queries per
page (D-130). The expected cost, the margin, and the cost estimates are left out, not sent as null,
where `contracts.financials.view` doesn't cover the owner."""

from collections.abc import Collection
from decimal import Decimal

from app.modules.approvals.interface import RecordApproval, current_approval
from app.modules.contracts import permissions
from app.modules.contracts.enums import UNAPPROVED, ContractStatus, GuaranteeKind, GuaranteeStatus
from app.modules.contracts.models import (
    CONTRACT,
    Contract,
    ContractAmendment,
    ContractGuarantee,
    ContractMilestone,
)
from app.modules.contracts.schemas.contracts import (
    FINANCIAL_FIELDS,
    CustomerContractListItem,
    CustomerContractRead,
    SourceSummary,
)
from app.modules.contracts.schemas.guarantees import GuaranteeRead
from app.modules.contracts.schemas.milestones import MilestoneRead
from app.modules.contracts.schemas.variations import AmendmentRead
from app.modules.contracts.services.access import ContractDesk
from app.modules.contracts.services.approval import margin_percent
from app.modules.contracts.services.checks import today
from app.modules.crm.interface import parties
from app.modules.documents.interface import has_documents
from app.modules.users.interface import user_summaries
from app.shared.repositories.reference import get_currency
from app.shared.schemas.money import Money
from app.shared.services.masking import without
from app.shared.services.rounding import HUNDRED, rounded, share


class ContractViews:
    def __init__(self, desk: ContractDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def list_items(self, contracts: Collection[Contract]) -> list[CustomerContractListItem]:
        named = await parties(
            self.session,
            self.desk.registry,
            self.desk.caller,
            customers=(each.customer_id for each in contracts),
            opportunities=(each.opportunity_id for each in contracts),
        )
        owners = await user_summaries(self.session, {each.owner_user_id for each in contracts})
        return [
            CustomerContractListItem(
                id=contract.id,
                number=contract.number,
                title=contract.title,
                status=ContractStatus(contract.status),
                customer=named.customers[contract.customer_id],
                opportunity=named.opportunities.get(contract.opportunity_id),
                owner=owners.get(contract.owner_user_id),
                value=Money(amount=contract.value, currency=contract.currency_code),
                starts_on=contract.starts_on,
                ends_on=contract.ends_on,
                version=contract.version,
                created_at=contract.created_at,
                updated_at=contract.updated_at,
            )
            for contract in contracts
        ]

    async def read(self, contract: Contract) -> CustomerContractRead:
        desk = self.desk
        [item] = await self.list_items([contract])
        currency, value = contract.currency_code, contract.value
        places = await self._places(currency)
        milestones = await desk.milestones.all(
            ContractMilestone.contract_id == contract.id,
            order_by=(ContractMilestone.position, ContractMilestone.id),
        )
        guarantees = await desk.guarantees.all(
            ContractGuarantee.contract_id == contract.id,
            order_by=(ContractGuarantee.created_at, ContractGuarantee.id),
        )
        amendments = await desk.amendments.all(
            ContractAmendment.contract_id == contract.id,
            order_by=(ContractAmendment.amendment_no,),
        )
        financials = await desk.may(permissions.FINANCIALS_VIEW, contract.id)
        state = await current_approval(self.session, desk.organization_id, CONTRACT, contract.id)
        active = contract.status == ContractStatus.ACTIVE
        cost = contract.expected_cost
        read = CustomerContractRead(
            **item.model_dump(),
            source=SourceSummary(
                quotation_id=contract.quotation_id,
                revision_no=contract.revision_no,
                tender_id=contract.tender_id,
            ),
            currency_code=currency,
            tax_percent=contract.tax_percent,
            payment_terms=contract.payment_terms,
            advance_percent=contract.advance_percent,
            advance=Money(amount=share(value, contract.advance_percent, places), currency=currency),
            retention_percent=contract.retention_percent,
            retention=Money(
                amount=share(value, contract.retention_percent, places), currency=currency
            ),
            warranty_months=contract.warranty_months,
            warranty_remind_days_before=contract.warranty_remind_days_before,
            warranty_ends_on=contract.warranty_ends_on,
            approved_at=contract.approved_at,
            signed_on=contract.signed_on,
            completed_on=contract.completed_on,
            terminated_on=contract.terminated_on,
            termination_reason=contract.termination_reason,
            milestones=[_milestone(each, value) for each in milestones],
            milestones_total=Money(
                amount=sum((each.amount for each in milestones), Decimal(0)), currency=currency
            ),
            guarantees=[_guarantee(each) for each in guarantees],
            amendments=[AmendmentRead.model_validate(each) for each in amendments],
            approval=RecordApproval.model_validate(state) if state is not None else None,
            expected_cost=cost,
            margin=None if cost is None else value - cost,
            margin_percent=margin_percent(value, cost),
            can_update=await desk.may(permissions.UPDATE, contract.id),
            can_delete=await self._deletable(contract),
            can_manage_variations=active
            and await desk.may(permissions.VARIATIONS_MANAGE, contract.id),
            can_answer_variations=active
            and await desk.may(permissions.AMENDMENTS_MANAGE, contract.id),
            can_see_financials=financials,
        )
        return read if financials else without(read, FINANCIAL_FIELDS)

    async def _deletable(self, contract: Contract) -> bool:
        if contract.status not in UNAPPROVED:
            return False
        if not await self.desk.may(permissions.DELETE, contract.id):
            return False
        return not await has_documents(
            self.session, self.desk.organization_id, CONTRACT, contract.id
        )

    async def _places(self, code: str) -> int:
        currency = await get_currency(self.session, code)
        return currency.minor_units if currency is not None else 2


def _milestone(milestone: ContractMilestone, value: Decimal) -> MilestoneRead:
    percent = rounded(milestone.amount * HUNDRED / value, 2) if value > 0 else Decimal(0)
    return MilestoneRead(
        id=milestone.id,
        position=milestone.position,
        title=milestone.title,
        amount=milestone.amount,
        percent=percent,
        due_on=milestone.due_on,
        variation_id=milestone.variation_id,
        version=milestone.version,
    )


def _guarantee(guarantee: ContractGuarantee) -> GuaranteeRead:
    active = guarantee.status == GuaranteeStatus.ACTIVE
    expires_on = guarantee.expires_on
    return GuaranteeRead(
        id=guarantee.id,
        kind=GuaranteeKind(guarantee.kind),
        issuer=guarantee.issuer,
        reference=guarantee.reference,
        amount=Money(amount=guarantee.amount, currency=guarantee.currency_code),
        issued_on=guarantee.issued_on,
        expires_on=expires_on,
        remind_days_before=guarantee.remind_days_before,
        status=GuaranteeStatus(guarantee.status),
        released_on=guarantee.released_on,
        expired=active and expires_on is not None and expires_on < today(),
        note=guarantee.note,
        version=guarantee.version,
    )
