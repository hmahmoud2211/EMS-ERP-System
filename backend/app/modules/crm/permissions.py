"""Permissions of the `crm` module (PERMISSIONS §4.3, D-121, D-122).

Their descriptions are `permissions.crm.*` in the module's catalogs. A scope reaches the records of
the people in it, and allows changing those too: a customer is its account manager's, and a lead or
an opportunity its sales representative's, not the organization's set-up.
"""

from typing import Final

from app.core.permissions import PermissionDefinition
from app.shared.services.configuration import FeatureFlagDefinition

MODULE_ID: Final = "crm"

VIEW: Final = "crm.view"
CREATE: Final = "crm.create"
UPDATE: Final = "crm.update"
DELETE: Final = "crm.delete"
# The lists that the organization sets up: segments, sources, stages, and reasons.
PIPELINE_MANAGE: Final = "crm.pipeline.manage"
# Calls, meetings, and follow-ups, of whoever the scope reaches.
ACTIVITIES_MANAGE: Final = "crm.activities.manage"

PERMISSIONS: Final = (
    PermissionDefinition(VIEW),
    PermissionDefinition(CREATE),
    PermissionDefinition(UPDATE),
    PermissionDefinition(DELETE),
    PermissionDefinition(PIPELINE_MANAGE),
    PermissionDefinition(ACTIVITIES_MANAGE),
)

# Off until the owner signs Phase 4 off (MODULE_REGISTRY §5).
MODULE_FLAG: Final = FeatureFlagDefinition("module.crm", default=False)
