"""The second step of sign-in and step-up re-authentication (SECURITY §3.2, §3.7)."""

from typing import Annotated, Literal

from pydantic import Field, StringConstraints

from app.modules.auth.schemas.auth import Secret
from app.shared.schemas.base import RequestSchema, ResponseSchema

ChallengeTokenValue = Annotated[
    str,
    StringConstraints(min_length=1, max_length=128),
    Field(json_schema_extra={"writeOnly": True}),
]
# A 6-digit TOTP code or, at sign-in, a recovery code such as `ABCD-EFGH-JKMN-PQRS`.
Code = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=6, max_length=32),
    Field(json_schema_extra={"writeOnly": True}),
]


class MfaChallengeResponse(ResponseSchema):
    """The password was right; send a code to `POST /auth/mfa/verify` to finish signing in."""

    mfa_required: Literal[True] = True
    challenge_token: str
    expires_in: int = Field(description="Seconds until the challenge expires")


class MfaVerifyRequest(RequestSchema):
    challenge_token: ChallengeTokenValue
    code: Code = Field(description="A TOTP code from the app, or a recovery code")


class ReauthenticateRequest(RequestSchema):
    """Send the password, or a TOTP code when MFA is on."""

    password: Secret | None = None
    code: Code | None = None


class ReauthenticationResponse(ResponseSchema):
    valid_for: int = Field(description="Seconds during which sensitive actions are allowed")
