"""What is wrong with a file of suppliers, beyond what any file may have (D-174)."""

from enum import StrEnum


class ImportProblem(StrEnum):
    """Beside the shared ones (`imports.*`), the field codes, and the module's own error codes."""

    # Of the whole file, in words that say it holds suppliers.
    TOO_LARGE = "procurement.import.too_large"
    NO_SUPPLIERS = "procurement.import.no_suppliers"
    TOO_MANY_ROWS = "procurement.import.too_many_rows"
    # Of a row.
    NO_REFERENCE = "procurement.import.no_reference"
    NO_NAME = "procurement.import.no_name"
    DETAILS_ON_LATER_ROW = "procurement.import.details_on_later_row"
    NO_CONTACT = "procurement.import.no_contact"
