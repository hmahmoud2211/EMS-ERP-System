"""Schemas for roles (`access.roles.*`, PERMISSIONS §5)."""

import uuid
from datetime import datetime
from typing import Annotated, ClassVar, Self

from pydantic import Field, StringConstraints

from app.modules.access.models import Role
from app.modules.users.interface import UserType
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Name
from app.shared.services.scope import DataScope

# A machine identifier: lower case only, never folded, so `Sales` is refused rather than renamed.
RoleCode = Annotated[
    str, StringConstraints(strip_whitespace=True, pattern=r"^[a-z][a-z0-9_]{1,59}$", max_length=60)
]
# Every Phase 1 permission fits many times over; the cap only bounds the request.
MAX_GRANTS = 500


class RoleGrant(RequestSchema):
    """A permission the role grants, with the data scope it reaches (PERMISSIONS §3)."""

    permission: str = Field(max_length=100, description="A permission code, e.g. `users.view`")
    data_scope: DataScope


class RoleCreate(RequestSchema):
    """A custom role of the active organization. At least one name is required (D-018)."""

    code: RoleCode
    name_en: Name | None = None
    name_ar: Name | None = None
    requires_mfa: bool = False
    user_type: UserType = UserType.INTERNAL
    permissions: list[RoleGrant] = Field(default_factory=list, max_length=MAX_GRANTS)


class RoleUpdate(UpdateSchema):
    """`permissions`, when sent, replaces the role's whole set."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"requires_mfa", "permissions"})

    name_en: Name | None = None
    name_ar: Name | None = None
    requires_mfa: bool | None = None
    permissions: list[RoleGrant] | None = Field(default=None, max_length=MAX_GRANTS)


class RoleSummary(ResponseSchema):
    id: uuid.UUID
    code: str
    name_en: str | None
    name_ar: str | None


class RoleListItem(RoleSummary):
    # Null for group-wide roles: the templates and the system role.
    organization_id: uuid.UUID | None
    template_code: str | None
    is_system: bool
    requires_mfa: bool
    user_type: UserType
    version: int


class RoleGrantRead(ResponseSchema):
    permission: str
    data_scope: DataScope


class RoleRead(RoleListItem):
    permissions: list[RoleGrantRead]
    created_at: datetime
    updated_at: datetime

    @classmethod
    def of(cls, role: Role) -> Self:
        grants = sorted(
            (
                RoleGrantRead(permission=g.permission.code, data_scope=DataScope(g.data_scope))
                for g in role.permissions
            ),
            key=lambda grant: grant.permission,
        )
        listed = RoleListItem.model_validate(role).model_dump()
        return cls(
            **listed, permissions=grants, created_at=role.created_at, updated_at=role.updated_at
        )
