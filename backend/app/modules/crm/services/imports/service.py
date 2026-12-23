"""Importing customers and their contacts from a CSV file (Q-013, D-132).

The check adds every row the way the import does, through the same services, and takes it all back.
The import is all or nothing: with any problem, nothing is written. Whoever may add a customer may
import them, and is their account manager.
"""

import uuid
from dataclasses import dataclass, field
from typing import Final

from app.core.exceptions import AppError
from app.integrations.object_storage import ObjectStorage
from app.modules.crm.exceptions import CrmError, crm_error
from app.modules.crm.models.customers import Customer
from app.modules.crm.permissions import MODULE_ID
from app.modules.crm.services.access import CrmDesk
from app.modules.crm.services.contacts import ContactService
from app.modules.crm.services.customers import CustomerService
from app.modules.crm.services.imports.columns import CONTACT_FIELDS, CUSTOMER_FIELDS
from app.modules.crm.services.imports.problems import ImportProblem
from app.modules.crm.services.imports.references import find_references
from app.modules.crm.services.imports.rows import RULES, Entry, Sheet, read_rows
from app.shared.models.files import StoredFile
from app.shared.services.files.kinds import CSV, FilePurpose
from app.shared.services.files.reading import done_with
from app.shared.services.imports.problems import MAX_ISSUES, Issue
from app.shared.services.imports.uploads import ImportFile, by_row, read_upload, rehearse

IMPORT: Final = FilePurpose(f"{MODULE_ID}.import", (CSV,))
FILE: Final = ImportFile(IMPORT, RULES, too_large=ImportProblem.TOO_LARGE)


@dataclass(frozen=True, slots=True)
class ImportOutcome:
    customers: int = 0
    contacts: int = 0
    # By row.
    all_issues: list[Issue] = field(default_factory=list)

    @property
    def issue_count(self) -> int:
        return len(self.all_issues)

    @property
    def issues(self) -> list[Issue]:
        return self.all_issues[:MAX_ISSUES]


class CustomerImportService:
    def __init__(self, desk: CrmDesk, storage: ObjectStorage) -> None:
        self.desk = desk
        self.session = desk.session
        self.storage = storage
        self.customers = CustomerService(desk)
        self.contacts = ContactService(desk)

    async def check(self, file_id: uuid.UUID) -> ImportOutcome:
        _, sheet = await self._read(file_id)
        return await rehearse(self.session, lambda: self._add(sheet))

    async def run(self, file_id: uuid.UUID) -> ImportOutcome:
        file, sheet = await self._read(file_id)
        outcome = await self._add(sheet)
        if outcome.all_issues:
            raise crm_error(CrmError.IMPORT_HAS_PROBLEMS)
        done_with(file)
        await self.session.commit()
        return outcome

    async def _read(self, file_id: uuid.UUID) -> tuple[StoredFile, Sheet]:
        uploader = (self.desk.organization_id, self.desk.user_id)
        return await read_upload(self.session, self.storage, uploader, file_id, FILE)

    async def _add(self, sheet: Sheet) -> ImportOutcome:
        """In the caller's transaction."""
        if not sheet.rows:
            return ImportOutcome(all_issues=list(sheet.issues))
        references = await find_references(self.session, self.desk.organization_id, sheet.rows)
        entries = read_rows(sheet.rows, references)
        added: dict[str, Customer | None] = {}
        for entry in entries:
            await self._add_entry(entry, added)
        return ImportOutcome(
            customers=sum(entry.first for entry in entries),
            contacts=sum(entry.contact is not None for entry in entries),
            all_issues=by_row(entry.issues for entry in entries),
        )

    async def _add_entry(self, entry: Entry, added: dict[str, Customer | None]) -> None:
        """A customer whose own row has a problem gets none of its contacts, so that the problem
        is reported once."""
        if entry.ref is None:
            return
        if entry.first:
            added[entry.ref] = await self._add_customer(entry)
        customer = added.get(entry.ref)
        if customer is None or entry.contact is None:
            return
        try:
            async with self.session.begin_nested():
                await self.contacts.add(customer, entry.contact)
        except AppError as error:
            entry.issues.add_error(error, CONTACT_FIELDS)

    async def _add_customer(self, entry: Entry) -> Customer | None:
        if entry.customer is None:
            return None
        try:
            async with self.session.begin_nested():
                return await self.customers.add(entry.customer)
        except AppError as error:
            entry.issues.add_error(error, CUSTOMER_FIELDS)
            return None
