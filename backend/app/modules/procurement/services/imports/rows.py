"""What a file of suppliers holds: the suppliers, and a row for each of their contacts (D-174)."""

from typing import Final

from app.modules.procurement.schemas.contacts import SupplierContactCreate
from app.modules.procurement.schemas.suppliers import SupplierCreate
from app.modules.procurement.services.imports.columns import (
    CONTACT_COLUMNS,
    REQUIRED_COLUMNS,
    SUPPLIER_COLUMNS,
    SupplierColumn,
)
from app.modules.procurement.services.imports.problems import ImportProblem
from app.shared.services.imports import sheet
from app.shared.services.imports.parties import PartyFile, PartyProblems

# Contacts, one for each row; checked and imported while the app waits.
MAX_ROWS: Final = 500
RULES: Final = sheet.SheetRules(
    SupplierColumn,
    REQUIRED_COLUMNS,
    MAX_ROWS,
    no_rows=ImportProblem.NO_SUPPLIERS,
    too_many_rows=ImportProblem.TOO_MANY_ROWS,
)
SUPPLIERS: Final = PartyFile(
    SupplierCreate,
    SupplierContactCreate,
    SUPPLIER_COLUMNS,
    CONTACT_COLUMNS,
    reference=SupplierColumn.SUPPLIER_REF,
    names=(SupplierColumn.NAME_EN, SupplierColumn.NAME_AR),
    contact_name=SupplierColumn.CONTACT_NAME,
    problems=PartyProblems(
        no_reference=ImportProblem.NO_REFERENCE,
        no_name=ImportProblem.NO_NAME,
        details_on_later_row=ImportProblem.DETAILS_ON_LATER_ROW,
        no_contact=ImportProblem.NO_CONTACT,
    ),
)

type Row = sheet.Row[SupplierColumn]
type Sheet = sheet.Sheet[SupplierColumn]
