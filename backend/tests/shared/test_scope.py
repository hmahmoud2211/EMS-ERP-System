"""Data scopes and reach (PERMISSIONS §3, D-072): the filters narrow grants apply."""

import uuid

import pytest
from sqlalchemy import column, false, literal, select, table
from sqlalchemy.dialects import postgresql
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.services.scope import SCOPE_ORDER, DataScope, OrgScope, Reach, widest

rows = table("rows", column("branch_id"), column("path"), column("employee_id"))


def sql(clause: object) -> str:
    statement = select(rows.c.branch_id).where(clause)  # type: ignore[arg-type]
    compiled = statement.compile(
        dialect=postgresql.dialect(),  # type: ignore[no-untyped-call]
        compile_kwargs={"literal_binds": True},
    )
    return str(compiled).split("WHERE ", 1)[1]


def test_scopes_run_from_narrowest_to_widest() -> None:
    assert [s.value for s in SCOPE_ORDER] == [
        "own",
        "team",
        "project",
        "department",
        "branch",
        "organization",
        "all",
    ]
    assert widest([DataScope.TEAM, DataScope.BRANCH, DataScope.OWN]) is DataScope.BRANCH


def test_reaches_add_up() -> None:
    a, b = uuid.uuid7(), uuid.uuid7()
    combined = Reach(branch_ids=frozenset({a}), department_paths=frozenset({"/x/"})) | Reach(
        branch_ids=frozenset({b}), user_ids=frozenset({a})
    )
    assert combined == Reach(frozenset({a, b}), frozenset({"/x/"}), frozenset(), frozenset({a}))


def test_an_empty_reach_matches_nothing() -> None:
    empty = Reach()
    for clause in (
        empty.in_branches(rows.c.branch_id),
        empty.in_departments(rows.c.path),
        empty.among_employees(rows.c.employee_id),
        empty.among_users(rows.c.employee_id),
    ):
        assert sql(clause) == sql(false())


@pytest.mark.parametrize(
    ("path", "reached"),
    [
        ("/a_b/", True),
        ("/a_b/c/", True),
        ("/aXb/", False),
        ("/a_bc/", False),
        ("/cX/", False),
        ("/c%/d/", True),
        ("/b/a_b/", False),
    ],
)
async def test_departments_reach_their_subtree_and_nothing_else(
    db_session: AsyncSession, path: str, reached: bool
) -> None:
    """A path is matched as a prefix, and `%` and `_` in it are literal, never patterns."""
    reach = Reach(department_paths=frozenset({"/a_b/", "/c%/"}))
    result = await db_session.execute(select(reach.in_departments(literal(path))))
    assert result.scalar_one() is reached


@pytest.mark.parametrize(
    ("scope", "organization_wide", "all_organizations"),
    [
        (DataScope.OWN, False, False),
        (DataScope.BRANCH, False, False),
        (DataScope.ORGANIZATION, True, False),
        (DataScope.ALL, True, True),
    ],
)
def test_org_scope_flags(
    scope: DataScope, organization_wide: bool, all_organizations: bool
) -> None:
    org = OrgScope(uuid.uuid7(), scope)
    assert (org.is_organization_wide, org.spans_all_organizations) == (
        organization_wide,
        all_organizations,
    )


def test_a_narrow_scope_without_a_reach_reaches_nothing() -> None:
    """The reach is never None below organization: a missing one means an empty one."""
    reach = Reach(branch_ids=frozenset({uuid.uuid7()}))
    assert OrgScope(uuid.uuid7(), DataScope.ORGANIZATION, reach).narrow_reach is None
    assert OrgScope(uuid.uuid7(), DataScope.BRANCH).narrow_reach == Reach()
    assert OrgScope(uuid.uuid7(), DataScope.BRANCH, reach).narrow_reach == reach
