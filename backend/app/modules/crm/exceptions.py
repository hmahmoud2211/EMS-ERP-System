"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from collections.abc import Sequence
from enum import StrEnum

from app.core.exceptions import AppError, ErrorDetail


class CrmError(StrEnum):
    # A customer of this name is kept already. Sent again with `allow_same_name`, it is added.
    CUSTOMER_EXISTS = "crm.customer_exists"
    LIST_FULL = "crm.list_full"
    # A customer with a lead or an opportunity that somebody still works on stays in use.
    OPEN_BUSINESS = "crm.open_business"
    # The pipeline keeps a stage of each outcome in use.
    STAGE_REQUIRED = "crm.stage_required"
    # A stage with open opportunities stays in use.
    STAGE_OCCUPIED = "crm.stage_occupied"
    # The check of the file found something wrong: nothing was imported.
    IMPORT_HAS_PROBLEMS = "crm.import_has_problems"


def crm_error(code: CrmError, details: Sequence[ErrorDetail] = ()) -> AppError:
    return AppError(code, status_code=409, details=list(details))
