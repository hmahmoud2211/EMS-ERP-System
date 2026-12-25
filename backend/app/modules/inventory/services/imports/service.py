"""Importing products from a CSV file (Q-013, D-174).

The check adds every row the way the import does, through the product's own service, and takes it
all back. The import is all or nothing: with any problem, nothing is written.
"""

import uuid
from dataclasses import dataclass
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.core.permissions import AccessContext
from app.integrations.object_storage import ObjectStorage
from app.modules.inventory.exceptions import InventoryError, inventory_error
from app.modules.inventory.permissions import MODULE_ID
from app.modules.inventory.schemas.products import ProductCreate
from app.modules.inventory.services.imports.columns import (
    COLUMNS,
    FIELDS,
    REQUIRED_COLUMNS,
    ProductColumn,
)
from app.modules.inventory.services.imports.problems import ImportProblem
from app.modules.inventory.services.products import ProductService
from app.shared.models.files import StoredFile
from app.shared.services.files.kinds import CSV, FilePurpose
from app.shared.services.files.reading import done_with
from app.shared.services.imports import sheet
from app.shared.services.imports.parts import References, read_part
from app.shared.services.imports.problems import Issues
from app.shared.services.imports.references import find_by_code
from app.shared.services.imports.uploads import (
    ImportFile,
    ImportFindings,
    by_row,
    read_upload,
    rehearse,
)
from app.shared.services.records import organization_wide_scope

# Checked and imported while the app waits.
MAX_ROWS: Final = 500
RULES: Final = sheet.SheetRules(
    ProductColumn,
    REQUIRED_COLUMNS,
    MAX_ROWS,
    no_rows=ImportProblem.NO_PRODUCTS,
    too_many_rows=ImportProblem.TOO_MANY_ROWS,
)
IMPORT: Final = FilePurpose(f"{MODULE_ID}.import", (CSV,))
FILE: Final = ImportFile(IMPORT, RULES, too_large=ImportProblem.TOO_LARGE)
_NAMES: Final = {ProductColumn.NAME_EN, ProductColumn.NAME_AR}

type Row = sheet.Row[ProductColumn]
type Sheet = sheet.Sheet[ProductColumn]


@dataclass(frozen=True, slots=True)
class ImportOutcome(ImportFindings):
    products: int = 0


class ProductImportService:
    def __init__(
        self, session: AsyncSession, access: AccessContext, storage: ObjectStorage
    ) -> None:
        self.session = session
        self.access = access
        self.storage = storage
        self.products = ProductService(session, access)

    async def check(self, file_id: uuid.UUID) -> ImportOutcome:
        _, content = await self._read(file_id)
        return await rehearse(self.session, lambda: self._add(content))

    async def run(self, file_id: uuid.UUID) -> ImportOutcome:
        file, content = await self._read(file_id)
        outcome = await self._add(content)
        if outcome.all_issues:
            raise inventory_error(InventoryError.IMPORT_HAS_PROBLEMS)
        done_with(file)
        await self.session.commit()
        return outcome

    async def _read(self, file_id: uuid.UUID) -> tuple[StoredFile, Sheet]:
        # Said once, rather than of every row.
        organization_wide_scope(self.access)
        uploader = (self.access.organization_id, self.access.principal.user_id)
        return await read_upload(self.session, self.storage, uploader, file_id, FILE)

    async def _add(self, content: Sheet) -> ImportOutcome:
        """In the caller's transaction."""
        if not content.rows:
            return ImportOutcome(all_issues=list(content.issues))
        references = await find_by_code(
            self.session, self.access.organization_id, content.rows, COLUMNS
        )
        found = [await self._add_row(row, references) for row in content.rows]
        return ImportOutcome(products=len(content.rows), all_issues=by_row(found))

    async def _add_row(self, row: Row, references: References) -> Issues:
        issues = Issues(row.line)
        if not row.cells.keys() & _NAMES:
            issues.add(ImportProblem.NO_NAME, ProductColumn.NAME_EN)
        product = read_part(ProductCreate, row, COLUMNS, references, issues)
        if product is None or issues:
            return issues
        try:
            async with self.session.begin_nested():
                await self.products.add(product)
        except AppError as error:
            issues.add_error(error, FIELDS)
        return issues
