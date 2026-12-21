"""Schemas for a contract's bank guarantees (D-130)."""

import uuid
from datetime import date
from typing import Annotated, ClassVar

from pydantic import Field, StringConstraints

from app.modules.contracts.enums import GuaranteeKind, GuaranteeStatus
from app.modules.contracts.models.guarantees import ISSUER_MAX_LENGTH, REFERENCE_MAX_LENGTH
from app.modules.contracts.schemas.common import Amount, ContractNote, ContractRemindDays
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import CurrencyCode, Day
from app.shared.schemas.money import Money

type Issuer = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=ISSUER_MAX_LENGTH)
]
type Reference = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=REFERENCE_MAX_LENGTH)
]


class GuaranteeCreate(RequestSchema):
    kind: GuaranteeKind
    issuer: Issuer = Field(description="The bank")
    reference: Reference | None = None
    amount: Amount
    currency_code: CurrencyCode | None = Field(
        default=None, description="By default the contract's"
    )
    issued_on: Day | None = None
    expires_on: Day | None = Field(default=None, description="None: until it is given back")
    remind_days_before: ContractRemindDays | None = Field(
        default=None, description="Needs `expires_on`"
    )
    note: ContractNote | None = None


class GuaranteeUpdate(UpdateSchema):
    """While it is active."""

    non_nullable: ClassVar[frozenset[str]] = frozenset(
        {"kind", "issuer", "amount", "currency_code"}
    )

    kind: GuaranteeKind | None = None
    issuer: Issuer | None = None
    reference: Reference | None = None
    amount: Amount | None = None
    currency_code: CurrencyCode | None = None
    issued_on: Day | None = None
    expires_on: Day | None = None
    remind_days_before: ContractRemindDays | None = None
    note: ContractNote | None = None


class GuaranteeRelease(ActionRequest):
    """Given back by the customer: by default today, not in the future."""

    released_on: Day | None = None


class GuaranteeRead(ResponseSchema):
    id: uuid.UUID
    kind: GuaranteeKind
    issuer: str
    reference: str | None
    amount: Money
    issued_on: date | None
    expires_on: date | None
    remind_days_before: int | None
    status: GuaranteeStatus
    released_on: date | None
    expired: bool = Field(description="Still active, and its day has passed")
    note: str | None
    version: int
