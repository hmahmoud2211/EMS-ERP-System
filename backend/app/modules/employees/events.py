"""The module's outbox events (D-087, D-100). Ids only, never anything about the person."""

import uuid
from typing import Final

from pydantic import BaseModel

from app.shared.services.outbox import EventType


class EmployeeOnboarded(BaseModel):
    employee_id: uuid.UUID


# Their record and first contract exist (Workflow D, step D1).
EMPLOYEE_ONBOARDED: Final = EventType("employees.employee.onboarded", EmployeeOnboarded)
EVENT_TYPES: Final = (EMPLOYEE_ONBOARDED,)
