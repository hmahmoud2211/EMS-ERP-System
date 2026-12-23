"""Schemas for importing employees from a file (D-112, D-132)."""

import uuid

from pydantic import Field

from app.modules.employees.services.imports.columns import ImportColumn
from app.shared.schemas.base import RequestSchema, ResponseSchema
from app.shared.schemas.imports import ImportIssueBase


class EmployeeImportRequest(RequestSchema):
    file_id: uuid.UUID = Field(description="The caller's upload for `employees.import`, a CSV file")


class ImportIssue(ImportIssueBase):
    column: ImportColumn | str | None = Field(
        description="The heading. One that isn't known is as the file has it"
    )


class EmployeeImportRead(ResponseSchema):
    """What the file has, whether or not it can be imported."""

    employees: int
    contracts: int


class EmployeeImportCheck(EmployeeImportRead):
    issue_count: int = Field(description="Zero: the file can be imported")
    issues: list[ImportIssue] = Field(description="The first hundred, by row")
