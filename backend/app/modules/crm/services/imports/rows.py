"""From the rows of a file of customers to the requests that the services take (D-132)."""

from collections.abc import Sequence
from dataclasses import dataclass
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
from app.shared.services.imports.parts import References, read_part
from app.shared.services.imports.problems import Issues

# Contacts, one for each row; checked and imported while the app waits.
MAX_ROWS: Final = 500
RULES: Final = sheet.SheetRules(
    CustomerColumn,
    REQUIRED_COLUMNS,
    MAX_ROWS,
    no_rows=ImportProblem.NO_CUSTOMERS,
    too_many_rows=ImportProblem.TOO_MANY_ROWS,
)

type Row = sheet.Row[CustomerColumn]
type Sheet = sheet.Sheet[CustomerColumn]
_NAMES: Final = {CustomerColumn.NAME_EN, CustomerColumn.NAME_AR}


@dataclass
class Entry:
    """A row as it is about to be added. A part that can't be read is None, and has an issue."""

    issues: Issues
    # The file's name for the customer, in any case. None: the row says nothing about whose it is.
    ref: str | None
    # The customer's first row: the one that adds it.
    first: bool
    customer: CustomerCreate | None
    contact: ContactCreate | None


def has_contact(row: Row) -> bool:
    return not CONTACT_COLUMNS.keys().isdisjoint(row.cells)


def read_rows(rows: Sequence[Row], references: References) -> list[Entry]:
    """In the file's order. Each customer's first contact is its primary one."""
    firsts: dict[str, int] = {}
    reached: set[str] = set()
    entries = []
    for row in rows:
        issues = Issues(row.line)
        cell = row.cells.get(CustomerColumn.CUSTOMER_REF)
        ref = None if cell is None else cell.casefold()
        first = ref is not None and ref not in firsts
        customer = None
        if ref is None:
            issues.add(ImportProblem.NO_REFERENCE, CustomerColumn.CUSTOMER_REF)
        elif first:
            firsts[ref] = row.line
            customer = _customer(row, references, issues)
        else:
            _check_later_row(row, firsts[ref], issues)
        contact = None
        if has_contact(row):
            contact = read_part(ContactCreate, row, CONTACT_COLUMNS, references, issues)
        if contact is not None and ref is not None and ref not in reached:
            reached.add(ref)
            contact = contact.model_copy(update={"is_primary": True})
        entries.append(Entry(issues, ref, first, customer, contact))
    return entries


def _customer(row: Row, references: References, issues: Issues) -> CustomerCreate | None:
    if not row.cells.keys() & _NAMES:
        issues.add(ImportProblem.NO_NAME, CustomerColumn.NAME_EN)
    customer = read_part(CustomerCreate, row, CUSTOMER_COLUMNS, references, issues)
    return customer if not issues else None


def _check_later_row(row: Row, first: int, issues: Issues) -> None:
    """Its details are on its first row, so that two rows never disagree about them."""
    for column in CUSTOMER_COLUMNS.keys() & row.cells.keys():
        issues.add(ImportProblem.DETAILS_ON_LATER_ROW, column, line=first)
    if not has_contact(row):
        issues.add(ImportProblem.NO_CONTACT, CustomerColumn.CONTACT_NAME)
