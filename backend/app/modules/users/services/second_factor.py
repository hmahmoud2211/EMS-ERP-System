"""Checking a second-factor code: a TOTP code, or a recovery code where one is allowed.

Used at sign-in and for step-up by `auth`, through the interface. The caller commits: the
accepted TOTP step and the used recovery code are then saved with the rest of the request.
"""

import logging
import re
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import MfaFactor
from app.modules.users.repositories.mfa import MfaRepository
from app.modules.users.repositories.users import UserRepository
from app.modules.users.services import recovery_codes, totp
from app.modules.users.services.notices import recovery_code_used_email
from app.shared.models.audit import SecurityEventType
from app.shared.services.audit import record_security_event
from app.shared.services.email import EmailQueue
from app.shared.services.encryption import SealedValueError, SecretBox

logger = logging.getLogger("ems.mfa")

_TOTP_CODE = re.compile(rf"\d{{{totp.DIGITS}}}")


@dataclass(frozen=True)
class SecondFactorCheck:
    ok: bool
    recovery_code_used: bool = False


def secret_context(user_id: uuid.UUID) -> bytes:
    """Binds a sealed TOTP secret to its user."""
    return b"mfa_factors.totp:" + user_id.bytes


def open_secret(box: SecretBox, factor: MfaFactor) -> bytes | None:
    try:
        return box.open(factor.secret_encrypted, secret_context(factor.user_id))
    except SealedValueError:
        # The key is gone or the value damaged: only recovery codes work until re-enrollment.
        logger.error("TOTP secret can't be opened", extra={"factor_id": str(factor.id)})
        return None


def accept_totp(box: SecretBox, factor: MfaFactor, code: str, at: datetime) -> bool:
    """Checks the code and remembers its step, so it can't be used again."""
    secret = open_secret(box, factor)
    if secret is None or not _TOTP_CODE.fullmatch(code):
        return False
    step = totp.matching_step(secret, code, at, factor.last_used_step)
    if step is None:
        return False
    factor.last_used_step = step
    return True


async def verify_second_factor(
    session: AsyncSession,
    box: SecretBox,
    user_id: uuid.UUID,
    code: str,
    *,
    allow_recovery_code: bool,
    emails: EmailQueue | None = None,
) -> SecondFactorCheck:
    repository = MfaRepository(session)
    factor = await repository.totp(user_id, for_update=True)
    if factor is None or factor.confirmed_at is None:
        return SecondFactorCheck(ok=False)
    now = datetime.now(UTC)
    code = code.strip()
    if _TOTP_CODE.fullmatch(code):
        accepted = accept_totp(box, factor, code, now)
        await session.flush()
        return SecondFactorCheck(ok=accepted)
    if not allow_recovery_code or not recovery_codes.looks_like_recovery_code(code):
        return SecondFactorCheck(ok=False)
    if not await repository.use_recovery_code(user_id, recovery_codes.hash_code(code), now):
        return SecondFactorCheck(ok=False)
    # Written with the caller's commit, like the code being used up.
    record_security_event(session, SecurityEventType.MFA_RECOVERY_CODE_USED, user_id=user_id)
    user = await UserRepository(session).get(user_id)
    if user is not None and emails is not None:
        left = await repository.recovery_codes_left(user_id)
        emails.queue(recovery_code_used_email(user, left))
    return SecondFactorCheck(ok=True, recovery_code_used=True)
