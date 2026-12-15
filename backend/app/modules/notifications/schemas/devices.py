"""Push devices: the app installations that may receive push (D-091)."""

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import Field

from app.modules.notifications.enums import PushPlatform
from app.modules.notifications.models import TOKEN_MAX_LENGTH
from app.shared.schemas.base import RequestSchema, ResponseSchema


class PushDeviceCreate(RequestSchema):
    platform: PushPlatform
    token: Annotated[str, Field(min_length=1, max_length=TOKEN_MAX_LENGTH)]


class PushDeviceRead(ResponseSchema):
    id: uuid.UUID
    platform: PushPlatform
    created_at: datetime
    last_seen_at: datetime
