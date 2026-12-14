"""Schemas for user accounts, which administrators maintain (`users.*`, D-064)."""

import uuid
from datetime import datetime
from typing import Annotated, ClassVar

from pydantic import Field, StringConstraints

from app.modules.users.enums import Locale, UserStatus, UserType
from app.modules.users.schemas.fields import AccountEmail, NewPassword
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Name, Phone, Timezone

Reason = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class UserCreate(RequestSchema):
    """An internal user with an initial password, which they must change when they first sign in."""

    email: AccountEmail
    display_name: Name
    phone: Phone | None = None
    preferred_locale: Locale | None = None
    timezone: Timezone | None = None
    password: NewPassword
    must_change_password: bool = True


class UserUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"email", "display_name"})

    email: AccountEmail | None = None
    display_name: Name | None = None
    phone: Phone | None = None
    preferred_locale: Locale | None = None
    timezone: Timezone | None = None


class SuspendUserRequest(ActionRequest):
    """The reason is kept on the account and in the audit log (SECURITY §3.5)."""

    reason: Reason = Field(description="Why the account is suspended")


class UserSummary(ResponseSchema):
    id: uuid.UUID
    email: str
    display_name: str


class UserListItem(UserSummary):
    user_type: UserType
    status: UserStatus
    locked_until: datetime | None
    last_login_at: datetime | None
    mfa_enabled: bool
    version: int


class UserRead(UserListItem):
    email_verified_at: datetime | None
    phone: str | None
    preferred_locale: Locale | None
    timezone: str | None
    must_change_password: bool
    password_changed_at: datetime | None
    suspended_reason: str | None
    created_at: datetime
    updated_at: datetime
