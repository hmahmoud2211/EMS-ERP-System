"""Roles: the templates, the system role, and each organization's custom roles (PERMISSIONS §5).

- Group-wide roles (no organization) are the seeded templates and `super_admin`. Changing a
  template needs the `all` scope. `super_admin` never changes, and templates are never deleted.
- An organization's custom roles can't grant `all` scope: only group-wide roles reach every
  organization.
- SoD-06: a change can't widen what the caller themselves holds through the role, unless they are a
  super admin, whose access nothing can widen.
- A role that was ever assigned can't be deleted (`409 record_in_use`): its assignments are history.
"""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, ErrorDetail, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.access.enums import EMPLOYEE
from app.modules.access.exceptions import AccessError, access_error
from app.modules.access.models import Permission, Role, RolePermission
from app.modules.access.repositories.assignments import holds_role, holds_system_role
from app.modules.access.repositories.catalogue import PermissionRepository
from app.modules.access.repositories.roles import RoleRepository
from app.modules.access.schemas.roles import RoleCreate, RoleGrant, RoleUpdate
from app.modules.users.interface import UserType, get_user_type
from app.shared.models.audit import SecurityEventType
from app.shared.services.audit import record_security_event
from app.shared.services.integrity import delete_unreferenced, guarded_write
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import apply, ensure_named, found, merged, record_scope
from app.shared.services.scope import SCOPE_ORDER, DataScope
from app.shared.services.versioning import ensure_version

CONSTRAINTS: Final = {"uq_roles_organization_id_code": "code"}
NAMES: Final = ("name_en", "name_ar")


class RoleService:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.access = access
        self.scope = record_scope(access)
        self.repository = RoleRepository(session, access.organization_id)

    async def page(self, query: ListQuery) -> Page[Role]:
        return await self.repository.page(query)

    async def get(self, role_id: uuid.UUID) -> Role:
        return found(await self.repository.get(role_id))

    async def create(self, payload: RoleCreate) -> Role:
        ensure_named(payload.model_dump(), *NAMES)
        grants = await self._grants(payload.permissions, group_wide=False)
        role = Role(
            id=uuid.uuid7(),
            organization_id=self.access.organization_id,
            **payload.model_dump(exclude={"permissions"}),
        )
        role.permissions = [
            RolePermission(permission_id=permission.id, data_scope=scope)
            for permission, scope in grants
        ]
        async with guarded_write(self.session, CONSTRAINTS):
            self.session.add(role)
        _role_changed(self.session, role, "created")
        return await self._committed(role.id)

    async def update(self, role_id: uuid.UUID, payload: RoleUpdate) -> Role:
        role = await self.get(role_id)
        self._ensure_editable(role)
        ensure_version(role.version, payload.version)
        changes = payload.changes()
        changes.pop("permissions", None)
        ensure_named(merged(role, changes, *NAMES), *NAMES)
        if payload.permissions is not None:
            group_wide = role.organization_id is None
            grants = await self._grants(payload.permissions, group_wide=group_wide)
            await self._ensure_not_self_grant(role, grants)
            _replace_grants(role, grants)
            # The grants are child rows: touching the role bumps its version as well.
            role.updated_at = datetime.now(UTC)
        async with guarded_write(self.session, CONSTRAINTS):
            apply(role, changes)
        _role_changed(self.session, role, "updated")
        return await self._committed(role.id)

    async def delete(self, role_id: uuid.UUID) -> None:
        role = await self.get(role_id)
        if role.is_system:
            raise access_error(AccessError.SYSTEM_ROLE)
        if role.organization_id is None:
            raise access_error(AccessError.TEMPLATE_ROLE)
        await delete_unreferenced(self.session, role)
        _role_changed(self.session, role, "deleted")
        await self.session.commit()

    def _ensure_editable(self, role: Role) -> None:
        if role.is_system:
            raise access_error(AccessError.SYSTEM_ROLE)
        if role.organization_id is None and not self.scope.spans_all_organizations:
            raise access_error(AccessError.GROUP_SCOPE_REQUIRED)

    async def _grants(
        self, items: Sequence[RoleGrant], *, group_wide: bool
    ) -> list[tuple[Permission, DataScope]]:
        """The permissions to grant; `422` for unknown or repeated codes, or `all` scope in an
        organization's role."""
        known = await PermissionRepository(self.session).by_codes(i.permission for i in items)
        details: list[ErrorDetail] = []
        seen: set[str] = set()
        for index, item in enumerate(items):
            if item.permission not in known:
                details.append(field_detail(f"permissions.{index}.permission", _INVALID))
            elif item.permission in seen:
                details.append(field_detail(f"permissions.{index}.permission", _REPEATED))
            if item.data_scope is DataScope.ALL and not group_wide:
                details.append(field_detail(f"permissions.{index}.data_scope", _NOT_ALLOWED))
            seen.add(item.permission)
        if details:
            raise AppError(ErrorCode.VALIDATION_ERROR, details=details)
        return [(known[item.permission], item.data_scope) for item in items]

    async def _ensure_not_self_grant(
        self, role: Role, grants: Sequence[tuple[Permission, DataScope]]
    ) -> None:
        current = {grant.permission_id: DataScope(grant.data_scope) for grant in role.permissions}
        widened = any(
            permission.id not in current
            or SCOPE_ORDER.index(scope) > SCOPE_ORDER.index(current[permission.id])
            for permission, scope in grants
        )
        if not widened:
            return
        user_id = self.access.principal.user_id
        if await self._holds(role, user_id) and not await holds_system_role(self.session, user_id):
            raise access_error(AccessError.SELF_GRANT)

    async def _holds(self, role: Role, user_id: uuid.UUID) -> bool:
        """Whether the caller holds the role: assigned, or as an internal user (`employee`)."""
        if role.organization_id is None and role.code == EMPLOYEE:
            return await get_user_type(self.session, user_id) is UserType.INTERNAL
        return await holds_role(self.session, user_id, role.id)

    async def _committed(self, role_id: uuid.UUID) -> Role:
        await self.session.commit()
        return await self.get(role_id)


def _role_changed(session: AsyncSession, role: Role, change: str) -> None:
    """What a role grants changes everyone who holds it: a security event, besides the trail."""
    record_security_event(
        session,
        SecurityEventType.ROLE_CHANGED,
        user_id=None,
        organization_id=role.organization_id,
        details={"role_id": role.id, "code": role.code, "change": change},
    )


def _replace_grants(role: Role, grants: Sequence[tuple[Permission, DataScope]]) -> None:
    """Keeps the rows of permissions still granted, so only real changes are written."""
    existing = {grant.permission_id: grant for grant in role.permissions}
    kept: list[RolePermission] = []
    for permission, scope in grants:
        grant = existing.get(permission.id)
        if grant is None:
            grant = RolePermission(permission_id=permission.id, data_scope=scope)
        else:
            grant.data_scope = scope
        kept.append(grant)
    role.permissions = kept


_INVALID: Final = FieldErrorCode.INVALID_REFERENCE
_REPEATED: Final = FieldErrorCode.NOT_UNIQUE
_NOT_ALLOWED: Final = FieldErrorCode.INVALID_CHOICE
