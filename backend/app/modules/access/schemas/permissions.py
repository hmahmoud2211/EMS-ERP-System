"""Schemas for the permission catalogue (`access.permissions.view`)."""

import uuid

from app.shared.schemas.base import ResponseSchema


class PermissionRead(ResponseSchema):
    id: uuid.UUID
    code: str
    module_id: str
    resource: str | None
    action: str
    description_en: str
    description_ar: str
    is_sensitive: bool
    # False when a data scope means nothing for the permission (PERMISSIONS §2).
    scope_applicable: bool
