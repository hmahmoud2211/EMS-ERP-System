"""The module's models (DATABASE_SCHEMA §19)."""

from app.modules.procurement.models.bank_accounts import SupplierBankAccount
from app.modules.procurement.models.invoices import (
    SUPPLIER_INVOICE,
    ProcurementSettings,
    SupplierInvoice,
    SupplierInvoiceLine,
)
from app.modules.procurement.models.landed_costs import LANDED_COST, LandedCost, LandedCostLine
from app.modules.procurement.models.orders import (
    PURCHASE_ORDER,
    PurchaseOrder,
    PurchaseOrderLine,
    PurchaseOrderRevision,
)
from app.modules.procurement.models.prices import SupplierPrice
from app.modules.procurement.models.quotations import (
    SUPPLIER_QUOTATION,
    SupplierQuotation,
    SupplierQuotationLine,
    SupplierSelection,
)
from app.modules.procurement.models.receipts import (
    GOODS_RECEIPT,
    PURCHASE_RETURN,
    GoodsReceipt,
    GoodsReceiptLine,
    PurchaseReturn,
    PurchaseReturnLine,
    QualityInspection,
    QualityInspectionLine,
)
from app.modules.procurement.models.requests import (
    PURCHASE_REQUEST,
    PurchaseRequest,
    PurchaseRequestLine,
)
from app.modules.procurement.models.rfqs import RFQ, Rfq, RfqLine, RfqSupplier
from app.modules.procurement.models.suppliers import (
    SUPPLIER,
    Supplier,
    SupplierCategory,
    SupplierCategoryLink,
    SupplierContact,
    SupplierEvaluation,
)

__all__ = [
    "GOODS_RECEIPT",
    "LANDED_COST",
    "PURCHASE_ORDER",
    "PURCHASE_REQUEST",
    "PURCHASE_RETURN",
    "RFQ",
    "SUPPLIER",
    "SUPPLIER_INVOICE",
    "SUPPLIER_QUOTATION",
    "GoodsReceipt",
    "GoodsReceiptLine",
    "LandedCost",
    "LandedCostLine",
    "ProcurementSettings",
    "PurchaseOrder",
    "PurchaseOrderLine",
    "PurchaseOrderRevision",
    "PurchaseRequest",
    "PurchaseRequestLine",
    "PurchaseReturn",
    "PurchaseReturnLine",
    "QualityInspection",
    "QualityInspectionLine",
    "Rfq",
    "RfqLine",
    "RfqSupplier",
    "Supplier",
    "SupplierBankAccount",
    "SupplierCategory",
    "SupplierCategoryLink",
    "SupplierContact",
    "SupplierEvaluation",
    "SupplierInvoice",
    "SupplierInvoiceLine",
    "SupplierPrice",
    "SupplierQuotation",
    "SupplierQuotationLine",
    "SupplierSelection",
]
