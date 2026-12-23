"""Builds the read models of variations (D-130). Their cost estimates are left out, not sent as
null, where `contracts.financials.view` doesn't cover the contract's owner, as for its approvers."""

from collections.abc import Sequence
from typing import Final

from app.modules.approvals.interface import RecordApproval, current_approval
from app.modules.contracts import permissions
from app.modules.contracts.enums import ContractStatus, VariationStatus
from app.modules.contracts.models import VARIATION, Contract, ContractVariation
from app.modules.contracts.schemas.variations import VariationDetail, VariationRead
from app.modules.contracts.services.access import ContractDesk
from app.shared.services.masking import without

_COST: Final = frozenset({"cost_estimate"})


async def variation_reads(
    desk: ContractDesk, contract: Contract, variations: Sequence[ContractVariation]
) -> list[VariationRead]:
    financials = await desk.may(permissions.FINANCIALS_VIEW, contract.id)
    return [_read(contract, each, financials=financials) for each in variations]


async def variation_read(
    desk: ContractDesk, contract: Contract, variation: ContractVariation
) -> VariationDetail:
    """With its approval and what the caller may do with it."""
    [read] = await variation_reads(desk, contract, [variation])
    state = await current_approval(desk.session, desk.organization_id, VARIATION, variation.id)
    active = contract.status == ContractStatus.ACTIVE
    # A cost estimate left out of the read stays out: the routes leave unset fields out.
    return VariationDetail(
        **read.model_dump(exclude_unset=True),
        contract_title=contract.title,
        currency_code=contract.currency_code,
        approval=RecordApproval.model_validate(state) if state is not None else None,
        can_manage=active and await desk.may(permissions.VARIATIONS_MANAGE, contract.id),
        can_answer=active and await desk.may(permissions.AMENDMENTS_MANAGE, contract.id),
    )


def _read(contract: Contract, variation: ContractVariation, *, financials: bool) -> VariationRead:
    read = VariationRead(
        id=variation.id,
        contract_id=contract.id,
        number=f"{contract.number} V{variation.variation_no}",
        variation_no=variation.variation_no,
        title=variation.title,
        description=variation.description,
        amount=variation.amount,
        extension_days=variation.extension_days,
        cost_estimate=variation.cost_estimate,
        bill_on=variation.bill_on,
        status=VariationStatus(variation.status),
        submitted_at=variation.submitted_at,
        approved_at=variation.approved_at,
        answered_on=variation.answered_on,
        answer_note=variation.answer_note,
        version=variation.version,
        created_at=variation.created_at,
    )
    return read if financials else without(read, _COST)
