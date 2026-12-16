"""Access declarations shared by the module's routers (API_CONVENTIONS §17)."""

from typing import Annotated, Any

from fastapi import Depends

from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, require_permission
from app.modules.employees import permissions

TAGS: list[str | Any] = ["employees"]
CONFLICT_RESPONSES = error_responses(409)

CanViewDirectory = Annotated[AccessContext, Depends(require_permission(permissions.DIRECTORY_VIEW))]
CanView = Annotated[AccessContext, Depends(require_permission(permissions.VIEW))]
CanCreate = Annotated[AccessContext, Depends(require_permission(permissions.CREATE))]
CanUpdate = Annotated[AccessContext, Depends(require_permission(permissions.UPDATE))]
CanDelete = Annotated[AccessContext, Depends(require_permission(permissions.DELETE))]
CanViewContracts = Annotated[AccessContext, Depends(require_permission(permissions.CONTRACTS_VIEW))]
CanManageContracts = Annotated[
    AccessContext, Depends(require_permission(permissions.CONTRACTS_MANAGE))
]
CanManageEmploymentTypes = Annotated[
    AccessContext, Depends(require_permission(permissions.EMPLOYMENT_TYPES_MANAGE))
]
CanViewPersonalDetails = Annotated[
    AccessContext, Depends(require_permission(permissions.PERSONAL_DETAILS_VIEW))
]
CanManagePersonalDetails = Annotated[
    AccessContext, Depends(require_permission(permissions.PERSONAL_DETAILS_MANAGE))
]
CanViewNationalId = Annotated[
    AccessContext, Depends(require_permission(permissions.NATIONAL_ID_VIEW))
]
