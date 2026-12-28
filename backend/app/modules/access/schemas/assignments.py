"""Schemas for role assignments (`access.assignments.*`, PERMISSIONS §1)."""

import uuid
from datetime import date, datetime

from app.modules.access.enums import AssignmentScope
from app.modules.access.schemas.roles import RoleSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema


class AssignmentCreate(RequestSchema):
    """Gives `user_id` the role in the active organization, or in one of its branches,
    departments, or projects (`scope_id`, required for those and only for those). Validity dates
    are inclusive and in UTC."""

    user_id: uuid.UUID
    role_id: uuid.UUID
    scope_type: AssignmentScope = AssignmentScope.ORGANIZATION
    scope_id: uuid.UUID | None = None
    valid_from: date | None = None
    valid_until: date | None = None


class AssignmentRead(ResponseSchema):
    id: uuid.UUID
    user_id: uuid.UUID
    role: RoleSummary
    organization_id: uuid.UUID
    scope_type: AssignmentScope
    scope_id: uuid.UUID | None
    valid_from: date | None
    valid_until: date | None
    revoked_at: datetime | None
    revoked_by_id: uuid.UUID | None
    # Who granted it.
    created_by_id: uuid.UUID | None
    created_at: datetime
