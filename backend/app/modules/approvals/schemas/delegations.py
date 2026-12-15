"""Schemas for approval delegations (ARCHITECTURE §10, D-089)."""

import uuid
from datetime import datetime

from pydantic import AwareDatetime

from app.shared.schemas.base import RequestSchema, ResponseSchema


class DelegationCreate(RequestSchema):
    """`delegator_user_id` defaults to the caller. Delegating someone else's tasks needs
    `approvals.delegations.manage`."""

    delegator_user_id: uuid.UUID | None = None
    delegate_user_id: uuid.UUID
    starts_at: AwareDatetime
    ends_at: AwareDatetime


class DelegationRead(ResponseSchema):
    id: uuid.UUID
    delegator_user_id: uuid.UUID
    delegate_user_id: uuid.UUID
    starts_at: datetime
    ends_at: datetime
    revoked_at: datetime | None
    created_by_id: uuid.UUID | None
    created_at: datetime
