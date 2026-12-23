"""What is wrong with a file of customers, beyond what any file may have (D-132)."""

from enum import StrEnum


class ImportProblem(StrEnum):
    """Beside the shared ones (`imports.*`), the field codes, and the module's own error codes."""

    # Of the whole file, in words that say it holds customers.
    TOO_LARGE = "crm.import.too_large"
    NO_CUSTOMERS = "crm.import.no_customers"
    TOO_MANY_ROWS = "crm.import.too_many_rows"
    # Of a row.
    NO_REFERENCE = "crm.import.no_reference"
    NO_NAME = "crm.import.no_name"
    DETAILS_ON_LATER_ROW = "crm.import.details_on_later_row"
    NO_CONTACT = "crm.import.no_contact"
