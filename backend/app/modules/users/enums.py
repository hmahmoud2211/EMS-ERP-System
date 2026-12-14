"""Allowlisted values of user accounts (DATABASE_SCHEMA §4)."""

from enum import StrEnum


class UserType(StrEnum):
    INTERNAL = "internal"
    EXTERNAL_CUSTOMER = "external_customer"
    EXTERNAL_SUPPLIER = "external_supplier"
    SERVICE = "service"


class UserStatus(StrEnum):
    """A temporary lock is not a status: it is `locked_until`, and it ends by itself (D-063)."""

    ACTIVE = "active"
    SUSPENDED = "suspended"


class MfaFactorType(StrEnum):
    TOTP = "totp"


class Locale(StrEnum):
    AR = "ar"
    EN = "en"
