"""Schemas for approval delegations (ARCHITECTURE §10, D-089)."""

import uuid
from datetime import datetime

from pydantic import AwareDatetime

from app.modules.approvals.schemas.request_types import RequestTypeSummary
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema


class DelegationCreate(RequestSchema):
    """`delegator_user_id` defaults to the caller. Delegating someone else's tasks needs
    `approvals.delegations.manage`. With `request_type_id`, only the tasks of that request type's
    requests are delegated (D-090)."""

    delegator_user_id: uuid.UUID | None = None
    delegate_user_id: uuid.UUID
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    request_type_id: uuid.UUID | None = None


class DelegationRead(ResponseSchema):
    id: uuid.UUID
    delegator: UserSummary | None
    delegate: UserSummary | None
    starts_at: datetime
    ends_at: datetime
    revoked_at: datetime | None
    # None when it covers every request type.
    request_type: RequestTypeSummary | None
    created_by_id: uuid.UUID | None
    created_at: datetime
