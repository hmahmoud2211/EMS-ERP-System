"""Access declarations shared by the module's routers (API_CONVENTIONS §17).

Every settings endpoint needs an organization-wide grant: the settings are the organization's.
The bootstrap and the reference lists need only a signed-in user.
"""

from typing import Annotated, Any

from fastapi import Depends

from app.core.permissions import AccessContext, require_permission, require_recent_authentication
from app.modules.settings import permissions

TAGS: list[str | Any] = ["settings"]
STEP_UP = [Depends(require_recent_authentication)]

CanView = Annotated[AccessContext, Depends(require_permission(permissions.VIEW))]
CanManageModules = Annotated[AccessContext, Depends(require_permission(permissions.MODULES_MANAGE))]
CanManageFlags = Annotated[
    AccessContext, Depends(require_permission(permissions.FEATURE_FLAGS_MANAGE))
]
CanManagePasswordPolicy = Annotated[
    AccessContext, Depends(require_permission(permissions.PASSWORD_POLICY_MANAGE))
]
CanManageBranding = Annotated[
    AccessContext, Depends(require_permission(permissions.BRANDING_MANAGE))
]
CanManageSequences = Annotated[
    AccessContext, Depends(require_permission(permissions.SEQUENCES_MANAGE))
]
CanManageCurrencies = Annotated[
    AccessContext, Depends(require_permission(permissions.CURRENCIES_MANAGE))
]
