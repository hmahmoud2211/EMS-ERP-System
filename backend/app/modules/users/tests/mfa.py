"""MFA helpers for tests: turning TOTP on directly, and making codes like an authenticator app."""

import base64
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.users.enums import MfaFactorType
from app.modules.users.models import MfaFactor, User
from app.modules.users.services import recovery_codes, totp
from app.modules.users.services.mfa import issue_recovery_codes
from app.modules.users.services.second_factor import secret_context
from app.shared.services.encryption import secret_box_for


@dataclass(frozen=True)
class MfaSetup:
    secret: bytes
    recovery_codes: list[str]


def code(secret: bytes, steps_from_now: int = 0) -> str:
    """The code an authenticator app shows now, or `steps_from_now` 30-second steps away."""
    return totp.code_at(secret, totp.time_step(datetime.now(UTC)) + steps_from_now)


def decode_secret(encoded: str) -> bytes:
    return base64.b32decode(encoded + "=" * (-len(encoded) % 8))


async def enable_totp(session: AsyncSession, settings: Settings, user_id: uuid.UUID) -> MfaSetup:
    """A confirmed TOTP factor and ten recovery codes, as if the user had enrolled."""
    secret = totp.new_secret()
    sealed = secret_box_for(settings).seal(secret, secret_context(user_id))
    session.add(
        MfaFactor(
            user_id=user_id,
            factor_type=MfaFactorType.TOTP,
            secret_encrypted=sealed,
            confirmed_at=datetime.now(UTC),
        )
    )
    await session.execute(update(User).where(User.id == user_id).values(mfa_enabled=True))
    user = await session.get(User, user_id)
    assert user is not None
    codes = await issue_recovery_codes(session, user)
    await session.commit()
    return MfaSetup(secret, codes)


__all__ = ["MfaSetup", "code", "decode_secret", "enable_totp", "recovery_codes"]
