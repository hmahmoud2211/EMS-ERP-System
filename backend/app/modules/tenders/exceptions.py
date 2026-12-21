"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from collections.abc import Sequence
from enum import StrEnum

from app.core.exceptions import AppError, ErrorDetail


class TenderError(StrEnum):
    # Its terms, deadlines, and offers change only while it is being prepared.
    TENDER_CLOSED = "tenders.tender_closed"
    # It is handed in with the offers it asks for: a technical document, and a quotation whose
    # current revision was approved.
    OFFER_MISSING = "tenders.offer_missing"
    OFFER_UNAPPROVED = "tenders.offer_unapproved"
    # The submission deadline passed before it was handed in.
    DEADLINE_PASSED = "tenders.deadline_passed"
    # One that was handed in, or keeps documents, stays.
    TENDER_KEPT = "tenders.tender_kept"
    # The submission deadline goes with the tender.
    DEADLINE_REQUIRED = "tenders.deadline_required"


def tender_error(code: TenderError, details: Sequence[ErrorDetail] = ()) -> AppError:
    return AppError(code, status_code=409, details=list(details))
