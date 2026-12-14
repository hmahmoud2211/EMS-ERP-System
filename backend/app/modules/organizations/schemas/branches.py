"""Schemas for branches (business locations of an organization)."""

from typing import ClassVar

from app.modules.organizations.enums import RecordStatus
from app.modules.organizations.schemas.common import BranchSummary, StructureRead
from app.shared.schemas.base import RequestSchema, UpdateSchema
from app.shared.schemas.fields import Address, Code, CountryCode, Email, Name, Phone, ShortText


class BranchCreate(RequestSchema):
    """At least one name is required. `country_code` defaults to the organization's country."""

    code: Code
    name_en: Name | None = None
    name_ar: Name | None = None
    address_line: Address | None = None
    city: ShortText | None = None
    region: ShortText | None = None
    country_code: CountryCode | None = None
    phone: Phone | None = None
    email: Email | None = None
    is_headquarters: bool = False


class BranchUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"code", "country_code", "is_headquarters"})

    code: Code | None = None
    name_en: Name | None = None
    name_ar: Name | None = None
    address_line: Address | None = None
    city: ShortText | None = None
    region: ShortText | None = None
    country_code: CountryCode | None = None
    phone: Phone | None = None
    email: Email | None = None
    is_headquarters: bool | None = None


class BranchListItem(BranchSummary):
    city: str | None
    country_code: str
    is_headquarters: bool
    status: RecordStatus
    version: int


class BranchRead(StructureRead):
    name_en: str | None
    name_ar: str | None
    address_line: str | None
    city: str | None
    region: str | None
    country_code: str
    phone: str | None
    email: str | None
    is_headquarters: bool
