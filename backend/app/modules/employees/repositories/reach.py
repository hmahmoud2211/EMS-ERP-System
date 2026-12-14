"""Narrow data scopes over employee records (PERMISSIONS §3, D-072).

An employee is in reach when their branch, their department's subtree, their record, or their
account is one the caller's grant reaches. The same filter scopes the records themselves, the
directory, and (through the placement provider) the accounts `users` shows.
"""

from sqlalchemy import ColumnElement, or_, select

from app.modules.employees.models import Employee
from app.modules.organizations.interface import Department
from app.shared.services.scope import Reach


def in_reach(reach: Reach) -> ColumnElement[bool]:
    departments = select(Department.id).where(reach.in_departments(Department.path))
    return or_(
        reach.in_branches(Employee.branch_id),
        Employee.department_id.in_(departments),
        reach.among_employees(Employee.id),
        reach.among_users(Employee.user_id),
    )
