"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from collections.abc import Sequence
from enum import StrEnum

from app.core.exceptions import AppError, ErrorDetail


class ContractError(StrEnum):
    # The quotation or the tender already became a contract.
    ALREADY_CONVERTED = "contracts.already_converted"
    # Its terms and milestones change only before approval, or once it came back.
    CONTRACT_LOCKED = "contracts.contract_locked"
    # Approval needs milestones that add up to its value, and its dates.
    MILESTONES_UNBALANCED = "contracts.milestones_unbalanced"
    # The organization has no request type for contracts, or for variations.
    APPROVAL_UNAVAILABLE = "contracts.approval_unavailable"
    # Only one never approved, and without documents, is deleted.
    CONTRACT_KEPT = "contracts.contract_kept"
    # Variations are raised and answered while the contract is active.
    CONTRACT_INACTIVE = "contracts.contract_inactive"
    # A variation's text and figures change only before it goes for approval.
    VARIATION_LOCKED = "contracts.variation_locked"
    # It goes for approval with its cost estimate.
    ESTIMATE_MISSING = "contracts.estimate_missing"
    # A reduction can't be larger than what is left to bill.
    VALUE_TOO_LOW = "contracts.value_too_low"
    GUARANTEE_RELEASED = "contracts.guarantee_released"


def contract_error(code: ContractError, details: Sequence[ErrorDetail] = ()) -> AppError:
    return AppError(code, status_code=409, details=list(details))
