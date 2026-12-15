"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from enum import StrEnum

from app.core.exceptions import AppError, ErrorDetail


class DocumentsError(StrEnum):
    # A document in review or archived can't be changed, nor one in approval deleted.
    NOT_EDITABLE = "documents.not_editable"
    # Its retention period hasn't ended.
    RETAINED = "documents.retained"
    # Its current file is still waiting for the malware scan, or didn't pass it.
    FILE_NOT_READY = "documents.file_not_ready"
    # No active request type sends documents to a published workflow.
    APPROVAL_UNAVAILABLE = "documents.approval_unavailable"


_STATUS: dict[DocumentsError, int] = dict.fromkeys(DocumentsError, 409)


def documents_error(code: DocumentsError, details: list[ErrorDetail] | None = None) -> AppError:
    return AppError(code, status_code=_STATUS[code], details=details)
