"""Permissions of the `employees` module (PERMISSIONS §4.1).

Their descriptions are `permissions.employees.*` in the module's catalogs.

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
    PermissionDefinition(DIRECTORY_VIEW),
    PermissionDefinition(VIEW),
    PermissionDefinition(CREATE),
    PermissionDefinition(UPDATE),
    PermissionDefinition(DELETE),
)
