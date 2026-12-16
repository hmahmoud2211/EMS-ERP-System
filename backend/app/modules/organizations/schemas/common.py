"""Fields every structure record returns, and the summaries embedded in related records."""

import uuid
from datetime import datetime

from app.modules.organizations.enums import RecordStatus
from app.shared.schemas.base import ResponseSchema


class StructureRead(ResponseSchema):
    id: uuid.UUID
    code: str
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime


class OrganizationSummary(ResponseSchema):
    id: uuid.UUID
    code: str
    legal_name_en: str | None
    legal_name_ar: str | None


class BranchSummary(ResponseSchema):
    id: uuid.UUID
    code: str
    name_en: str | None
    name_ar: str | None


class BusinessLocationSummary(ResponseSchema):
    id: uuid.UUID
    code: str
    name_en: str | None
    name_ar: str | None


class DepartmentSummary(ResponseSchema):
    id: uuid.UUID
    code: str
    name_en: str | None
    name_ar: str | None


class CostCenterSummary(ResponseSchema):
    id: uuid.UUID
    code: str
    name_en: str | None
    name_ar: str | None


class TeamSummary(ResponseSchema):
    id: uuid.UUID
    code: str
    name_en: str | None
    name_ar: str | None


class JobPositionSummary(ResponseSchema):
    id: uuid.UUID
    code: str
    title_en: str | None
    title_ar: str | None
