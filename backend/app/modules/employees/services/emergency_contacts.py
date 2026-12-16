"""Whom to call if something happens to an employee (D-100)."""

from typing import ClassVar

from app.modules.employees.models import EmergencyContact
from app.modules.employees.schemas.personal import MAX_EMERGENCY_CONTACTS
from app.modules.employees.services.parts import PartService


class EmergencyContactService(PartService[EmergencyContact]):
    model = EmergencyContact
    limit: ClassVar[int] = MAX_EMERGENCY_CONTACTS
