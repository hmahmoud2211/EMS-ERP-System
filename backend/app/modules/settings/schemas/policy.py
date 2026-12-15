"""The organization's security policy: `/password-policy` (SECURITY §3.1, §3.9; D-074)."""

from typing import Annotated

from pydantic import Field

from app.shared.schemas.base import RequestSchema, ResponseSchema
from app.shared.services.account_policy import (
    HISTORY_RANGE,
    LOCKOUT_MINUTES_RANGE,
    LOCKOUT_THRESHOLD_RANGE,
    MAX_AGE_DAYS_RANGE,
    MIN_LENGTH_RANGE,
)

MinLength = Annotated[int, Field(ge=MIN_LENGTH_RANGE[0], le=MIN_LENGTH_RANGE[1])]
MaxAgeDays = Annotated[int, Field(ge=MAX_AGE_DAYS_RANGE[0], le=MAX_AGE_DAYS_RANGE[1])]
HistoryCount = Annotated[int, Field(ge=HISTORY_RANGE[0], le=HISTORY_RANGE[1])]
LockoutThreshold = Annotated[
    int, Field(ge=LOCKOUT_THRESHOLD_RANGE[0], le=LOCKOUT_THRESHOLD_RANGE[1])
]
LockoutMinutes = Annotated[int, Field(ge=LOCKOUT_MINUTES_RANGE[0], le=LOCKOUT_MINUTES_RANGE[1])]


class PasswordPolicyUpdate(RequestSchema):
    """The whole policy: PUT replaces it."""

    min_length: MinLength = Field(examples=[12])
    require_upper: bool
    require_lower: bool
    require_digit: bool
    require_symbol: bool
    max_age_days: MaxAgeDays | None = Field(
        description="Null: passwords never expire", examples=[None]
    )
    history_count: HistoryCount = Field(examples=[5])
    lockout_threshold: LockoutThreshold = Field(examples=[10])
    lockout_minutes: LockoutMinutes = Field(examples=[15])
    mfa_required: bool = Field(description="Everyone acting in the organization must use MFA")


class PasswordPolicyRead(ResponseSchema):
    min_length: int
    require_upper: bool
    require_lower: bool
    require_digit: bool
    require_symbol: bool
    max_age_days: int | None
    history_count: int
    lockout_threshold: int
    lockout_minutes: int
    mfa_required: bool
    customized: bool = Field(description="False while the organization uses the defaults")
