"""Access declarations shared by the module's routers (API_CONVENTIONS §17)."""

from typing import Annotated, Any, Final

from fastapi import Depends

from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, Member, require_membership, require_permission
from app.modules.inventory import permissions

TAGS: list[str | Any] = ["inventory"]
CONFLICT_RESPONSES: Final = error_responses(409)

CanView = Annotated[AccessContext, Depends(require_permission(permissions.VIEW))]
# Units of measure are words that other modules count in too, such as whoever asks for a purchase
# without seeing the catalogue (D-172).
IsMember = Annotated[Member, Depends(require_membership(permissions.MODULE_ID))]
CanManageProducts = Annotated[
    AccessContext, Depends(require_permission(permissions.PRODUCTS_MANAGE))
]
CanManageWarehouses = Annotated[
    AccessContext, Depends(require_permission(permissions.WAREHOUSES_MANAGE))
]
CanMoveStock = Annotated[AccessContext, Depends(require_permission(permissions.MOVES_CREATE))]
CanReserveStock = Annotated[
    AccessContext, Depends(require_permission(permissions.RESERVATIONS_MANAGE))
]
CanCountStock = Annotated[AccessContext, Depends(require_permission(permissions.COUNTS_MANAGE))]
CanApproveAdjustments = Annotated[
    AccessContext, Depends(require_permission(permissions.ADJUSTMENTS_APPROVE))
]
CanApproveNegativeStock = Annotated[
    AccessContext, Depends(require_permission(permissions.NEGATIVE_STOCK_APPROVE))
]
