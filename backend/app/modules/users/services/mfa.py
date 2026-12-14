"""The signed-in user's own MFA: enrolling TOTP, recovery codes, and turning it off (SECURITY §3.7).

- Enrolling needs the current password. It creates a pending factor; the first valid code
  confirms it, turns MFA on, and returns ten recovery codes, shown that once.
- New recovery codes and turning MFA off need step-up (the route declares it).
- Each change emails the user, so they notice one they didn't make.
"""

from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.security import Principal
from app.modules.users.enums import MfaFactorType
from app.modules.users.exceptions import UsersError, users_error
from app.modules.users.models import MfaFactor, User
from app.modules.users.repositories.mfa import MfaRepository
from app.modules.users.repositories.users import UserRepository
from app.modules.users.services import recovery_codes, totp
from app.modules.users.services.notices import account_email
from app.modules.users.services.passwords import Passwords
from app.modules.users.services.second_factor import accept_totp, secret_context
from app.shared.models.audit import SecurityEventType
from app.shared.services.audit import record_security_event
from app.shared.services.email import EmailQueue
from app.shared.services.encryption import secret_box_for
from app.shared.services.records import apply, found


@dataclass(frozen=True)
class MfaStatus:
    enabled: bool
    enrollment_pending: bool
    recovery_codes_left: int


@dataclass(frozen=True)
class TotpEnrollment:
    secret: str
    otpauth_uri: str


def _field_error(field: str, code: FieldErrorCode) -> AppError:
    return AppError(ErrorCode.VALIDATION_ERROR, details=[field_detail(field, code)])


async def issue_recovery_codes(session: AsyncSession, user: User) -> list[str]:
    codes = recovery_codes.new_codes()
    hashes = [recovery_codes.hash_code(code) for code in codes]
    await MfaRepository(session).replace_recovery_codes(user.id, hashes)
    return codes


class MfaService:
    def __init__(self, session: AsyncSession, principal: Principal, settings: Settings) -> None:
        self.session = session
        self.principal = principal
        self.settings = settings
        self.box = secret_box_for(settings)
        self.repository = MfaRepository(session)

    async def _user(self) -> User:
        return found(
            await UserRepository(self.session).get(self.principal.user_id, for_update=True)
        )

    async def status(self) -> MfaStatus:
        user = found(await UserRepository(self.session).get(self.principal.user_id))
        factor = await self.repository.totp(user.id)
        return MfaStatus(
            enabled=user.mfa_enabled,
            enrollment_pending=factor is not None and factor.confirmed_at is None,
            recovery_codes_left=await self.repository.recovery_codes_left(user.id),
        )

    async def start_totp(self, current_password: str, passwords: Passwords) -> TotpEnrollment:
        user = await self._user()
        if not await passwords.verify(user.password_hash, current_password):
            raise _field_error("current_password", FieldErrorCode.INCORRECT)
        if user.mfa_enabled:
            raise users_error(UsersError.MFA_ALREADY_ENABLED)
        secret = totp.new_secret()
        sealed = self.box.seal(secret, secret_context(user.id))
        factor = MfaFactor(user_id=user.id, factor_type=MfaFactorType.TOTP, secret_encrypted=sealed)
        await self.repository.replace_totp(factor)
        await self.session.commit()
        issuer = self.settings.mfa_issuer
        return TotpEnrollment(
            secret=totp.encode_secret(secret),
            otpauth_uri=totp.provisioning_uri(secret, user.email, issuer),
        )

    async def confirm_totp(self, code: str, emails: EmailQueue) -> list[str]:
        user = await self._user()
        if user.mfa_enabled:
            raise users_error(UsersError.MFA_ALREADY_ENABLED)
        factor = await self.repository.totp(user.id, for_update=True)
        if factor is None:
            raise users_error(UsersError.MFA_ENROLLMENT_NOT_STARTED)
        now = datetime.now(UTC)
        if not accept_totp(self.box, factor, code.strip(), now):
            raise _field_error("code", FieldErrorCode.INCORRECT)
        factor.confirmed_at = now
        apply(user, {"mfa_enabled": True})
        await self.session.flush()
        codes = await issue_recovery_codes(self.session, user)
        record_security_event(self.session, SecurityEventType.MFA_ENABLED, user_id=user.id)
        await self.session.commit()
        emails.queue(account_email("mfa_enabled", user))
        return codes

    async def new_recovery_codes(self, emails: EmailQueue) -> list[str]:
        user = await self._user()
        if not user.mfa_enabled:
            raise users_error(UsersError.MFA_NOT_ENABLED)
        codes = await issue_recovery_codes(self.session, user)
        record_security_event(
            self.session, SecurityEventType.MFA_RECOVERY_CODES_REGENERATED, user_id=user.id
        )
        await self.session.commit()
        emails.queue(account_email("recovery_codes_replaced", user))
        return codes

    async def disable(self, emails: EmailQueue) -> None:
        user = await self._user()
        if not user.mfa_enabled:
            raise users_error(UsersError.MFA_NOT_ENABLED)
        await self.repository.remove_all(user.id)
        apply(user, {"mfa_enabled": False})
        record_security_event(self.session, SecurityEventType.MFA_DISABLED, user_id=user.id)
        await self.session.commit()
        emails.queue(account_email("mfa_disabled", user))
