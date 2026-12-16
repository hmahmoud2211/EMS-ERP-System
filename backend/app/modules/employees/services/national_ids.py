"""National ID numbers, sealed by the application (SECURITY §8, D-100).

A sealed number opens only for the employee it was sealed for. It can't be searched, sorted, or
compared in the database.
"""

import logging
import uuid

from app.modules.employees.exceptions import EmployeesError, employees_error
from app.modules.employees.models import PersonalDetails
from app.shared.services.encryption import SealedValueError, SecretBox

logger = logging.getLogger("ems.employees")


def _context(employee_id: uuid.UUID) -> bytes:
    return b"employee_personal_details.national_id:" + employee_id.bytes


def seal_national_id(box: SecretBox, employee_id: uuid.UUID, number: str) -> bytes:
    return box.seal(number.encode(), _context(employee_id))


def open_national_id(box: SecretBox, details: PersonalDetails) -> str | None:
    """The number, or None if there is none. `409` when it can't be opened any more."""
    if details.national_id_sealed is None:
        return None
    try:
        return box.open(details.national_id_sealed, _context(details.employee_id)).decode()
    except SealedValueError as error:
        # The key is gone from DATA_ENCRYPTION_KEYS, or the value is damaged.
        extra = {"employee_id": str(details.employee_id)}
        logger.error("A national ID can't be opened", extra=extra)
        raise employees_error(EmployeesError.NATIONAL_ID_UNREADABLE) from error
