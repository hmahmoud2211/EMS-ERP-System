"""The module's outbox events (D-087, D-100, D-101). Ids and days only, never anything about the
person. `services/notices.py` says whom each reminder tells."""

import uuid
from datetime import date
from typing import Final

from pydantic import BaseModel

from app.shared.services.outbox import EventType


class EmployeeOnboarded(BaseModel):
    employee_id: uuid.UUID


class LastDayNear(BaseModel):
    # The contract or certificate.
    record_id: uuid.UUID
    employee_id: uuid.UUID
    # The day the reminder is about: a new one is reminded of again.
    last_day: date


# Their record and first contract exist (Workflow D, step D1).
EMPLOYEE_ONBOARDED: Final = EventType("employees.employee.onboarded", EmployeeOnboarded)
CONTRACT_ENDING: Final = EventType("employees.contract.ending", LastDayNear)
PROBATION_ENDING: Final = EventType("employees.contract.probation_ending", LastDayNear)
CERTIFICATION_EXPIRING: Final = EventType("employees.certification.expiring", LastDayNear)
EVENT_TYPES: Final = (
    EMPLOYEE_ONBOARDED,
    CONTRACT_ENDING,
    PROBATION_ENDING,
    CERTIFICATION_EXPIRING,
)
