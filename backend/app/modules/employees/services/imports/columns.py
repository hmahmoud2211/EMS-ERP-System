"""The columns of a file of employees, and how each cell is read (D-112)."""

from collections.abc import Mapping
from enum import StrEnum
from typing import Final

from app.modules.employees.models import Employee, EmploymentType
from app.modules.organizations.interface import Branch, Department, JobPosition, Team
from app.shared.services.imports.cells import (
    Column,
    as_code,
    digits,
    read_date,
    read_whole_number,
    read_yes_or_no,
)


class ImportColumn(StrEnum):
    """In the order the app suggests them."""

    EMPLOYEE_CODE = "employee_code"
    FULL_NAME_EN = "full_name_en"
    FULL_NAME_AR = "full_name_ar"
    WORK_EMAIL = "work_email"
    WORK_PHONE = "work_phone"
    BRANCH = "branch"
    DEPARTMENT = "department"
    TEAM = "team"
    JOB_POSITION = "job_position"
    MANAGER = "manager"
    IS_DEPARTMENT_HEAD = "is_department_head"
    IS_TEAM_LEAD = "is_team_lead"
    JOINED_ON = "joined_on"
    EMPLOYMENT_TYPE = "employment_type"
    CONTRACT_REFERENCE = "contract_reference"
    CONTRACT_STARTS_ON = "contract_starts_on"
    CONTRACT_ENDS_ON = "contract_ends_on"
    PROBATION_ENDS_ON = "probation_ends_on"
    NOTICE_DAYS = "notice_days"


# An employee needs these. Without its heading, a column can't have them.
REQUIRED_COLUMNS: Final = (
    ImportColumn.EMPLOYEE_CODE,
    ImportColumn.BRANCH,
    ImportColumn.DEPARTMENT,
    ImportColumn.JOINED_ON,
)

EMPLOYEE_COLUMNS: Final[Mapping[ImportColumn, Column]] = {
    ImportColumn.EMPLOYEE_CODE: Column("employee_code"),
    ImportColumn.FULL_NAME_EN: Column("full_name_en"),
    ImportColumn.FULL_NAME_AR: Column("full_name_ar"),
    ImportColumn.WORK_EMAIL: Column("work_email"),
    ImportColumn.WORK_PHONE: Column("work_phone", digits),
    ImportColumn.BRANCH: Column("branch_id", as_code, Branch),
    ImportColumn.DEPARTMENT: Column("department_id", as_code, Department),
    ImportColumn.TEAM: Column("team_id", as_code, Team),
    ImportColumn.JOB_POSITION: Column("job_position_id", as_code, JobPosition),
    ImportColumn.IS_DEPARTMENT_HEAD: Column("is_department_head", read_yes_or_no),
    ImportColumn.IS_TEAM_LEAD: Column("is_team_lead", read_yes_or_no),
    ImportColumn.JOINED_ON: Column("joined_on", read_date),
}
# Who may be in the file themselves, so this one is looked up last.
MANAGER: Final = Column("manager_employee_id", as_code, Employee)
# A row with any of these brings a contract too.
CONTRACT_COLUMNS: Final[Mapping[ImportColumn, Column]] = {
    ImportColumn.EMPLOYMENT_TYPE: Column("employment_type_id", as_code, EmploymentType),
    ImportColumn.CONTRACT_REFERENCE: Column("reference"),
    ImportColumn.CONTRACT_STARTS_ON: Column("starts_on", read_date),
    ImportColumn.CONTRACT_ENDS_ON: Column("ends_on", read_date),
    ImportColumn.PROBATION_ENDS_ON: Column("probation_ends_on", read_date),
    ImportColumn.NOTICE_DAYS: Column("notice_days", read_whole_number),
}
COLUMNS: Final[Mapping[ImportColumn, Column]] = {
    **EMPLOYEE_COLUMNS,
    ImportColumn.MANAGER: MANAGER,
    **CONTRACT_COLUMNS,
}
