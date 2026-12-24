"""Access declarations shared by the module's routers (API_CONVENTIONS §17)."""

from typing import Annotated, Any, Final

from fastapi import Depends

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, require_permission
from app.core.resources import Resources
from app.modules.procurement import permissions
from app.modules.procurement.services.bank_accounts import SupplierBankAccountService
from app.modules.procurement.services.desk import SupplierDesk
from app.shared.services.encryption import secret_box_for

TAGS: list[str | Any] = ["procurement"]
CONFLICT_RESPONSES: Final = error_responses(409)

CanView = Annotated[AccessContext, Depends(require_permission(permissions.VIEW))]
CanManageSuppliers = Annotated[
    AccessContext, Depends(require_permission(permissions.SUPPLIERS_MANAGE))
]
CanApproveSuppliers = Annotated[
    AccessContext, Depends(require_permission(permissions.SUPPLIERS_APPROVE))
]
CanViewPrices = Annotated[AccessContext, Depends(require_permission(permissions.PRICES_VIEW))]
CanManageBankDetails = Annotated[
    AccessContext, Depends(require_permission(permissions.BANK_DETAILS_MANAGE))
]


def _view(session: DbSession, access: CanView) -> SupplierDesk:
    return SupplierDesk(session, access)


def _manage(session: DbSession, access: CanManageSuppliers) -> SupplierDesk:
    return SupplierDesk(session, access)


def _approve(session: DbSession, access: CanApproveSuppliers) -> SupplierDesk:
    return SupplierDesk(session, access)


def _prices(session: DbSession, access: CanViewPrices) -> SupplierDesk:
    return SupplierDesk(session, access)


def _accounts(
    session: DbSession, access: CanManageBankDetails, resources: Resources
) -> SupplierBankAccountService:
    return SupplierBankAccountService(session, access, secret_box_for(resources.settings))


ViewDesk = Annotated[SupplierDesk, Depends(_view)]
ManageDesk = Annotated[SupplierDesk, Depends(_manage)]
ApproveDesk = Annotated[SupplierDesk, Depends(_approve)]
PriceDesk = Annotated[SupplierDesk, Depends(_prices)]
Accounts = Annotated[SupplierBankAccountService, Depends(_accounts)]
