"""Schemas for warehouses and their bins (D-162)."""

import uuid
from datetime import datetime
from typing import ClassVar

from pydantic import Field

from app.modules.organizations.interface import BranchSummary, RecordStatus
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Address, Code, Name


class WarehouseCreate(RequestSchema):
    """At least one name is required. It gets a first bin, `MAIN`."""

    code: Code
    name_en: Name | None = None
    name_ar: Name | None = None
    branch_id: uuid.UUID = Field(description="It never changes")
    address: Address | None = None


class WarehouseUpdate(UpdateSchema):
    """A warehouse stays with its branch: another branch's is another warehouse."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"code"})

    code: Code | None = None
    name_en: Name | None = None
    name_ar: Name | None = None
    address: Address | None = None


class WarehouseSummary(ResponseSchema):
    id: uuid.UUID
    code: str
    name_en: str | None
    name_ar: str | None


class WarehouseRead(WarehouseSummary):
    branch: BranchSummary
    address: str | None
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime


class StorageLocationCreate(RequestSchema):
    warehouse_id: uuid.UUID = Field(description="It never changes")
    code: Code = Field(description="As on its label, unique in the warehouse")
    name_en: Name | None = None
    name_ar: Name | None = None
    holds_damaged: bool = Field(
        default=False,
        description="What is in it can't be used: neither issued nor reserved. It never changes",
    )


class StorageLocationUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"code"})

    code: Code | None = None
    name_en: Name | None = None
    name_ar: Name | None = None


class StorageLocationSummary(ResponseSchema):
    id: uuid.UUID
    code: str
    name_en: str | None
    name_ar: str | None
    holds_damaged: bool


class StorageLocationRead(StorageLocationSummary):
    warehouse: WarehouseSummary
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime
