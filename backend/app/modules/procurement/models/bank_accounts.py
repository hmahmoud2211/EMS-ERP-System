"""The accounts suppliers are paid to (DATABASE_SCHEMA §19, SoD-09, D-166). Restricted data."""

import uuid
from typing import Final

from sqlalchemy import CheckConstraint, Index, UniqueConstraint, text
from sqlalchemy.orm import Mapped

from app.shared.models.audited import AuditPolicy
from app.shared.models.authorship import AuthoredMixin
from app.shared.models.bank_accounts import REDACTED_DETAILS, BankDetailsMixin, bank_details_rules
from app.shared.models.base import Base, TimestampMixin, UuidPrimaryKeyMixin
from app.shared.models.columns import same_organization
from app.shared.models.second_person import DecidedMixin, decision_rules
from app.shared.models.tenant import TenantMixin

SUPPLIER_BANK_ACCOUNT: Final = "procurement.supplier_bank_account"


class SupplierBankAccount(
    UuidPrimaryKeyMixin,
    TenantMixin,
    BankDetailsMixin,
    DecidedMixin,
    AuthoredMixin,
    TimestampMixin,
    Base,
):
    """Asked for by one person, and paid to once another has approved it. Its details never change,
    which the database enforces: other details are another account, that may take this one's place.
    """

    __tablename__ = "supplier_bank_accounts"
    __audit__ = AuditPolicy(SUPPLIER_BANK_ACCOUNT, redacted=REDACTED_DETAILS)

    # Without a cascade: a supplier with an account stays, and so does who approved what.
    supplier_id: Mapped[uuid.UUID]
    # The approved account that this one takes the place of, in the moment it is approved.
    replaces_id: Mapped[uuid.UUID | None]

    __table_args__ = (
        same_organization("supplier_id", "suppliers"),
        same_organization(
            "replaces_id", "supplier_bank_accounts", name="fk_supplier_bank_accounts_replaces"
        ),
        UniqueConstraint("organization_id", "id"),
        Index(None, "organization_id", "supplier_id"),
        # One request at a time to take an account's place, and one that did.
        Index(
            "uq_supplier_bank_accounts_replaces",
            "replaces_id",
            unique=True,
            postgresql_where=text("status IN ('pending', 'approved', 'closed')"),
        ),
        CheckConstraint("replaces_id <> id", name="replaces_another"),
        *bank_details_rules(),
        *decision_rules(),
    )
