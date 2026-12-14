"""Permissions of the `employees` module (PERMISSIONS §4.1).

`employees.export` comes with the shared export service, which doesn't exist yet. The Phase 3 field
permissions (salary, bank accounts, national id, medical) come with those fields.
"""

from typing import Final

from app.core.permissions import PermissionDefinition

MODULE_ID: Final = "employees"

DIRECTORY_VIEW: Final = "employees.directory.view"
VIEW: Final = "employees.view"
CREATE: Final = "employees.create"
UPDATE: Final = "employees.update"
DELETE: Final = "employees.delete"

PERMISSIONS: Final = (
    PermissionDefinition(
        DIRECTORY_VIEW, "View the employee directory: names, positions, departments, work contacts"
    ),
    PermissionDefinition(VIEW, "View full employee records, including placement and status"),
    PermissionDefinition(CREATE, "Create employee records"),
    PermissionDefinition(
        UPDATE, "Update employee records: placement, manager, head and lead flags, status"
    ),
    PermissionDefinition(DELETE, "Delete employee records that nothing refers to"),
)
