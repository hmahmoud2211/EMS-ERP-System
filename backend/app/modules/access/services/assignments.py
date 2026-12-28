"""Role assignments: who holds which role, and where (PERMISSIONS §1, §8).

Granting and revoking need an organization-wide `access.assignments.manage` grant and step-up. A
narrow `access.assignments.view` grant shows the assignments of the accounts in its reach.

- Nobody grants a role to themselves (SoD-06).
- Platform administration roles are granted and revoked only by a super admin (SoD-06): the
  `super_admin`, `it_admin`, and `auditor` templates and their copies, and any role that can
  change roles or assignments, so a copy can't dodge the rule.
- A role that grants `all` scope reaches every organization, so granting it needs `all` as well.
- The account's type must be the role's. A branch, department, or project must belong to the active
  organization, and be in use: a project, neither closed nor cancelled (D-139).
"""

import uuid
from datetime import UTC, datetime
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, ErrorDetail, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.access import permissions
from app.modules.access.enums import ADMIN_TEMPLATES, AssignmentScope
from app.modules.access.exceptions import AccessError, access_error
from app.modules.access.models import Role, RoleAssignment
from app.modules.access.repositories.assignments import AssignmentRepository, holds_system_role
from app.modules.access.repositories.roles import RoleRepository
from app.modules.access.schemas.assignments import AssignmentCreate
from app.modules.organizations.interface import Branch, Department, RecordStatus, find
from app.modules.users.interface import get_user_type
from app.shared.models.audit import SecurityEventType
from app.shared.services.audit import record_security_event
from app.shared.services.integrity import guarded_write
from app.shared.services.membership import Memberships
from app.shared.services.project_reach import ProjectStanding
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import found, record_scope
from app.shared.services.scope import DataScope, OrgScope

ADMIN_PERMISSIONS: Final = frozenset(
    {
        permissions.ROLES_CREATE,
        permissions.ROLES_UPDATE,
        permissions.ROLES_DELETE,
        permissions.ASSIGNMENTS_MANAGE,
    }
)
CONSTRAINTS: Final = {"uq_role_assignments_active": "role_id"}
_PLACES: Final = {AssignmentScope.BRANCH: Branch, AssignmentScope.DEPARTMENT: Department}


class AssignmentService:
    def __init__(
        self,
        session: AsyncSession,
        access: AccessContext,
        memberships: Memberships,
        project_standing: ProjectStanding | None = None,
    ) -> None:
        self.session = session
        self.access = access
        self.project_standing = project_standing
        self.scope = record_scope(access)
        visible = None
        if self.scope.narrow_reach is not None:
            visible = memberships.visible(self.scope, RoleAssignment.user_id)
        self.repository = AssignmentRepository(session, self.scope, visible)
        self.roles = RoleRepository(session, access.organization_id)

    async def page(self, query: ListQuery) -> Page[RoleAssignment]:
        return await self.repository.page(query)

    async def get(self, assignment_id: uuid.UUID) -> RoleAssignment:
        return found(await self.repository.get(assignment_id))

    async def create(self, payload: AssignmentCreate) -> RoleAssignment:
        if payload.user_id == self.access.principal.user_id:
            raise access_error(AccessError.SELF_GRANT)
        details = _shape_problems(payload)
        role = await self.roles.get(payload.role_id)
        user_type = await get_user_type(self.session, payload.user_id)
        if role is None:
            details.append(field_detail("role_id", FieldErrorCode.INVALID_REFERENCE))
        if user_type is None:
            details.append(field_detail("user_id", FieldErrorCode.INVALID_REFERENCE))
        details += await self._place_problems(payload)
        if details or role is None:
            raise AppError(ErrorCode.VALIDATION_ERROR, details=details)
        if user_type != role.user_type:
            raise access_error(AccessError.USER_TYPE_MISMATCH)
        await self._ensure_may_grant(role)
        assignment = RoleAssignment(
            id=uuid.uuid7(), organization_id=self.access.organization_id, **payload.model_dump()
        )
        async with guarded_write(self.session, CONSTRAINTS):
            self.session.add(assignment)
        _security_event(self.session, SecurityEventType.ROLE_ASSIGNED, assignment, role)
        return await self._committed(assignment.id)

    async def revoke(self, assignment_id: uuid.UUID) -> RoleAssignment:
        """Ends an assignment now. The row stays, as the record of who held what, and when."""
        assignment = await self.get(assignment_id)
        if assignment.revoked_at is not None:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        role = found(await self.roles.get(assignment.role_id))
        await self._ensure_may_grant(role)
        assignment.revoked_at = datetime.now(UTC)
        assignment.revoked_by_id = self.access.principal.user_id
        _security_event(self.session, SecurityEventType.ROLE_REVOKED, assignment, role)
        return await self._committed(assignment.id)

    async def _ensure_may_grant(self, role: Role) -> None:
        codes = {grant.permission.code for grant in role.permissions}
        administers = role.template_code in ADMIN_TEMPLATES or bool(codes & ADMIN_PERMISSIONS)
        if administers and not await holds_system_role(self.session, self.access.principal.user_id):
            raise access_error(AccessError.SUPER_ADMIN_REQUIRED)
        group_wide = any(grant.data_scope == DataScope.ALL for grant in role.permissions)
        if group_wide and not self.scope.spans_all_organizations:
            raise access_error(AccessError.GROUP_SCOPE_REQUIRED)

    async def _place_problems(self, payload: AssignmentCreate) -> list[ErrorDetail]:
        if payload.scope_type is AssignmentScope.PROJECT:
            return await self._project_problems(payload.scope_id)
        model = _PLACES.get(payload.scope_type)
        if model is None or payload.scope_id is None:
            return []
        organization = OrgScope(self.access.organization_id, DataScope.ORGANIZATION)
        place = await find(self.session, organization, model, payload.scope_id)
        if place is None:
            return [field_detail("scope_id", FieldErrorCode.INVALID_REFERENCE)]
        if place.status != RecordStatus.ACTIVE:
            return [field_detail("scope_id", FieldErrorCode.INACTIVE_REFERENCE)]
        return []

    async def _project_problems(self, project_id: uuid.UUID | None) -> list[ErrorDetail]:
        if self.project_standing is None:
            raise access_error(AccessError.SCOPE_NOT_SUPPORTED)
        if project_id is None:
            return []
        organization_id = self.access.organization_id
        goes_on = await self.project_standing(self.session, organization_id, project_id)
        if goes_on is None:
            return [field_detail("scope_id", FieldErrorCode.INVALID_REFERENCE)]
        return [] if goes_on else [field_detail("scope_id", FieldErrorCode.INACTIVE_REFERENCE)]

    async def _committed(self, assignment_id: uuid.UUID) -> RoleAssignment:
        await self.session.commit()
        return await self.get(assignment_id)


def _shape_problems(payload: AssignmentCreate) -> list[ErrorDetail]:
    """`scope_id` is given for a branch, department, or project, and only then; the dates are in
    order."""
    details: list[ErrorDetail] = []
    whole = payload.scope_type is AssignmentScope.ORGANIZATION
    if whole and payload.scope_id is not None:
        details.append(field_detail("scope_id", FieldErrorCode.INVALID_REFERENCE))
    if not whole and payload.scope_id is None:
        details.append(field_detail("scope_id", FieldErrorCode.REQUIRED))
    if payload.valid_from and payload.valid_until and payload.valid_until < payload.valid_from:
        details.append(field_detail("valid_until", FieldErrorCode.OUT_OF_RANGE))
    return details


def _security_event(
    session: AsyncSession, event_type: SecurityEventType, assignment: RoleAssignment, role: Role
) -> None:
    record_security_event(
        session,
        event_type,
        user_id=assignment.user_id,
        organization_id=assignment.organization_id,
        details={"assignment_id": assignment.id, "role_id": role.id, "role_code": role.code},
    )
