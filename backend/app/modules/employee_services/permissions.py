"""Permissions of the `employee_services` module (PERMISSIONS §4.3, D-111).

Their descriptions are `permissions.employee_services.*` in the module's catalogs. A scope reaches
the services of the departments in it. Asking for a service, and following what becomes of it, need
no permission of this module (PERMISSIONS §6.2).
"""

from typing import Final

from app.core.permissions import PermissionDefinition
from app.shared.services.configuration import FeatureFlagDefinition

MODULE_ID: Final = "employee_services"

VIEW: Final = "employee_services.view"
FULFIL: Final = "employee_services.requests.fulfil"
CATALOGUE_MANAGE: Final = "employee_services.catalogue.manage"

PERMISSIONS: Final = (
    PermissionDefinition(VIEW),
    PermissionDefinition(FULFIL),
    PermissionDefinition(CATALOGUE_MANAGE),
)

# Off until the owner signs Phase 3 off (D-099).
MODULE_FLAG: Final = FeatureFlagDefinition("module.employee_services", default=False)
