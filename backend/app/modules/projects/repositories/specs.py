"""List-endpoint specifications of the projects module (API_CONVENTIONS §6)."""

from typing import Final

from app.modules.organizations.interface import RecordStatus
from app.modules.projects.enums import ProjectPriority, ProjectStatus
from app.modules.projects.models import Project, ProjectCategory
from app.shared.services.query import FieldType, FilterField, QuerySpec, SortField

_UUID, _DATE, _DATETIME = FieldType.UUID, FieldType.DATE, FieldType.DATETIME
_CHOICE, _STRING = FieldType.CHOICE, FieldType.STRING

CATEGORY_SPEC: Final = QuerySpec(
    tiebreaker=ProjectCategory.id,
    default_sort=("code",),
    filters=(FilterField("status", ProjectCategory.status, _CHOICE, choices=tuple(RecordStatus)),),
    sorts=(
        SortField("code", ProjectCategory.code, _STRING),
        SortField("name_en", ProjectCategory.name_en, _STRING, nullable=True),
        SortField("name_ar", ProjectCategory.name_ar, _STRING, nullable=True),
    ),
    search_columns=(ProjectCategory.code, ProjectCategory.name_en, ProjectCategory.name_ar),
)

PROJECT_SPEC: Final = QuerySpec(
    tiebreaker=Project.id,
    default_sort=("-created_at",),
    filters=(
        FilterField("status", Project.status, _CHOICE, choices=tuple(ProjectStatus)),
        FilterField("priority", Project.priority, _CHOICE, choices=tuple(ProjectPriority)),
        FilterField("category_id", Project.category_id, _UUID),
        FilterField("customer_id", Project.customer_id, _UUID),
        FilterField("contract_id", Project.contract_id, _UUID),
        FilterField("manager_user_id", Project.manager_user_id, _UUID),
        FilterField("department_id", Project.department_id, _UUID),
        FilterField("branch_id", Project.branch_id, _UUID, nullable=True),
        FilterField("starts_on", Project.starts_on, _DATE, nullable=True),
        FilterField("due_on", Project.due_on, _DATE, nullable=True),
        FilterField("created_at", Project.created_at, _DATETIME),
    ),
    sorts=(
        SortField("created_at", Project.created_at, _DATETIME),
        SortField("updated_at", Project.updated_at, _DATETIME),
        SortField("number", Project.number, _STRING),
        SortField("name", Project.name, _STRING),
        SortField("due_on", Project.due_on, _DATE, nullable=True),
    ),
    search_columns=(Project.number, Project.name, Project.location),
    allow_total=True,
)
