"""List-endpoint specifications: allowlisted filters, sorts, and search (API_CONVENTIONS §6)."""

from app.modules.employees.enums import EmployeeStatus, SkillKind
from app.modules.employees.models import Employee, EmploymentType, Skill
from app.modules.organizations.interface import RecordStatus
from app.shared.services.query import FieldType, FilterField, QuerySpec, SortField

_STRING = FieldType.STRING
_UUID = FieldType.UUID
_NAME_SORTS = (
    SortField("full_name_en", Employee.full_name_en, _STRING, nullable=True),
    SortField("full_name_ar", Employee.full_name_ar, _STRING, nullable=True),
)

EMPLOYEE_SPEC = QuerySpec(
    tiebreaker=Employee.id,
    default_sort=("employee_code",),
    filters=(
        FilterField("status", Employee.status, FieldType.CHOICE, choices=tuple(EmployeeStatus)),
        FilterField("branch_id", Employee.branch_id, _UUID),
        FilterField("department_id", Employee.department_id, _UUID),
        FilterField("team_id", Employee.team_id, _UUID, nullable=True),
        FilterField("job_position_id", Employee.job_position_id, _UUID, nullable=True),
        FilterField("manager_employee_id", Employee.manager_employee_id, _UUID, nullable=True),
        FilterField("is_department_head", Employee.is_department_head, FieldType.BOOLEAN),
        FilterField("is_team_lead", Employee.is_team_lead, FieldType.BOOLEAN),
        FilterField("joined_on", Employee.joined_on, FieldType.DATE),
    ),
    sorts=(
        SortField("employee_code", Employee.employee_code, _STRING),
        *_NAME_SORTS,
        SortField("joined_on", Employee.joined_on, FieldType.DATE),
        SortField("created_at", Employee.created_at, FieldType.DATETIME),
    ),
    search_columns=(
        Employee.employee_code,
        Employee.full_name_en,
        Employee.full_name_ar,
        Employee.work_email,
    ),
    allow_total=True,
)

# The employees of another module's list, such as a day's attendance (D-104).
EMPLOYED_SPEC = QuerySpec(
    tiebreaker=Employee.id,
    default_sort=("employee_code",),
    filters=(
        FilterField("branch_id", Employee.branch_id, _UUID),
        FilterField("department_id", Employee.department_id, _UUID),
        FilterField("team_id", Employee.team_id, _UUID, nullable=True),
        FilterField("manager_employee_id", Employee.manager_employee_id, _UUID, nullable=True),
    ),
    sorts=(SortField("employee_code", Employee.employee_code, _STRING), *_NAME_SORTS),
    search_columns=(Employee.employee_code, Employee.full_name_en, Employee.full_name_ar),
    allow_total=True,
)

DIRECTORY_SPEC = QuerySpec(
    tiebreaker=Employee.id,
    default_sort=("full_name_en",),
    filters=(
        FilterField("department_id", Employee.department_id, _UUID),
        FilterField("job_position_id", Employee.job_position_id, _UUID, nullable=True),
        # The people who can sign in: `user_id__isnull=false`, such as to delegate to one.
        FilterField("user_id", Employee.user_id, _UUID, nullable=True),
    ),
    sorts=_NAME_SORTS,
    search_columns=(Employee.full_name_en, Employee.full_name_ar, Employee.work_email),
)

EMPLOYMENT_TYPE_SPEC = QuerySpec(
    tiebreaker=EmploymentType.id,
    default_sort=("code",),
    filters=(
        FilterField("status", EmploymentType.status, FieldType.CHOICE, choices=tuple(RecordStatus)),
    ),
    sorts=(SortField("code", EmploymentType.code, _STRING),),
    search_columns=(EmploymentType.code, EmploymentType.name_en, EmploymentType.name_ar),
)

SKILL_SPEC = QuerySpec(
    tiebreaker=Skill.id,
    default_sort=("code",),
    filters=(
        FilterField("kind", Skill.kind, FieldType.CHOICE, choices=tuple(SkillKind)),
        FilterField("status", Skill.status, FieldType.CHOICE, choices=tuple(RecordStatus)),
    ),
    sorts=(SortField("code", Skill.code, _STRING),),
    search_columns=(Skill.code, Skill.name_en, Skill.name_ar),
)
