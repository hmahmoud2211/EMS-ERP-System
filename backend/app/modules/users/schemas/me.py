"""The signed-in user's own account: `/api/v1/me`."""

import uuid
from datetime import datetime

from app.modules.users.enums import Locale, UserType
from app.modules.users.schemas.fields import CurrentPassword, NewPassword
from app.shared.schemas.base import RequestSchema, ResponseSchema


class MeRead(ResponseSchema):
    id: uuid.UUID
    email: str
    email_verified_at: datetime | None
    display_name: str
    phone: str | None
    user_type: UserType
    preferred_locale: Locale | None
    timezone: str | None
    must_change_password: bool
    password_changed_at: datetime | None
    last_login_at: datetime | None
    mfa_enabled: bool


class PasswordChangeRequest(RequestSchema):
    current_password: CurrentPassword
    new_password: NewPassword
