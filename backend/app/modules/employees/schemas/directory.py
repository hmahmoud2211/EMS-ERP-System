"""Schemas for the employee directory, which every internal user may read (PERMISSIONS §4.1).

They carry the basic fields only: names, department, position, and work contacts. The directory
lists active employees only.
"""

import uuid

from app.modules.organizations.interface import DepartmentSummary, JobPositionSummary
from app.shared.schemas.base import ResponseSchema


class DirectoryEntry(ResponseSchema):
    id: uuid.UUID
    # Their account, to invite them to an event or delegate an approval to them. Null without one.
    user_id: uuid.UUID | None
    # `/files/{photo_file_id}/download-url` gives it.
    photo_file_id: uuid.UUID | None
    full_name_en: str | None
    full_name_ar: str | None
    work_email: str | None
    work_phone: str | None
    department: DepartmentSummary
    job_position: JobPositionSummary | None


class ReportingLine(ResponseSchema):
    """`managers` runs up the chain, nearest first, and stops at the first one who isn't active."""

    employee: DirectoryEntry
    managers: list[DirectoryEntry]
    direct_reports: list[DirectoryEntry]
