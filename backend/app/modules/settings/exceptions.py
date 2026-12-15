"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from enum import StrEnum

from app.core.exceptions import AppError


class SettingsError(StrEnum):
    # Platform modules have no switch: the system can't work without them.
    MODULE_NOT_SWITCHABLE = "settings.module_not_switchable"
    # A deployment-wide choice reaches every organization.
    GROUP_SCOPE_REQUIRED = "settings.group_scope_required"


_STATUS: dict[SettingsError, int] = {
    SettingsError.MODULE_NOT_SWITCHABLE: 422,
    SettingsError.GROUP_SCOPE_REQUIRED: 403,
}


def settings_error(code: SettingsError) -> AppError:
    return AppError(code, status_code=_STATUS[code])
