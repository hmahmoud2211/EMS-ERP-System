"""Schemas for importing employees from a file (D-112)."""

import uuid

from pydantic import Field

from app.modules.employees.services.imports.columns import ImportColumn
from app.shared.schemas.base import RequestSchema, ResponseSchema


class EmployeeImportRequest(RequestSchema):
    file_id: uuid.UUID = Field(description="The caller's upload for `employees.import`, a CSV file")


class ImportIssue(ResponseSchema):
    line: int | None = Field(
        description="The row of the sheet, where the headings are row 1. Null: the whole file"
    )
    column: ImportColumn | str | None = Field(
        description="The heading. One that isn't known is as the file has it"
    )
    code: str = Field(description="A field code, or one of `employees.*`")
    message: str = Field(description="In the language of the request, for whoever filled it in")


class EmployeeImportRead(ResponseSchema):
    """What the file has, whether or not it can be imported."""

    employees: int
    contracts: int


class EmployeeImportCheck(EmployeeImportRead):
    issue_count: int = Field(description="Zero: the file can be imported")
    issues: list[ImportIssue] = Field(description="The first hundred, by row")
