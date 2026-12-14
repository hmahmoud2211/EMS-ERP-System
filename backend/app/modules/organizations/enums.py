"""Enumerations of the organization structure, stored as varchar with CHECK constraints."""

from enum import StrEnum


class RecordStatus(StrEnum):
    """Structure records are deactivated rather than deleted once they are in use."""

    ACTIVE = "active"
    INACTIVE = "inactive"


class OrganizationLocale(StrEnum):
    """An organization's default language. Matches app.core.i18n.SUPPORTED_LOCALES."""

    EN = "en"
    AR = "ar"
