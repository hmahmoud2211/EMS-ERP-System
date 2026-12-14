"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from enum import StrEnum

from app.core.exceptions import AppError, ErrorDetail


class AccessError(StrEnum):
    # SoD-06: nobody grants roles or permissions to themselves.
    SELF_GRANT = "access.self_grant"
    # SoD-06: the platform administration roles are assigned only by a super admin.
    SUPER_ADMIN_REQUIRED = "access.super_admin_required"
    # Group-wide roles, and roles that reach every organization, need an `all` grant.
    GROUP_SCOPE_REQUIRED = "access.group_scope_required"
    SYSTEM_ROLE = "access.system_role"
    TEMPLATE_ROLE = "access.template_role"
    USER_TYPE_MISMATCH = "access.user_type_mismatch"
    SCOPE_NOT_SUPPORTED = "access.scope_not_supported"


_STATUS: dict[AccessError, int] = {
    AccessError.SELF_GRANT: 403,
    AccessError.SUPER_ADMIN_REQUIRED: 403,
    AccessError.GROUP_SCOPE_REQUIRED: 403,
    AccessError.SYSTEM_ROLE: 409,
    AccessError.TEMPLATE_ROLE: 409,
    AccessError.USER_TYPE_MISMATCH: 422,
    AccessError.SCOPE_NOT_SUPPORTED: 422,
}


def access_error(code: AccessError, details: list[ErrorDetail] | None = None) -> AppError:
    return AppError(code, status_code=_STATUS[code], details=details)
