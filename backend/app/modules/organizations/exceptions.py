"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from enum import StrEnum

from app.core.exceptions import AppError, ErrorDetail


class OrganizationsError(StrEnum):
    HIERARCHY_CYCLE = "organizations.hierarchy_cycle"
    DEPARTMENT_BRANCH_MISMATCH = "organizations.department_branch_mismatch"
    PARENT_INACTIVE = "organizations.parent_inactive"
    ACTIVE_DEPENDENTS = "organizations.active_dependents"


_STATUS: dict[OrganizationsError, int] = {
    OrganizationsError.HIERARCHY_CYCLE: 422,
    OrganizationsError.DEPARTMENT_BRANCH_MISMATCH: 422,
    OrganizationsError.PARENT_INACTIVE: 409,
    OrganizationsError.ACTIVE_DEPENDENTS: 409,
}


def organizations_error(
    code: OrganizationsError, details: list[ErrorDetail] | None = None
) -> AppError:
    return AppError(code, status_code=_STATUS[code], details=details)
