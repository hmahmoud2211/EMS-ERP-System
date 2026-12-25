"""Importing suppliers and their contacts from a CSV file (Q-013, D-174).

The check adds every row the way the import does, through the same services, and takes it all back.
The import is all or nothing: with any problem, nothing is written. Whoever may add a supplier may
import them. They come in unreviewed, like one that is entered on the form.
"""

import uuid
from dataclasses import dataclass
from typing import Final

from app.integrations.object_storage import ObjectStorage
from app.modules.procurement.exceptions import ProcurementError, procurement_error
from app.modules.procurement.permissions import MODULE_ID
from app.modules.procurement.schemas.contacts import SupplierContactCreate
from app.modules.procurement.schemas.suppliers import SupplierCreate
from app.modules.procurement.services.contacts import SupplierContactService
from app.modules.procurement.services.desk import SupplierDesk
from app.modules.procurement.services.imports.columns import (
    SUPPLIER_COLUMNS,
)
from app.modules.procurement.services.imports.problems import ImportProblem
from app.modules.procurement.services.imports.rows import RULES, SUPPLIERS, Sheet
from app.modules.procurement.services.suppliers import SupplierService
from app.shared.models.files import StoredFile
from app.shared.services.files.kinds import CSV, FilePurpose
from app.shared.services.files.reading import done_with
from app.shared.services.imports.parties import PartyAdder, read_parties
from app.shared.services.imports.references import find_by_code
from app.shared.services.imports.uploads import (
    ImportFile,
    ImportFindings,
    by_row,
    read_upload,
    rehearse,
)
from app.shared.services.records import organization_wide_scope

IMPORT: Final = FilePurpose(f"{MODULE_ID}.import", (CSV,))
FILE: Final = ImportFile(IMPORT, RULES, too_large=ImportProblem.TOO_LARGE)


@dataclass(frozen=True, slots=True)
class ImportOutcome(ImportFindings):
    suppliers: int = 0
    contacts: int = 0


class SupplierImportService:
    def __init__(self, desk: SupplierDesk, storage: ObjectStorage) -> None:
        self.desk = desk
        self.session = desk.session
        self.storage = storage
        self.suppliers = SupplierService(desk)
        self.contacts = SupplierContactService(desk)

    async def check(self, file_id: uuid.UUID) -> ImportOutcome:
        _, sheet = await self._read(file_id)
        return await rehearse(self.session, lambda: self._add(sheet))

    async def run(self, file_id: uuid.UUID) -> ImportOutcome:
        file, sheet = await self._read(file_id)
        outcome = await self._add(sheet)
        if outcome.all_issues:
            raise procurement_error(ProcurementError.IMPORT_HAS_PROBLEMS)
        done_with(file)
        await self.session.commit()
        return outcome

    async def _read(self, file_id: uuid.UUID) -> tuple[StoredFile, Sheet]:
        # Said once, rather than of every row.
        organization_wide_scope(self.desk.access)
        uploader = (self.desk.organization_id, self.desk.user_id)
        return await read_upload(self.session, self.storage, uploader, file_id, FILE)

    async def _add(self, sheet: Sheet) -> ImportOutcome:
        """In the caller's transaction."""
        if not sheet.rows:
            return ImportOutcome(all_issues=list(sheet.issues))
        references = await find_by_code(
            self.session, self.desk.organization_id, sheet.rows, SUPPLIER_COLUMNS
        )
        entries = read_parties(sheet.rows, SUPPLIERS, references)
        adder = PartyAdder(self.session, SUPPLIERS, self._add_supplier, self._add_contact)
        for entry in entries:
            await adder.add(entry)
        return ImportOutcome(
            suppliers=sum(entry.first for entry in entries),
            contacts=sum(entry.contact is not None for entry in entries),
            all_issues=by_row(entry.issues for entry in entries),
        )

    async def _add_supplier(self, payload: SupplierCreate) -> uuid.UUID:
        return (await self.suppliers.add(payload)).id

    async def _add_contact(self, supplier_id: uuid.UUID, payload: SupplierContactCreate) -> object:
        return await self.contacts.add(supplier_id, payload)
