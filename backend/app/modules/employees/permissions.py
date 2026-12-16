"""Permissions of the `employees` module (PERMISSIONS §4.1).

Their descriptions are `permissions.employees.*` in the module's catalogs.

Contracts, personal details, the national ID, and bank accounts each have their own (D-100,
D-101): `employees.view` opens none of them. Qualifications, certificates, experience, and skills
are part of the everyday record, so `employees.view` and `employees.update` cover them. A file is
as open as the record it belongs to. `employees.export` comes with the shared export service,
which doesn't exist yet.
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
BANK_ACCOUNTS_VIEW: Final = "employees.bank_accounts.view"
BANK_ACCOUNTS_MANAGE: Final = "employees.bank_accounts.manage"
SKILLS_MANAGE: Final = "employees.skills.manage"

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
    PermissionDefinition(BANK_ACCOUNTS_VIEW, sensitive=True),
    PermissionDefinition(BANK_ACCOUNTS_MANAGE, sensitive=True),
    PermissionDefinition(SKILLS_MANAGE),
)
