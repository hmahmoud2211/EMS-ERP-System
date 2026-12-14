"""Organization isolation (ARCHITECTURE §8): the scope every repository query is filtered by.

An OrgScope comes from the caller's AccessContext, never from the request body or query string.
Filters chosen by the client can only narrow it (API_CONVENTIONS §6).
"""

import uuid
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from sqlalchemy import ColumnElement


class DataScope(StrEnum):
    """How far a permission reaches (PERMISSIONS §3). `all` spans every organization."""

    OWN = "own"
    TEAM = "team"
    PROJECT = "project"
    DEPARTMENT = "department"
    BRANCH = "branch"
    ORGANIZATION = "organization"
    ALL = "all"


_ORGANIZATION_WIDE = frozenset({DataScope.ORGANIZATION, DataScope.ALL})


@dataclass(frozen=True)
class OrgScope:
    organization_id: uuid.UUID
    data_scope: DataScope

    @property
    def is_organization_wide(self) -> bool:
        """True when the grant covers every record of the active organization."""
        return self.data_scope in _ORGANIZATION_WIDE

    @property
    def spans_all_organizations(self) -> bool:
        return self.data_scope is DataScope.ALL

    def where(self, organization_column: Any) -> ColumnElement[bool]:
        """The isolation filter: rows of the active organization only."""
        clause: ColumnElement[bool] = organization_column == self.organization_id
        return clause
