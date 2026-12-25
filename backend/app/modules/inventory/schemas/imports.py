"""Schemas for importing products from a file (D-174)."""

import uuid

from pydantic import Field

from app.modules.inventory.services.imports.columns import ProductColumn
from app.shared.schemas.base import RequestSchema, ResponseSchema
from app.shared.schemas.imports import ImportIssueBase


class ProductImportRequest(RequestSchema):
    file_id: uuid.UUID = Field(description="The caller's upload for `inventory.import`, a CSV file")


class ProductImportIssue(ImportIssueBase):
    column: ProductColumn | str | None = Field(
        description="The heading. One that isn't known is as the file has it"
    )


class ProductImportRead(ResponseSchema):
    """What the file has, whether or not it can be imported."""

    products: int


class ProductImportCheck(ProductImportRead):
    issue_count: int = Field(description="Zero: the file can be imported")
    issues: list[ProductImportIssue] = Field(description="The first hundred, by row")
