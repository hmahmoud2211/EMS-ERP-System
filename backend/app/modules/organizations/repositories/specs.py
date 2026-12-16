"""List-endpoint specifications: allowlisted filters, sorts, and search (API_CONVENTIONS §6)."""

from app.modules.organizations.enums import RecordStatus
from app.modules.organizations.models import (
    Branch,
    BusinessLocation,
    CostCenter,
    Department,
    JobPosition,
    Organization,
    Team,
)
from app.shared.services.query import FieldType, FilterField, QuerySpec, SortField

STATUSES = tuple(RecordStatus)
_STRING = FieldType.STRING

ORGANIZATION_SPEC = QuerySpec(
    tiebreaker=Organization.id,
    default_sort=("code",),
    filters=(
        FilterField("status", Organization.status, FieldType.CHOICE, choices=STATUSES),
        FilterField("country_code", Organization.country_code, _STRING),
        FilterField(
            "parent_organization_id",
            Organization.parent_organization_id,
            FieldType.UUID,
            nullable=True,
        ),
    ),
    sorts=(
        SortField("code", Organization.code, _STRING),
        SortField("legal_name_en", Organization.legal_name_en, _STRING, nullable=True),
        SortField("legal_name_ar", Organization.legal_name_ar, _STRING, nullable=True),
        SortField("created_at", Organization.created_at, FieldType.DATETIME),
    ),
    search_columns=(
        Organization.code,
        Organization.legal_name_en,
        Organization.legal_name_ar,
        Organization.trade_name_en,
        Organization.trade_name_ar,
    ),
    allow_total=True,
)

BRANCH_SPEC = QuerySpec(
    tiebreaker=Branch.id,
    default_sort=("code",),
    filters=(
        FilterField("status", Branch.status, FieldType.CHOICE, choices=STATUSES),
        FilterField("country_code", Branch.country_code, _STRING),
        FilterField("city", Branch.city, _STRING, nullable=True),
        FilterField("is_headquarters", Branch.is_headquarters, FieldType.BOOLEAN),
    ),
    sorts=(
        SortField("code", Branch.code, _STRING),
        SortField("name_en", Branch.name_en, _STRING, nullable=True),
        SortField("name_ar", Branch.name_ar, _STRING, nullable=True),
        SortField("city", Branch.city, _STRING, nullable=True),
        SortField("created_at", Branch.created_at, FieldType.DATETIME),
    ),
    search_columns=(Branch.code, Branch.name_en, Branch.name_ar, Branch.city),
    allow_total=True,
)

DEPARTMENT_SPEC = QuerySpec(
    tiebreaker=Department.id,
    default_sort=("code",),
    filters=(
        FilterField("status", Department.status, FieldType.CHOICE, choices=STATUSES),
        FilterField("branch_id", Department.branch_id, FieldType.UUID, nullable=True),
        FilterField("parent_id", Department.parent_id, FieldType.UUID, nullable=True),
    ),
    sorts=(
        SortField("code", Department.code, _STRING),
        SortField("name_en", Department.name_en, _STRING, nullable=True),
        SortField("name_ar", Department.name_ar, _STRING, nullable=True),
        SortField("created_at", Department.created_at, FieldType.DATETIME),
    ),
    search_columns=(Department.code, Department.name_en, Department.name_ar),
    allow_total=True,
)

TEAM_SPEC = QuerySpec(
    tiebreaker=Team.id,
    default_sort=("code",),
    filters=(
        FilterField("status", Team.status, FieldType.CHOICE, choices=STATUSES),
        FilterField("department_id", Team.department_id, FieldType.UUID),
    ),
    sorts=(
        SortField("code", Team.code, _STRING),
        SortField("name_en", Team.name_en, _STRING, nullable=True),
        SortField("name_ar", Team.name_ar, _STRING, nullable=True),
        SortField("created_at", Team.created_at, FieldType.DATETIME),
    ),
    search_columns=(Team.code, Team.name_en, Team.name_ar),
    allow_total=True,
)

JOB_POSITION_SPEC = QuerySpec(
    tiebreaker=JobPosition.id,
    default_sort=("code",),
    filters=(
        FilterField("status", JobPosition.status, FieldType.CHOICE, choices=STATUSES),
        FilterField("department_id", JobPosition.department_id, FieldType.UUID, nullable=True),
        FilterField("grade", JobPosition.grade, _STRING, nullable=True),
    ),
    sorts=(
        SortField("code", JobPosition.code, _STRING),
        SortField("title_en", JobPosition.title_en, _STRING, nullable=True),
        SortField("title_ar", JobPosition.title_ar, _STRING, nullable=True),
        SortField("grade", JobPosition.grade, _STRING, nullable=True),
        SortField("created_at", JobPosition.created_at, FieldType.DATETIME),
    ),
    search_columns=(JobPosition.code, JobPosition.title_en, JobPosition.title_ar),
    allow_total=True,
)

BUSINESS_LOCATION_SPEC = QuerySpec(
    tiebreaker=BusinessLocation.id,
    default_sort=("code",),
    filters=(
        FilterField("status", BusinessLocation.status, FieldType.CHOICE, choices=STATUSES),
        FilterField("branch_id", BusinessLocation.branch_id, FieldType.UUID, nullable=True),
    ),
    sorts=(
        SortField("code", BusinessLocation.code, _STRING),
        SortField("name_en", BusinessLocation.name_en, _STRING, nullable=True),
        SortField("name_ar", BusinessLocation.name_ar, _STRING, nullable=True),
        SortField("created_at", BusinessLocation.created_at, FieldType.DATETIME),
    ),
    search_columns=(
        BusinessLocation.code,
        BusinessLocation.name_en,
        BusinessLocation.name_ar,
        BusinessLocation.address_line,
    ),
    allow_total=True,
)

COST_CENTER_SPEC = QuerySpec(
    tiebreaker=CostCenter.id,
    default_sort=("code",),
    filters=(
        FilterField("status", CostCenter.status, FieldType.CHOICE, choices=STATUSES),
        FilterField("parent_id", CostCenter.parent_id, FieldType.UUID, nullable=True),
    ),
    sorts=(
        SortField("code", CostCenter.code, _STRING),
        SortField("name_en", CostCenter.name_en, _STRING, nullable=True),
        SortField("name_ar", CostCenter.name_ar, _STRING, nullable=True),
        SortField("created_at", CostCenter.created_at, FieldType.DATETIME),
    ),
    search_columns=(CostCenter.code, CostCenter.name_en, CostCenter.name_ar),
    allow_total=True,
)
