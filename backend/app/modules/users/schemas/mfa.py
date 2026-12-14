"""The signed-in user's MFA: `/api/v1/me/mfa` (SECURITY §3.7)."""

from typing import Annotated

from pydantic import Field, StringConstraints

from app.modules.users.schemas.fields import CurrentPassword
from app.shared.schemas.base import RequestSchema, ResponseSchema

# A 6-digit TOTP code, or a recovery code where one is accepted.
SecondFactorCode = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=6, max_length=32),
    Field(json_schema_extra={"writeOnly": True}),
]


class MfaStatusRead(ResponseSchema):
    enabled: bool
    enrollment_pending: bool = Field(description="A TOTP enrollment waits for its first code")
    recovery_codes_left: int


class TotpEnrollmentRequest(RequestSchema):
    current_password: CurrentPassword


class TotpEnrollmentRead(ResponseSchema):
    """Shown once. The app renders `otpauth_uri` as a QR code; `secret` is for typing it in."""

    secret: str
    otpauth_uri: str


class TotpConfirmRequest(RequestSchema):
    code: SecondFactorCode


class RecoveryCodesRead(ResponseSchema):
    """Shown once. Each code works once, in place of a TOTP code."""

    recovery_codes: list[str]
