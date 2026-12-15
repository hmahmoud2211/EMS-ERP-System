"""Schemas for the department tree.

A department may be limited to one branch. A sub-department of a branch-limited department must be
in the same branch. Changing `parent_id` moves the department together with its whole subtree.
`cost_center_id` is where its costs go unless a document names another.
"""

import uuid
from typing import ClassVar

from app.modules.organizations.schemas.common import (
    BranchSummary,
    CostCenterSummary,
    DepartmentSummary,
    StructureRead,
)
from app.shared.schemas.base import RequestSchema, UpdateSchema
from app.shared.schemas.fields import Code, Name


class DepartmentCreate(RequestSchema):
    """At least one name is required. Omit `parent_id` for a top-level department."""

    code: Code
    name_en: Name | None = None
    name_ar: Name | None = None
    branch_id: uuid.UUID | None = None
    parent_id: uuid.UUID | None = None
    cost_center_id: uuid.UUID | None = None


class DepartmentUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"code"})

    code: Code | None = None
    name_en: Name | None = None
    name_ar: Name | None = None
    branch_id: uuid.UUID | None = None
    parent_id: uuid.UUID | None = None
    cost_center_id: uuid.UUID | None = None


class DepartmentRead(StructureRead):
    name_en: str | None
    name_ar: str | None
    branch: BranchSummary | None
    parent: DepartmentSummary | None
    cost_center: CostCenterSummary | None
