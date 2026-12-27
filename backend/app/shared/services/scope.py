"""Organization isolation (ARCHITECTURE §8): the scope every repository query is filtered by.

An OrgScope comes from the caller's AccessContext, never from the request body or query string.
Filters chosen by the client can only narrow it (API_CONVENTIONS §6).

A grant narrower than the organization carries a Reach: the branches, departments, employees, and
accounts it covers (PERMISSIONS §3, D-072), and the projects (D-135). Each module matches the
anchors it has columns for; a record is in reach when it matches any of them. A narrow
scope without a reach covers nothing.
"""

import uuid
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from sqlalchemy import ColumnElement, false, or_


class DataScope(StrEnum):
    """How far a permission reaches (PERMISSIONS §3). `all` spans every organization."""

    OWN = "own"
    TEAM = "team"
    PROJECT = "project"
    DEPARTMENT = "department"
    BRANCH = "branch"
    ORGANIZATION = "organization"
    ALL = "all"


# Narrowest first: when several grants apply, the widest wins (PERMISSIONS §1).
SCOPE_ORDER: tuple[DataScope, ...] = tuple(DataScope)
_ORGANIZATION_WIDE = frozenset({DataScope.ORGANIZATION, DataScope.ALL})


def widest(scopes: list[DataScope]) -> DataScope:
    return max(scopes, key=SCOPE_ORDER.index)


@dataclass(frozen=True)
class Reach:
    """The records a narrow grant covers, by anchor. Empty sets match nothing."""

    branch_ids: frozenset[uuid.UUID] = field(default_factory=frozenset)
    # Materialized department paths: a department and its sub-departments share the prefix.
    department_paths: frozenset[str] = field(default_factory=frozenset)
    employee_ids: frozenset[uuid.UUID] = field(default_factory=frozenset)
    user_ids: frozenset[uuid.UUID] = field(default_factory=frozenset)
    project_ids: frozenset[uuid.UUID] = field(default_factory=frozenset)

    def __or__(self, other: Reach) -> Reach:
        return Reach(
            self.branch_ids | other.branch_ids,
            self.department_paths | other.department_paths,
            self.employee_ids | other.employee_ids,
            self.user_ids | other.user_ids,
            self.project_ids | other.project_ids,
        )

    def in_branches(self, column: Any) -> ColumnElement[bool]:
        return _among(column, self.branch_ids)

    def in_departments(self, path_column: Any) -> ColumnElement[bool]:
        """Rows whose department path starts with one of the reached paths (the subtrees)."""
        conditions = [
            path_column.startswith(path, autoescape=True) for path in sorted(self.department_paths)
        ]
        return or_(false(), *conditions)

    def among_employees(self, column: Any) -> ColumnElement[bool]:
        return _among(column, self.employee_ids)

    def among_users(self, column: Any) -> ColumnElement[bool]:
        return _among(column, self.user_ids)

    def among_projects(self, column: Any) -> ColumnElement[bool]:
        return _among(column, self.project_ids)


def _among(column: Any, ids: frozenset[uuid.UUID]) -> ColumnElement[bool]:
    if not ids:
        return false()
    condition: ColumnElement[bool] = column.in_(sorted(ids))
    return condition


@dataclass(frozen=True)
class OrgScope:
    organization_id: uuid.UUID
    data_scope: DataScope
    reach: Reach | None = None

    @property
    def is_organization_wide(self) -> bool:
        """True when the grant covers every record of the active organization."""
        return self.data_scope in _ORGANIZATION_WIDE

    @property
    def spans_all_organizations(self) -> bool:
        return self.data_scope is DataScope.ALL

    @property
    def narrow_reach(self) -> Reach | None:
        """The reach to filter by, or None when the scope covers the whole organization."""
        if self.is_organization_wide:
            return None
        return self.reach or Reach()

    def where(self, organization_column: Any) -> ColumnElement[bool]:
        """The isolation filter: rows of the active organization only."""
        clause: ColumnElement[bool] = organization_column == self.organization_id
        return clause
