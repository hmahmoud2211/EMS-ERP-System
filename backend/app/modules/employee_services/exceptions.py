"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from enum import StrEnum

from app.core.exceptions import AppError


class ServiceError(StrEnum):
    # Nobody does what they asked for themselves.
    OWN_ORDER = "employee_services.own_order"


def service_error(code: ServiceError) -> AppError:
    return AppError(code, status_code=403)
