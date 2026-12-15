"""The signed-in user's own account: `/api/v1/me`."""

import uuid
from datetime import datetime
from typing import ClassVar

from app.modules.users.enums import Locale, ThemePreference, UserType
from app.modules.users.schemas.fields import CurrentPassword, NewPassword
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Phone, Timezone


class MeRead(ResponseSchema):
    id: uuid.UUID
    email: str
    email_verified_at: datetime | None
    display_name: str
    phone: str | None
    user_type: UserType
    preferred_locale: Locale | None
    timezone: str | None
    theme_preference: ThemePreference | None
    must_change_password: bool
    password_changed_at: datetime | None
    last_login_at: datetime | None
    mfa_enabled: bool
    version: int


class MeUpdate(UpdateSchema):
    """What the user may change themselves: contact details and preferences (PERMISSIONS §2).

    The name and the email address are the administrator's (D-068, D-083).
    """

    non_nullable: ClassVar[frozenset[str]] = frozenset()

    phone: Phone | None = None
    preferred_locale: Locale | None = None
    timezone: Timezone | None = None
    theme_preference: ThemePreference | None = None


class PasswordChangeRequest(RequestSchema):
    current_password: CurrentPassword
    new_password: NewPassword
