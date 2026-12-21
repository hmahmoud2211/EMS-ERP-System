"""Checks the module's services share (D-130)."""

from datetime import UTC, date, datetime

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.contracts.enums import EDITABLE, ContractStatus
from app.modules.contracts.exceptions import ContractError, contract_error
from app.modules.contracts.models import Contract


def invalid(field: str, code: FieldErrorCode = FieldErrorCode.INVALID_REFERENCE) -> AppError:
    return AppError(ErrorCode.VALIDATION_ERROR, details=[field_detail(field, code)])


def today() -> date:
    return datetime.now(UTC).date()


def check_editable(contract: Contract) -> None:
    """`409 contracts.contract_locked` once it went for approval, until it comes back."""
    if contract.status not in EDITABLE:
        raise contract_error(ContractError.CONTRACT_LOCKED)


def check_active(contract: Contract) -> None:
    """`409 contracts.contract_inactive` unless it was signed and is still being carried out."""
    if contract.status != ContractStatus.ACTIVE:
        raise contract_error(ContractError.CONTRACT_INACTIVE)


def check_day(field: str, day: date, earliest: date | None = None) -> None:
    """Not in the future, and not before what it follows."""
    if day > today() or (earliest is not None and day < earliest):
        raise invalid(field, FieldErrorCode.OUT_OF_RANGE)


def touch(contract: Contract) -> None:
    """A change to one of its milestones or guarantees moves the contract's version on."""
    contract.updated_at = datetime.now(UTC)
