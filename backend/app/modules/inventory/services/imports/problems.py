"""What is wrong with a file of products, beyond what any file may have (D-174)."""

from enum import StrEnum


class ImportProblem(StrEnum):
    """Beside the shared ones (`imports.*`), the field codes, and the module's own error codes."""

    # Of the whole file, in words that say it holds products.
    TOO_LARGE = "inventory.import.too_large"
    NO_PRODUCTS = "inventory.import.no_products"
    TOO_MANY_ROWS = "inventory.import.too_many_rows"
    # Of a row.
    NO_NAME = "inventory.import.no_name"
    # Of a cell: a spreadsheet wrote 6.223E+12 for a long number, and its last digits are gone.
    ROUNDED_NUMBER = "inventory.import.rounded_number"
