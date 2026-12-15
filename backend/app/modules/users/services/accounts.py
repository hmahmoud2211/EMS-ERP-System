"""Account administration: create, update, suspend, reactivate, unlock, end sessions, reset MFA.

Accounts belong to no single organization; they are members of the organizations where they have
a current employee record or a live role assignment (D-072).

- Reading: an `all` grant shows every account; an organization-wide grant shows the active
  organization's members; a narrower one shows the accounts in its reach.
- Changing: needs an organization-wide grant. Without `all`, the account must belong to no other
  organization, because a change to it would reach every organization it works in (D-064).
- Creating needs an organization-wide grant. The new account joins an organization once it is
  linked to an employee record or given a role.

Suspending an account ends its sessions at once (SECURITY §3.5).
"""

import uuid
from datetime import UTC, datetime
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import AccessContext
from app.core.security import SessionEndReason, SessionRevocation
from app.modules.users.enums import UserStatus, UserType
from app.modules.users.exceptions import UsersError, users_error
from app.modules.users.models import User
from app.modules.users.repositories.mfa import MfaRepository
from app.modules.users.repositories.users import UserRepository
from app.modules.users.schemas.users import SuspendUserRequest, UserCreate, UserUpdate
from app.modules.users.services.credentials import BACKOFF_AFTER
from app.modules.users.services.notices import account_email
from app.modules.users.services.passwords import Passwords
from app.modules.users.services.policy import (
    ensure_meets_policy,
    ensure_not_guessable,
    remember_password,
)
from app.shared.models.audit import SecurityEventType
from app.shared.services.account_policy import DEFAULT_POLICY
from app.shared.services.audit import record_security_event
from app.shared.services.email import EmailQueue
from app.shared.services.integrity import guarded_write
from app.shared.services.membership import Memberships
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import apply, change_status, found, record_scope
from app.shared.services.versioning import ensure_version

CONSTRAINTS: Final = {"uq_users_email": "email"}


class UserAdminService:
    def __init__(
        self, session: AsyncSession, access: AccessContext, memberships: Memberships
    ) -> None:
        self.session = session
        self.access = access
        self.scope = record_scope(access)
        self.memberships = memberships
        self.repository = UserRepository(session, memberships.visible(self.scope, User.id))

    async def page(self, query: ListQuery) -> Page[User]:
        return await self.repository.page(query)

    async def get(self, user_id: uuid.UUID) -> User:
        return found(await self.repository.get(user_id))

    async def manageable(self, user_id: uuid.UUID) -> User:
        """An account the caller may change: visible, and in no other organization unless the
        grant spans every organization."""
        user = await self.get(user_id)
        if not self.scope.spans_all_organizations and await self.memberships.member_elsewhere(
            self.session, user.id, self.scope.organization_id
        ):
            raise AppError(ErrorCode.PERMISSION_DENIED)
        return user

    async def create(self, payload: UserCreate, passwords: Passwords) -> User:
        """An internal account. External and service accounts come with their modules."""
        # A new account belongs to no organization yet, so the defaults apply.
        ensure_meets_policy(payload.password, DEFAULT_POLICY, "password")
        ensure_not_guessable(payload.password, "password", payload.email, payload.display_name)
        now = datetime.now(UTC)
        password_hash = await passwords.hash(payload.password)
        values = payload.model_dump(exclude={"password"})
        user = User(
            id=uuid.uuid7(),
            user_type=UserType.INTERNAL,
            password_hash=password_hash,
            password_changed_at=now,
            **values,
        )
        async with guarded_write(self.session, CONSTRAINTS):
            self.session.add(user)
        await remember_password(self.session, user.id, password_hash, now, policy=DEFAULT_POLICY)
        return await self._committed(user.id)

    async def update(self, user_id: uuid.UUID, payload: UserUpdate) -> User:
        user = await self.manageable(user_id)
        ensure_version(user.version, payload.version)
        changes = payload.changes()
        if changes.get("email", user.email) != user.email:
            # The new address is unproven until its owner verifies it (SECURITY §3.6).
            changes["email_verified_at"] = None
        async with guarded_write(self.session, CONSTRAINTS):
            apply(user, changes)
        return await self._committed(user.id)

    async def suspend(
        self, user_id: uuid.UUID, payload: SuspendUserRequest, sessions: SessionRevocation
    ) -> User:
        if user_id == self.access.principal.user_id:
            raise users_error(UsersError.SELF_SUSPENSION)
        user = await self.manageable(user_id)
        change_status(user, UserStatus.SUSPENDED, payload.version)
        user.suspended_reason = payload.reason
        await self.session.flush()
        await sessions.revoke(self.session, user.id, SessionEndReason.SUSPENSION)
        record_security_event(self.session, SecurityEventType.ACCOUNT_SUSPENDED, user_id=user.id)
        return await self._committed(user.id)

    async def reactivate(self, user_id: uuid.UUID, version: int) -> User:
        user = await self.manageable(user_id)
        change_status(user, UserStatus.ACTIVE, version)
        user.suspended_reason = None
        record_security_event(self.session, SecurityEventType.ACCOUNT_REACTIVATED, user_id=user.id)
        return await self._committed(user.id)

    async def unlock(self, user_id: uuid.UUID, version: int) -> User:
        """Clears a temporary lock and the failure count, so the user can try again at once."""
        user = await self.manageable(user_id)
        ensure_version(user.version, version)
        locked = user.locked_until is not None and user.locked_until > datetime.now(UTC)
        if not locked and user.failed_login_count < BACKOFF_AFTER:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        apply(user, {"locked_until": None, "failed_login_count": 0, "last_failed_login_at": None})
        record_security_event(self.session, SecurityEventType.ACCOUNT_UNLOCKED, user_id=user.id)
        return await self._committed(user.id)

    async def revoke_sessions(self, user_id: uuid.UUID, sessions: SessionRevocation) -> None:
        user = await self.manageable(user_id)
        await sessions.revoke(self.session, user.id, SessionEndReason.ADMIN)
        record_security_event(self.session, SecurityEventType.SESSIONS_REVOKED, user_id=user.id)
        await self.session.commit()

    async def reset_mfa(
        self, user_id: uuid.UUID, version: int, sessions: SessionRevocation, emails: EmailQueue
    ) -> User:
        """Turns MFA off, for example after a lost phone, and ends every session (step-up)."""
        user = await self.manageable(user_id)
        ensure_version(user.version, version)
        if not user.mfa_enabled:
            raise users_error(UsersError.MFA_NOT_ENABLED)
        await MfaRepository(self.session).remove_all(user.id)
        apply(user, {"mfa_enabled": False})
        await self.session.flush()
        await sessions.revoke(self.session, user.id, SessionEndReason.ADMIN)
        record_security_event(self.session, SecurityEventType.MFA_RESET, user_id=user.id)
        reset = await self._committed(user.id)
        emails.queue(account_email("mfa_reset", reset))
        return reset

    async def _committed(self, user_id: uuid.UUID) -> User:
        """The account after a change the caller was allowed to make, even one that isn't a member
        of the organization yet (a new account)."""
        await self.session.commit()
        return found(await UserRepository(self.session).get(user_id))
