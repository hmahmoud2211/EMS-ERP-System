"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from enum import StrEnum

from app.core.exceptions import AppError, ErrorDetail


class SettingsError(StrEnum):
    # Platform modules have no switch: the system can't work without them.
    MODULE_NOT_SWITCHABLE = "settings.module_not_switchable"
    # A deployment-wide choice reaches every organization.
    GROUP_SCOPE_REQUIRED = "settings.group_scope_required"
    # Numbers were issued under the current reset policy: a new one could repeat them.
    SEQUENCE_RESET_LOCKED = "settings.sequence_reset_locked"
    # The next number must come after the last one issued in the period.
    SEQUENCE_NUMBER_ISSUED = "settings.sequence_number_issued"
    # A gapless sequence can't skip numbers once it has issued one.
    SEQUENCE_GAPLESS = "settings.sequence_gapless"
    # An organization keeps its accounts in this currency.
    BASE_CURRENCY = "settings.base_currency"


_STATUS: dict[SettingsError, int] = {
    SettingsError.MODULE_NOT_SWITCHABLE: 422,
    SettingsError.GROUP_SCOPE_REQUIRED: 403,
    SettingsError.SEQUENCE_RESET_LOCKED: 409,
    SettingsError.SEQUENCE_NUMBER_ISSUED: 409,
    SettingsError.SEQUENCE_GAPLESS: 409,
    SettingsError.BASE_CURRENCY: 409,
}


def settings_error(code: SettingsError, details: list[ErrorDetail] | None = None) -> AppError:
    return AppError(code, status_code=_STATUS[code], details=details)
