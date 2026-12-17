"""Permissions of the `leave` module (PERMISSIONS §4.3, D-107).

Their descriptions are `permissions.leave.*` in the module's catalogs. One's own balances and
requests need no permission (PERMISSIONS §6.2), and the team's calendar never shows what kind of
leave somebody is on.

`leave.export` is registered when what it guards is built, with the export service.
"""

from typing import Final

from app.core.permissions import PermissionDefinition
from app.shared.services.configuration import FeatureFlagDefinition

MODULE_ID: Final = "leave"

VIEW: Final = "leave.view"
TYPES_MANAGE: Final = "leave.types.manage"
POLICIES_MANAGE: Final = "leave.policies.manage"
REQUESTS_MANAGE: Final = "leave.requests.manage"
BALANCES_ADJUST: Final = "leave.balances.adjust"
CALENDAR_VIEW: Final = "leave.calendar.view"
DOCUMENTS_VIEW: Final = "leave.documents.view"

PERMISSIONS: Final = (
    PermissionDefinition(VIEW),
    PermissionDefinition(TYPES_MANAGE),
    PermissionDefinition(POLICIES_MANAGE),
    PermissionDefinition(REQUESTS_MANAGE),
    PermissionDefinition(BALANCES_ADJUST, sensitive=True),
    PermissionDefinition(CALENDAR_VIEW),
    # A medical certificate, for one (D-101).
    PermissionDefinition(DOCUMENTS_VIEW, sensitive=True),
)

# Off until the owner signs Phase 3 off (D-099).
MODULE_FLAG: Final = FeatureFlagDefinition("module.leave", default=False)
