"""Modules import each other only through `interface.py` (ARCHITECTURE §6.2, §6.4).

A module's tests may also reuse another module's test package (factories, fixtures), D-057.
"""

import ast
from pathlib import Path

import pytest

from app.modules import INSTALLED_MODULES

MODULES_ROOT = Path(__file__).resolve().parents[2] / "app" / "modules"


def _imported_modules(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    imported: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            imported += [f"{node.module}.{alias.name}" for alias in node.names]
    return imported


def _allowed(owner: str, imported: str, *, in_tests: bool) -> bool:
    parts = imported.split(".")
    if parts[:2] != ["app", "modules"] or len(parts) < 4 or parts[2] == owner:
        return True
    return parts[3] == "interface" or (in_tests and parts[3] == "tests")


@pytest.mark.parametrize("module_id", INSTALLED_MODULES)
def test_modules_reach_each_other_only_through_their_interfaces(module_id: str) -> None:
    root = MODULES_ROOT / module_id
    violations = [
        f"{path.relative_to(MODULES_ROOT)}: {imported}"
        for path in sorted(root.rglob("*.py"))
        for imported in _imported_modules(path)
        if not _allowed(module_id, imported, in_tests="tests" in path.relative_to(root).parts)
    ]
    assert violations == []


def test_the_rule_catches_a_direct_import() -> None:
    assert not _allowed("employees", "app.modules.organizations.models.Team", in_tests=False)
    assert not _allowed("employees", "app.modules.organizations.tests.factories", in_tests=False)
    assert _allowed("employees", "app.modules.organizations.tests.factories", in_tests=True)
    assert _allowed("employees", "app.modules.organizations.interface.Team", in_tests=False)
    assert _allowed("employees", "app.modules.employees.models.Employee", in_tests=False)


def test_no_module_imports_the_command_line_tools() -> None:
    """`app/cli` composes the modules, like the app factory (D-075): it is never imported back."""
    violations = [
        f"{path.relative_to(MODULES_ROOT)}: {imported}"
        for path in sorted(MODULES_ROOT.rglob("*.py"))
        for imported in _imported_modules(path)
        if imported == "app.cli" or imported.startswith("app.cli.")
    ]
    assert violations == []
