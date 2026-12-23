"""Schemas for importing customers and their contacts from a file (D-132)."""

import uuid

from pydantic import Field

from app.modules.crm.services.imports.columns import CustomerColumn
from app.shared.schemas.base import RequestSchema, ResponseSchema
from app.shared.schemas.imports import ImportIssueBase


class CustomerImportRequest(RequestSchema):
    file_id: uuid.UUID = Field(description="The caller's upload for `crm.import`, a CSV file")


class CustomerImportIssue(ImportIssueBase):
    column: CustomerColumn | str | None = Field(
        description="The heading. One that isn't known is as the file has it"
    )


class CustomerImportRead(ResponseSchema):
    """What the file has, whether or not it can be imported."""

    customers: int
    contacts: int


class CustomerImportCheck(CustomerImportRead):
    issue_count: int = Field(description="Zero: the file can be imported")
    issues: list[CustomerImportIssue] = Field(description="The first hundred, by row")
