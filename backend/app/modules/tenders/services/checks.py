"""Checks the module's services share (D-129)."""

from datetime import UTC, date, datetime

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.tenders.enums import PREPARING
from app.modules.tenders.exceptions import TenderError, tender_error
from app.modules.tenders.models import Tender


def invalid(field: str, code: FieldErrorCode = FieldErrorCode.INVALID_REFERENCE) -> AppError:
    return AppError(ErrorCode.VALIDATION_ERROR, details=[field_detail(field, code)])


def today() -> date:
    return datetime.now(UTC).date()


def check_open(tender: Tender) -> None:
    """`409 tenders.tender_closed` once it was handed in, or came to an end."""
    if tender.status not in PREPARING:
        raise tender_error(TenderError.TENDER_CLOSED)


def touch(tender: Tender) -> None:
    """A change to one of its deadlines moves the tender's version on."""
    tender.updated_at = datetime.now(UTC)
