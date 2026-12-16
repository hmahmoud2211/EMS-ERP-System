"""Enumerations of the employee record, stored as varchar with CHECK constraints."""

from enum import StrEnum


class EmployeeStatus(StrEnum):
    """`suspended` is temporary, so the person is still employed. `left` ends the employment."""

    ACTIVE = "active"
    SUSPENDED = "suspended"
    LEFT = "left"


# Employees who are still employed: they keep their branch, department, team, and position in use.
CURRENT_STATUSES = (EmployeeStatus.ACTIVE, EmployeeStatus.SUSPENDED)


class Gender(StrEnum):
    FEMALE = "female"
    MALE = "male"


class MaritalStatus(StrEnum):
    SINGLE = "single"
    MARRIED = "married"
    DIVORCED = "divorced"
    WIDOWED = "widowed"


class Relationship(StrEnum):
    """Who an emergency contact is to the employee."""

    SPOUSE = "spouse"
    PARENT = "parent"
    CHILD = "child"
    SIBLING = "sibling"
    RELATIVE = "relative"
    FRIEND = "friend"
    OTHER = "other"


class QualificationLevel(StrEnum):
    SECONDARY = "secondary"
    DIPLOMA = "diploma"
    BACHELOR = "bachelor"
    MASTER = "master"
    DOCTORATE = "doctorate"
    OTHER = "other"


class SkillKind(StrEnum):
    """A field of engineering, such as SCADA, or something one can do, such as ladder logic."""

    SPECIALIZATION = "specialization"
    SKILL = "skill"


class SkillLevel(StrEnum):
    BASIC = "basic"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


class AccountNumberType(StrEnum):
    IBAN = "iban"
    # The bank's own number, where there is no IBAN.
    LOCAL = "local"
