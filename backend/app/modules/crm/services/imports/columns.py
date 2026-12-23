"""The columns of a file of customers and their contacts (Q-013, D-132).

One row for each contact. Rows with the same `customer_ref`, the file's own name for a customer,
are the same customer: its first row has its details, and every row may have a contact.
"""

from collections.abc import Mapping
from enum import StrEnum
from typing import Final

from app.modules.crm.models.catalogs import CustomerSegment
from app.shared.services.imports.cells import (
    Column,
    as_code,
    as_word,
    by_field,
    digits,
    read_yes_or_no,
)
from app.shared.services.imports.problems import ImportProblem


class CustomerColumn(StrEnum):
    """In the order the app suggests them."""

    CUSTOMER_REF = "customer_ref"
    KIND = "kind"
    NAME_EN = "name_en"
    NAME_AR = "name_ar"
    SEGMENT = "segment"
    TAX_REGISTRATION_NO = "tax_registration_no"
    COMMERCIAL_REGISTRATION_NO = "commercial_registration_no"
    EMAIL = "email"
    PHONE = "phone"
    WEBSITE = "website"
    COUNTRY = "country"
    CITY = "city"
    ADDRESS = "address"
    CURRENCY = "currency"
    NOTES = "notes"
    ALLOW_SAME_NAME = "allow_same_name"
    CONTACT_NAME = "contact_name"
    CONTACT_JOB_TITLE = "contact_job_title"
    CONTACT_EMAIL = "contact_email"
    CONTACT_PHONE = "contact_phone"
    CONTACT_MOBILE = "contact_mobile"


REQUIRED_COLUMNS: Final = (CustomerColumn.CUSTOMER_REF,)

CUSTOMER_COLUMNS: Final[Mapping[CustomerColumn, Column]] = {
    CustomerColumn.KIND: Column("kind", as_word),
    CustomerColumn.NAME_EN: Column("name_en"),
    CustomerColumn.NAME_AR: Column("name_ar"),
    # By its name in either language: segments have no code.
    CustomerColumn.SEGMENT: Column(
        "segment_id", as_word, CustomerSegment, ImportProblem.UNKNOWN_NAME
    ),
    CustomerColumn.TAX_REGISTRATION_NO: Column("tax_registration_no"),
    CustomerColumn.COMMERCIAL_REGISTRATION_NO: Column("commercial_registration_no"),
    CustomerColumn.EMAIL: Column("email"),
    CustomerColumn.PHONE: Column("phone", digits),
    CustomerColumn.WEBSITE: Column("website"),
    CustomerColumn.COUNTRY: Column("country_code", as_code),
    CustomerColumn.CITY: Column("city"),
    CustomerColumn.ADDRESS: Column("address"),
    CustomerColumn.CURRENCY: Column("currency_code", as_code),
    CustomerColumn.NOTES: Column("notes"),
    CustomerColumn.ALLOW_SAME_NAME: Column("allow_same_name", read_yes_or_no),
}
# A row with any of these brings a contact.
CONTACT_COLUMNS: Final[Mapping[CustomerColumn, Column]] = {
    CustomerColumn.CONTACT_NAME: Column("name"),
    CustomerColumn.CONTACT_JOB_TITLE: Column("job_title"),
    CustomerColumn.CONTACT_EMAIL: Column("email"),
    CustomerColumn.CONTACT_PHONE: Column("phone", digits),
    CustomerColumn.CONTACT_MOBILE: Column("mobile", digits),
}

# Where the services' problems go. A name already kept is the English name's, or the Arabic's.
CUSTOMER_FIELDS: Final = {**by_field(CUSTOMER_COLUMNS), "name": CustomerColumn.NAME_EN.value}
CONTACT_FIELDS: Final = by_field(CONTACT_COLUMNS)
