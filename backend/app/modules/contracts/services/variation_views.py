"""Builds the read models of variations (D-130). Their cost estimates are left out, not sent as
null, where `contracts.financials.view` doesn't cover the contract's owner, as for its approvers."""

from collections.abc import Sequence
from typing import Final

from app.modules.contracts import permissions
from app.modules.contracts.enums import VariationStatus
from app.modules.contracts.models import Contract, ContractVariation
from app.modules.contracts.schemas.variations import VariationRead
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
) -> VariationRead:
    [read] = await variation_reads(desk, contract, [variation])
    return read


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
