"""Access declarations shared by the module's routers (API_CONVENTIONS §17)."""

from typing import Annotated, Any, Final

from fastapi import Depends, Request

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, Caller, require_permission
from app.core.resources import Resources
from app.modules.procurement import permissions
from app.modules.procurement.services.bank_accounts import SupplierBankAccountService
from app.modules.procurement.services.desk import SupplierDesk
from app.modules.procurement.services.invoice_desk import InvoiceDesk
from app.modules.procurement.services.order_desk import OrderDesk
from app.modules.procurement.services.receipt_desk import ReceiptDesk
from app.modules.procurement.services.request_desk import RequestDesk
from app.modules.procurement.services.rfq_desk import RfqDesk, for_the_organization
from app.shared.registries import get_registry
from app.shared.services.encryption import secret_box_for
from app.shared.services.records import organization_wide_scope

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

CanManageRfqs = Annotated[AccessContext, Depends(require_permission(permissions.RFQS_MANAGE))]
CanManageOrders = Annotated[AccessContext, Depends(require_permission(permissions.ORDERS_CREATE))]
CanReceive = Annotated[AccessContext, Depends(require_permission(permissions.RECEIPTS_CREATE))]
CanInspect = Annotated[AccessContext, Depends(require_permission(permissions.INSPECTIONS_RECORD))]

CanViewInvoices = Annotated[
    AccessContext, Depends(require_permission(permissions.SUPPLIER_INVOICES_VIEW))
]
CanManageInvoices = Annotated[
    AccessContext, Depends(require_permission(permissions.SUPPLIER_INVOICES_MANAGE))
]
CanDecideInvoices = Annotated[
    AccessContext, Depends(require_permission(permissions.MATCH_EXCEPTIONS_APPROVE))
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


def rfq_desk(session: DbSession, access: Caller, request: Request) -> RfqDesk:
    return RfqDesk(RequestDesk(session, get_registry(request.app), access))


def _rfqs(session: DbSession, access: CanManageRfqs, request: Request) -> RfqDesk:
    return for_the_organization(rfq_desk(session, access, request), access)


def _quoted(session: DbSession, access: CanViewPrices, request: Request) -> RfqDesk:
    return for_the_organization(rfq_desk(session, access, request), access)


def order_desk(session: DbSession, access: Caller, request: Request) -> OrderDesk:
    return OrderDesk(rfq_desk(session, access, request))


def _orders(session: DbSession, access: CanManageOrders, request: Request) -> OrderDesk:
    organization_wide_scope(access)
    return order_desk(session, access, request)


def _receipts(session: DbSession, access: CanView, request: Request) -> ReceiptDesk:
    return ReceiptDesk(order_desk(session, access, request))


def _receiving(session: DbSession, access: CanReceive, request: Request) -> ReceiptDesk:
    return ReceiptDesk(order_desk(session, access, request))


def _inspecting(session: DbSession, access: CanInspect, request: Request) -> ReceiptDesk:
    return ReceiptDesk(order_desk(session, access, request))


def _invoices(session: DbSession, access: AccessContext, request: Request) -> InvoiceDesk:
    organization_wide_scope(access)
    return InvoiceDesk(ReceiptDesk(order_desk(session, access, request)))


def _viewing(session: DbSession, access: CanViewInvoices, request: Request) -> InvoiceDesk:
    return _invoices(session, access, request)


def _entering(session: DbSession, access: CanManageInvoices, request: Request) -> InvoiceDesk:
    return _invoices(session, access, request)


def _deciding(session: DbSession, access: CanDecideInvoices, request: Request) -> InvoiceDesk:
    return _invoices(session, access, request)


ViewDesk = Annotated[SupplierDesk, Depends(_view)]
ManageDesk = Annotated[SupplierDesk, Depends(_manage)]
ApproveDesk = Annotated[SupplierDesk, Depends(_approve)]
PriceDesk = Annotated[SupplierDesk, Depends(_prices)]
Accounts = Annotated[SupplierBankAccountService, Depends(_accounts)]
ManageRfqs = Annotated[RfqDesk, Depends(_rfqs)]
ManageOrders = Annotated[OrderDesk, Depends(_orders)]
ViewReceipts = Annotated[ReceiptDesk, Depends(_receipts)]
ReceiveGoods = Annotated[ReceiptDesk, Depends(_receiving)]
InspectGoods = Annotated[ReceiptDesk, Depends(_inspecting)]
ViewInvoices = Annotated[InvoiceDesk, Depends(_viewing)]
ManageInvoices = Annotated[InvoiceDesk, Depends(_entering)]
DecideInvoices = Annotated[InvoiceDesk, Depends(_deciding)]
QuotedPrices = Annotated[RfqDesk, Depends(_quoted)]
