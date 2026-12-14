"""Password reset and email verification schemas (SECURITY §3.6)."""

from typing import Annotated

from pydantic import Field, StringConstraints

from app.modules.auth.schemas.auth import Identifier
from app.modules.users.interface import NewPassword
from app.shared.schemas.base import RequestSchema

EmailToken = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=128),
    Field(json_schema_extra={"writeOnly": True}),
]


class PasswordResetRequest(RequestSchema):
    identifier: Identifier = Field(description="Email address or employee code")


class PasswordResetConfirm(RequestSchema):
    token: EmailToken = Field(description="From the link in the reset email")
    new_password: NewPassword


class EmailVerificationConfirm(RequestSchema):
    token: EmailToken = Field(description="From the link in the verification email")
