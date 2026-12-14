"""List-endpoint specifications for the access module (API_CONVENTIONS §6)."""

from app.modules.access.enums import AssignmentScope
from app.modules.access.models import Permission, Role, RoleAssignment
from app.modules.users.interface import UserType
from app.shared.services.query import FieldType, FilterField, QuerySpec, SortField

PERMISSION_SPEC = QuerySpec(
    tiebreaker=Permission.id,
    default_sort=("code",),
    filters=(
        FilterField("module_id", Permission.module_id, FieldType.STRING),
        FilterField("is_sensitive", Permission.is_sensitive, FieldType.BOOLEAN),
    ),
    sorts=(SortField("code", Permission.code, FieldType.STRING),),
    search_columns=(Permission.code, Permission.description_en, Permission.description_ar),
)

ROLE_SPEC = QuerySpec(
    tiebreaker=Role.id,
    default_sort=("code",),
    filters=(
        FilterField("user_type", Role.user_type, FieldType.CHOICE, choices=tuple(UserType)),
        FilterField("requires_mfa", Role.requires_mfa, FieldType.BOOLEAN),
        FilterField("template_code", Role.template_code, FieldType.STRING, nullable=True),
        FilterField("organization_id", Role.organization_id, FieldType.UUID, nullable=True),
    ),
    sorts=(
        SortField("code", Role.code, FieldType.STRING),
        SortField("name_en", Role.name_en, FieldType.STRING, nullable=True),
        SortField("name_ar", Role.name_ar, FieldType.STRING, nullable=True),
    ),
    search_columns=(Role.code, Role.name_en, Role.name_ar),
)

ASSIGNMENT_SPEC = QuerySpec(
    tiebreaker=RoleAssignment.id,
    default_sort=("-created_at",),
    filters=(
        FilterField("user_id", RoleAssignment.user_id, FieldType.UUID),
        FilterField("role_id", RoleAssignment.role_id, FieldType.UUID),
        FilterField(
            "scope_type",
            RoleAssignment.scope_type,
            FieldType.CHOICE,
            choices=tuple(AssignmentScope),
        ),
        FilterField("revoked_at", RoleAssignment.revoked_at, FieldType.DATETIME, nullable=True),
    ),
    sorts=(SortField("created_at", RoleAssignment.created_at, FieldType.DATETIME),),
)
