"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from collections.abc import Sequence
from enum import StrEnum

from app.core.exceptions import AppError, ErrorDetail


class SalesError(StrEnum):
    # Its terms and bill of quantities change only while it is a draft or returned: another
    # revision changes the rest.
    REVISION_LOCKED = "sales.revision_locked"
    # A quotation that was ever sent for approval stays, with its history.
    QUOTATION_SUBMITTED = "sales.quotation_submitted"
    # The discount is more than what the lines come to.
    DISCOUNT_EXCEEDS = "sales.discount_exceeds"
    # A revision goes for approval with at least one line, each with its cost, and a day it is
    # valid until that hasn't passed.
    NOTHING_OFFERED = "sales.nothing_offered"
    COSTS_MISSING = "sales.costs_missing"
    VALIDITY_PASSED = "sales.validity_passed"
    # The organization has no request type for quotations, with its workflow.
    APPROVAL_UNAVAILABLE = "sales.approval_unavailable"
    # A revision has at most so many sections, and so many lines.
    BOQ_FULL = "sales.boq_full"


def sales_error(code: SalesError, details: Sequence[ErrorDetail] = ()) -> AppError:
    return AppError(code, status_code=409, details=list(details))
