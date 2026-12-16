"""Permissions of the `employees` module (PERMISSIONS §4.1).

Their descriptions are `permissions.employees.*` in the module's catalogs.

Contracts, personal details, and the national ID each have their own (D-100): `employees.view`
opens none of them. `employees.export` comes with the shared export service, which doesn't exist
yet. Bank accounts bring their own permissions.
"""

from typing import Final

from app.core.permissions import PermissionDefinition

MODULE_ID: Final = "employees"

DIRECTORY_VIEW: Final = "employees.directory.view"
VIEW: Final = "employees.view"
CREATE: Final = "employees.create"
UPDATE: Final = "employees.update"
DELETE: Final = "employees.delete"
CONTRACTS_VIEW: Final = "employees.contracts.view"
CONTRACTS_MANAGE: Final = "employees.contracts.manage"
EMPLOYMENT_TYPES_MANAGE: Final = "employees.employment_types.manage"
PERSONAL_DETAILS_VIEW: Final = "employees.personal_details.view"
PERSONAL_DETAILS_MANAGE: Final = "employees.personal_details.manage"
NATIONAL_ID_VIEW: Final = "employees.national_id.view"

PERMISSIONS: Final = (
    PermissionDefinition(DIRECTORY_VIEW),
    PermissionDefinition(VIEW),
    PermissionDefinition(CREATE),
    PermissionDefinition(UPDATE),
    PermissionDefinition(DELETE),
    PermissionDefinition(CONTRACTS_VIEW),
    PermissionDefinition(CONTRACTS_MANAGE),
    PermissionDefinition(EMPLOYMENT_TYPES_MANAGE),
    PermissionDefinition(PERSONAL_DETAILS_VIEW, sensitive=True),
    PermissionDefinition(PERSONAL_DETAILS_MANAGE, sensitive=True),
    PermissionDefinition(NATIONAL_ID_VIEW, sensitive=True),
)
