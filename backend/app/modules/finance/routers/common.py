"""Access declarations shared by the module's routers (API_CONVENTIONS §17).

Every finance endpoint needs an organization-wide grant, for reading too: the ledger has no
narrower part. Locking a period and changing the finance settings also need step-up.
"""

from typing import Annotated, Any

from fastapi import Depends

from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, require_permission, require_recent_authentication
from app.modules.finance import permissions

TAGS: list[str | Any] = ["finance"]
CONFLICT_RESPONSES = error_responses(409, 422)
STEP_UP = [Depends(require_recent_authentication)]

CanView = Annotated[AccessContext, Depends(require_permission(permissions.VIEW))]
CanViewAccounts = Annotated[AccessContext, Depends(require_permission(permissions.ACCOUNTS_VIEW))]
CanManageAccounts = Annotated[
    AccessContext, Depends(require_permission(permissions.ACCOUNTS_MANAGE))
]
CanManageFiscalYears = Annotated[
    AccessContext, Depends(require_permission(permissions.FISCAL_YEARS_MANAGE))
]
CanLockPeriods = Annotated[AccessContext, Depends(require_permission(permissions.PERIODS_LOCK))]
CanManageRates = Annotated[
    AccessContext, Depends(require_permission(permissions.EXCHANGE_RATES_MANAGE))
]
CanViewEntries = Annotated[AccessContext, Depends(require_permission(permissions.ENTRIES_VIEW))]
CanCreateEntries = Annotated[AccessContext, Depends(require_permission(permissions.ENTRIES_CREATE))]
CanPostEntries = Annotated[AccessContext, Depends(require_permission(permissions.ENTRIES_POST))]
CanReverseEntries = Annotated[
    AccessContext, Depends(require_permission(permissions.ENTRIES_REVERSE))
]
CanViewAnalyticAccounts = Annotated[
    AccessContext, Depends(require_permission(permissions.ANALYTIC_ACCOUNTS_VIEW))
]
CanManageSettings = Annotated[
    AccessContext, Depends(require_permission(permissions.SETTINGS_MANAGE))
]
