"""Schemas for importing suppliers and their contacts from a file (D-174)."""

import uuid

from pydantic import Field

from app.modules.procurement.services.imports.columns import SupplierColumn
from app.shared.schemas.base import RequestSchema, ResponseSchema
from app.shared.schemas.imports import ImportIssueBase


class SupplierImportRequest(RequestSchema):
    file_id: uuid.UUID = Field(
        description="The caller's upload for `procurement.import`, a CSV file"
    )


class SupplierImportIssue(ImportIssueBase):
    column: SupplierColumn | str | None = Field(
        description="The heading. One that isn't known is as the file has it"
    )


class SupplierImportRead(ResponseSchema):
    """What the file has, whether or not it can be imported."""

    suppliers: int
    contacts: int


class SupplierImportCheck(SupplierImportRead):
    issue_count: int = Field(description="Zero: the file can be imported")
    issues: list[SupplierImportIssue] = Field(description="The first hundred, by row")
