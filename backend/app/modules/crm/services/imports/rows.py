"""What a file of customers holds: the customers, and a row for each of their contacts (D-132)."""

from typing import Final

from app.modules.crm.schemas.contacts import ContactCreate
from app.modules.crm.schemas.customers import CustomerCreate
from app.modules.crm.services.imports.columns import (
    CONTACT_COLUMNS,
    CUSTOMER_COLUMNS,
    REQUIRED_COLUMNS,
    CustomerColumn,
)
from app.modules.crm.services.imports.problems import ImportProblem
from app.shared.services.imports import sheet
from app.shared.services.imports.parties import PartyFile, PartyProblems

# Contacts, one for each row; checked and imported while the app waits.
MAX_ROWS: Final = 500
RULES: Final = sheet.SheetRules(
    CustomerColumn,
    REQUIRED_COLUMNS,
    MAX_ROWS,
    no_rows=ImportProblem.NO_CUSTOMERS,
    too_many_rows=ImportProblem.TOO_MANY_ROWS,
)
CUSTOMERS: Final = PartyFile(
    CustomerCreate,
    ContactCreate,
    CUSTOMER_COLUMNS,
    CONTACT_COLUMNS,
    reference=CustomerColumn.CUSTOMER_REF,
    names=(CustomerColumn.NAME_EN, CustomerColumn.NAME_AR),
    contact_name=CustomerColumn.CONTACT_NAME,
    problems=PartyProblems(
        no_reference=ImportProblem.NO_REFERENCE,
        no_name=ImportProblem.NO_NAME,
        details_on_later_row=ImportProblem.DETAILS_ON_LATER_ROW,
        no_contact=ImportProblem.NO_CONTACT,
    ),
)

type Row = sheet.Row[CustomerColumn]
type Sheet = sheet.Sheet[CustomerColumn]
