"""Schemas for the accounts suppliers are paid to (SoD-09, D-166)."""

import uuid
from datetime import datetime

from pydantic import Field

from app.modules.procurement.schemas.suppliers import SupplierSummary
from app.modules.users.interface import UserSummary
from app.shared.models.second_person import DecisionStatus
from app.shared.schemas.bank_accounts import BankDetailsCreate, BankDetailsRead


class SupplierBankAccountCreate(BankDetailsCreate):
    supplier_id: uuid.UUID
    replaces_id: uuid.UUID | None = Field(
        default=None,
        description="The approved account that this one takes the place of, once it is approved",
    )


class SupplierBankAccountRead(BankDetailsRead):
    id: uuid.UUID
    supplier: SupplierSummary
    replaces_id: uuid.UUID | None
    status: DecisionStatus = Field(description="Only an `approved` account may be paid to")
    requested_by: UserSummary | None
    decided_by: UserSummary | None
    decided_at: datetime | None
    decision_note: str | None
    version: int
    created_at: datetime
    updated_at: datetime
