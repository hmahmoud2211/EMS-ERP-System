"""Where an employee sits: branch, department, team, and position (D-036).

The records must be in the employee's organization and, when chosen, active. They must also fit
together. If the department is limited to a branch, the employee works in that branch. The team
belongs to the department. The position is organization-wide or belongs to the department.

A later change to the structure (moving a team, limiting a department to a branch) never moves
employees. HR updates their placement, and the next placement change is checked again.

The check holds the organization's usage lock, so a record can't be deactivated between the check
and the commit (`app.shared.services.usage`).
"""

from collections.abc import Collection, Mapping
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import FieldErrorCode
from app.modules.employees.exceptions import EmployeesError, employees_error
from app.modules.organizations.interface import Branch, Department, JobPosition, Team, find
from app.shared.services.records import ReferenceCheck
from app.shared.services.scope import OrgScope
from app.shared.services.usage import lock_usage

PLACEMENT_FIELDS: Final = {
    "branch_id": Branch,
    "department_id": Department,
    "team_id": Team,
    "job_position_id": JobPosition,
}


async def check_placement(
    session: AsyncSession, scope: OrgScope, values: Mapping[str, Any], changed: Collection[str]
) -> None:
    """Validates the placement in `values`. References named in `changed` must also be active."""
    await lock_usage(session, scope.organization_id)
    checks = ReferenceCheck()
    records: dict[str, Any] = {}
    for field, model in PLACEMENT_FIELDS.items():
        if values.get(field) is None:
            continue
        record = await find(session, scope, model, values[field])
        records[field] = checks.check(field, record) if field in changed else record
    checks.raise_if_any()
    mismatched = _mismatched_fields(values, records)
    if mismatched:
        details = [field_detail(field, FieldErrorCode.INVALID_CHOICE) for field in mismatched]
        raise employees_error(EmployeesError.PLACEMENT_MISMATCH, details)


def _mismatched_fields(values: Mapping[str, Any], records: Mapping[str, Any]) -> list[str]:
    department = records.get("department_id")
    if department is None:
        return []
    mismatched = []
    if department.branch_id is not None and department.branch_id != values["branch_id"]:
        mismatched.append("branch_id")
    team = records.get("team_id")
    if team is not None and team.department_id != department.id:
        mismatched.append("team_id")
    position = records.get("job_position_id")
    if position is not None and position.department_id not in (None, department.id):
        mismatched.append("job_position_id")
    return mismatched
