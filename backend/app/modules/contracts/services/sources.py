"""What a contract is converted from (D-130, BUSINESS_WORKFLOWS A6): a quotation whose current
revision the customer accepted, or a tender that was awarded. Each becomes one contract at most;
a tender's contract also takes its commercial offer, which isn't converted again.

The value is before tax: the revision's subtotal less its discount, or the value the tender was
awarded for. The tax percentage, the expected cost, and the payment terms come from the revision,
the one a tender handed in for a tender's.
"""

import uuid
from dataclasses import dataclass
from decimal import Decimal

from app.core.exceptions import FieldErrorCode
from app.modules.contracts.exceptions import ContractError, contract_error
from app.modules.contracts.models import Contract
from app.modules.contracts.schemas.contracts import CustomerContractCreate
from app.modules.contracts.services.access import ContractDesk
from app.modules.contracts.services.checks import invalid
from app.modules.sales import interface as sales
from app.modules.tenders import interface as tenders


@dataclass(frozen=True)
class Source:
    title: str
    customer_id: uuid.UUID
    opportunity_id: uuid.UUID | None
    owner_user_id: uuid.UUID
    currency_code: str
    value: Decimal
    quotation_id: uuid.UUID | None = None
    revision_no: int | None = None
    tender_id: uuid.UUID | None = None
    terms: sales.Terms | None = None


async def source_of(desk: ContractDesk, payload: CustomerContractCreate) -> Source:
    """`422` naming the field for one the caller doesn't see or that isn't agreed yet, and `409
    contracts.already_converted` for one that became a contract."""
    if payload.quotation_id is not None and payload.tender_id is not None:
        raise invalid("tender_id", FieldErrorCode.INVALID_CHOICE)
    if payload.quotation_id is not None:
        source = await _quotation(desk, payload.quotation_id)
    elif payload.tender_id is not None:
        source = await _tender(desk, payload.tender_id)
    else:
        raise invalid("quotation_id", FieldErrorCode.REQUIRED)
    taken = []
    if source.quotation_id is not None:
        taken.append(Contract.quotation_id == source.quotation_id)
    if source.tender_id is not None:
        taken.append(Contract.tender_id == source.tender_id)
    for condition in taken:
        if await desk.contracts.any(condition):
            raise contract_error(ContractError.ALREADY_CONVERTED)
    return source


async def _quotation(desk: ContractDesk, quotation_id: uuid.UUID) -> Source:
    agreed = await sales.accepted(desk.session, desk.registry, desk.caller, quotation_id)
    if agreed is None:
        raise invalid("quotation_id")
    terms = agreed.terms
    return Source(
        title=terms.title,
        customer_id=agreed.customer_id,
        opportunity_id=agreed.opportunity_id,
        owner_user_id=agreed.owner_user_id,
        currency_code=terms.currency_code,
        value=terms.net,
        quotation_id=agreed.quotation_id,
        revision_no=terms.revision_no,
        terms=terms,
    )


async def _tender(desk: ContractDesk, tender_id: uuid.UUID) -> Source:
    won = await tenders.awarded(desk.session, desk.registry, desk.caller, tender_id)
    if won is None:
        raise invalid("tender_id")
    terms = None
    if won.quotation_id is not None and won.revision_no is not None:
        terms = await sales.terms_of(
            desk.session, desk.organization_id, won.quotation_id, won.revision_no
        )
    return Source(
        title=won.title,
        customer_id=won.customer_id,
        opportunity_id=won.opportunity_id,
        owner_user_id=won.owner_user_id,
        currency_code=won.currency_code,
        value=won.awarded_value,
        quotation_id=won.quotation_id if terms else None,
        revision_no=won.revision_no if terms else None,
        tender_id=won.tender_id,
        terms=terms,
    )
