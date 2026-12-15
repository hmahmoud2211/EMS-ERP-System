"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from enum import StrEnum

from app.core.exceptions import AppError, ErrorDetail


class ApprovalsError(StrEnum):
    # The workflow is switched off, or has no published version.
    WORKFLOW_UNAVAILABLE = "approvals.workflow_unavailable"
    # The workflow routes another kind of record.
    WORKFLOW_ENTITY_MISMATCH = "approvals.workflow_entity_mismatch"
    # The record already has an approval in progress.
    ALREADY_SUBMITTED = "approvals.already_submitted"
    # The record has no approval in progress.
    NOT_SUBMITTED = "approvals.not_submitted"
    # Only a draft version can be changed or published.
    VERSION_NOT_DRAFT = "approvals.version_not_draft"
    # The workflow already has a draft version.
    DRAFT_EXISTS = "approvals.draft_exists"
    # A version needs at least one step to be published.
    VERSION_EMPTY = "approvals.version_empty"
    # The record can't be cancelled while it is in review under this workflow.
    CANCEL_IN_REVIEW_FORBIDDEN = "approvals.cancel_in_review_forbidden"
    # The chosen user can't approve this record.
    INELIGIBLE_APPROVER = "approvals.ineligible_approver"
    # The request type is switched off, or its form or workflow can't take requests (D-090).
    REQUEST_TYPE_UNAVAILABLE = "approvals.request_type_unavailable"
    # Only a draft or returned request can be changed, and only a draft deleted.
    REQUEST_NOT_EDITABLE = "approvals.request_not_editable"


_STATUS: dict[ApprovalsError, int] = {
    ApprovalsError.WORKFLOW_UNAVAILABLE: 409,
    ApprovalsError.WORKFLOW_ENTITY_MISMATCH: 409,
    ApprovalsError.ALREADY_SUBMITTED: 409,
    ApprovalsError.NOT_SUBMITTED: 409,
    ApprovalsError.VERSION_NOT_DRAFT: 409,
    ApprovalsError.DRAFT_EXISTS: 409,
    ApprovalsError.VERSION_EMPTY: 422,
    ApprovalsError.CANCEL_IN_REVIEW_FORBIDDEN: 409,
    ApprovalsError.INELIGIBLE_APPROVER: 422,
    ApprovalsError.REQUEST_TYPE_UNAVAILABLE: 409,
    ApprovalsError.REQUEST_NOT_EDITABLE: 409,
}


def approvals_error(code: ApprovalsError, details: list[ErrorDetail] | None = None) -> AppError:
    return AppError(code, status_code=_STATUS[code], details=details)
