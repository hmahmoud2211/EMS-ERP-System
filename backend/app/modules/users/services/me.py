"""The signed-in user's own account: reading it, updating the contact details and preferences,
and changing the password (SECURITY §3.5).

Changing the password needs the current one, clears a forced change (D-063), ends every other
session, and emails the user about it.
"""

from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.security import Principal, SessionEndReason, SessionRevocation
from app.modules.users.models import User
from app.modules.users.repositories.users import UserRepository
from app.modules.users.schemas.me import MeUpdate, PasswordChangeRequest
from app.modules.users.services.notices import password_changed_email
from app.modules.users.services.passwords import Passwords
from app.modules.users.services.policy import check_new_password, remember_password
from app.shared.models.audit import SecurityEventType
from app.shared.services.account_policy import AccountPolicies
from app.shared.services.audit import record_security_event
from app.shared.services.email import EmailQueue
from app.shared.services.records import apply, found
from app.shared.services.versioning import ensure_version


def _field_error(field: str, code: FieldErrorCode) -> AppError:
    return AppError(ErrorCode.VALIDATION_ERROR, details=[field_detail(field, code)])


class MeService:
    def __init__(self, session: AsyncSession, principal: Principal) -> None:
        self.session = session
        self.principal = principal
        self.repository = UserRepository(session)

    async def get(self) -> User:
        return found(await self.repository.get(self.principal.user_id))

    async def update(self, payload: MeUpdate) -> User:
        """Only the fields that were sent; the audit trail records each change."""
        user = found(await self.repository.get(self.principal.user_id, for_update=True))
        ensure_version(user.version, payload.version)
        apply(user, payload.changes())
        await self.session.commit()
        return found(await self.repository.get(user.id))

    async def change_password(
        self,
        payload: PasswordChangeRequest,
        passwords: Passwords,
        sessions: SessionRevocation,
        emails: EmailQueue,
        policies: AccountPolicies,
    ) -> None:
        user = found(await self.repository.get(self.principal.user_id, for_update=True))
        if not await passwords.verify(user.password_hash, payload.current_password):
            raise _field_error("current_password", FieldErrorCode.INCORRECT)
        if payload.new_password == payload.current_password:
            raise _field_error("new_password", FieldErrorCode.PASSWORD_REUSED)
        policy = await policies.for_user(self.session, user.id)
        await check_new_password(
            self.session, passwords, user, payload.new_password, "new_password", policy=policy
        )
        now = datetime.now(UTC)
        password_hash = await passwords.hash(payload.new_password)
        changes = {
            "password_hash": password_hash,
            "password_changed_at": now,
            "must_change_password": False,
        }
        apply(user, changes)
        await self.session.flush()
        await remember_password(self.session, user.id, password_hash, now, policy=policy)
        await sessions.revoke(
            self.session,
            user.id,
            SessionEndReason.PASSWORD_CHANGE,
            keep=self.principal.session_id,
        )
        record_security_event(self.session, SecurityEventType.PASSWORD_CHANGED, user_id=user.id)
        await self.session.commit()
        emails.queue(password_changed_email(user))
