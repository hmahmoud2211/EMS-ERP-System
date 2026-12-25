"""The columns of a file of suppliers and their contacts (Q-013, D-174).

One row for each contact. Rows with the same `supplier_ref`, the file's own name for a supplier,
are the same supplier: its first row has its details, and every row may have a contact. There is no
column for a bank account, which somebody else approves (SoD-09), nor for the approved list.
"""

from collections.abc import Mapping
from enum import StrEnum
from typing import Final

from app.modules.procurement.models import SupplierCategory
from app.shared.services.imports.cells import (
    Column,
    as_code,
    as_codes,
    digits,
    read_whole_number,
    read_yes_or_no,
)


class SupplierColumn(StrEnum):
    """In the order the app suggests them."""

    SUPPLIER_REF = "supplier_ref"
    NAME_EN = "name_en"
    NAME_AR = "name_ar"
    CATEGORIES = "categories"
    TAX_REGISTRATION_NO = "tax_registration_no"
    COMMERCIAL_REGISTRATION_NO = "commercial_registration_no"
    EMAIL = "email"
    PHONE = "phone"
    WEBSITE = "website"
    COUNTRY = "country"
    CITY = "city"
    ADDRESS = "address"
    CURRENCY = "currency"
    PAYMENT_TERMS_DAYS = "payment_terms_days"
    PAYMENT_TERMS_NOTE = "payment_terms_note"
    LEAD_TIME_DAYS = "lead_time_days"
    NOTES = "notes"
    ALLOW_SAME_NAME = "allow_same_name"
    CONTACT_NAME = "contact_name"
    CONTACT_JOB_TITLE = "contact_job_title"
    CONTACT_EMAIL = "contact_email"
    CONTACT_PHONE = "contact_phone"
    CONTACT_MOBILE = "contact_mobile"


REQUIRED_COLUMNS: Final = (SupplierColumn.SUPPLIER_REF,)

SUPPLIER_COLUMNS: Final[Mapping[SupplierColumn, Column]] = {
    SupplierColumn.NAME_EN: Column("name_en"),
    SupplierColumn.NAME_AR: Column("name_ar"),
    # Several, in one cell.
    SupplierColumn.CATEGORIES: Column("category_ids", as_codes, SupplierCategory),
    SupplierColumn.TAX_REGISTRATION_NO: Column("tax_registration_no"),
    SupplierColumn.COMMERCIAL_REGISTRATION_NO: Column("commercial_registration_no"),
    SupplierColumn.EMAIL: Column("email"),
    SupplierColumn.PHONE: Column("phone", digits),
    SupplierColumn.WEBSITE: Column("website"),
    SupplierColumn.COUNTRY: Column("country_code", as_code),
    SupplierColumn.CITY: Column("city"),
    SupplierColumn.ADDRESS: Column("address"),
    SupplierColumn.CURRENCY: Column("currency_code", as_code),
    SupplierColumn.PAYMENT_TERMS_DAYS: Column("payment_terms_days", read_whole_number),
    SupplierColumn.PAYMENT_TERMS_NOTE: Column("payment_terms_note"),
    SupplierColumn.LEAD_TIME_DAYS: Column("lead_time_days", read_whole_number),
    SupplierColumn.NOTES: Column("notes"),
    SupplierColumn.ALLOW_SAME_NAME: Column("allow_same_name", read_yes_or_no),
}
# A row with any of these brings a contact.
CONTACT_COLUMNS: Final[Mapping[SupplierColumn, Column]] = {
    SupplierColumn.CONTACT_NAME: Column("name"),
    SupplierColumn.CONTACT_JOB_TITLE: Column("job_title"),
    SupplierColumn.CONTACT_EMAIL: Column("email"),
    SupplierColumn.CONTACT_PHONE: Column("phone", digits),
    SupplierColumn.CONTACT_MOBILE: Column("mobile", digits),
}
