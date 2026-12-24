"""The module's sealed numbers (`app.shared.services.sealed`, SECURITY §8)."""

from typing import Final

from app.modules.procurement.exceptions import ProcurementError
from app.shared.services.sealed import SealedNumber

ACCOUNT_NUMBER: Final = SealedNumber(
    "supplier_bank_accounts.number", ProcurementError.BANK_ACCOUNT_UNREADABLE
)
