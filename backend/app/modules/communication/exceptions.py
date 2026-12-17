"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from enum import StrEnum

from app.core.exceptions import AppError


class CommunicationError(StrEnum):
    # People were told of it already, so it can't be for others instead.
    AUDIENCE_TOLD = "communication.audience_told"
    # The day it is shown until has passed.
    EXPIRED = "communication.expired"


def communication_error(code: CommunicationError) -> AppError:
    return AppError(code, status_code=409)
