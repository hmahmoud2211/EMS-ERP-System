"""Enumerations of the employee record, stored as varchar with CHECK constraints."""

from enum import StrEnum


class EmployeeStatus(StrEnum):
    """`suspended` is temporary, so the person is still employed. `left` ends the employment."""

    ACTIVE = "active"
    SUSPENDED = "suspended"
    LEFT = "left"


# Employees who are still employed: they keep their branch, department, team, and position in use.
CURRENT_STATUSES = (EmployeeStatus.ACTIVE, EmployeeStatus.SUSPENDED)
