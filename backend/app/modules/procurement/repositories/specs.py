"""List-endpoint specifications of the procurement module (API_CONVENTIONS §6)."""

from typing import Final

from app.modules.organizations.interface import RecordStatus
from app.modules.procurement.enums import (
    PurchaseOrderStatus,
    PurchaseRequestStatus,
    ReturnReason,
    RfqStatus,
    SupplierApproval,
    SupplierInvoiceStatus,
)
from app.modules.procurement.models import (
    GoodsReceipt,
    PurchaseOrder,
    PurchaseRequest,
    PurchaseReturn,
    Rfq,
    Supplier,
    SupplierBankAccount,
    SupplierCategory,
    SupplierEvaluation,
    SupplierInvoice,
    SupplierPrice,
    SupplierQuotation,
)
from app.shared.models.second_person import DecisionStatus
from app.shared.services.query import FieldType, FilterField, QuerySpec, SortField

_STRING, _CHOICE, _UUID, _DATE, _DATETIME = (
    FieldType.STRING,
    FieldType.CHOICE,
    FieldType.UUID,
    FieldType.DATE,
    FieldType.DATETIME,
)

CATEGORY_SPEC: Final = QuerySpec(
    tiebreaker=SupplierCategory.id,
    default_sort=("code",),
    filters=(FilterField("status", SupplierCategory.status, _CHOICE, choices=tuple(RecordStatus)),),
    sorts=(
        SortField("code", SupplierCategory.code, _STRING),
        SortField("name_en", SupplierCategory.name_en, _STRING, nullable=True),
        SortField("name_ar", SupplierCategory.name_ar, _STRING, nullable=True),
    ),
    search_columns=(SupplierCategory.code, SupplierCategory.name_en, SupplierCategory.name_ar),
)

# `category_id` is the route's own: a supplier is in several.
SUPPLIER_SPEC: Final = QuerySpec(
    tiebreaker=Supplier.id,
    default_sort=("number",),
    filters=(
        FilterField("status", Supplier.status, _CHOICE, choices=tuple(RecordStatus)),
        FilterField(
            "approval_status", Supplier.approval_status, _CHOICE, choices=tuple(SupplierApproval)
        ),
        FilterField("country_code", Supplier.country_code, _STRING, nullable=True),
        FilterField("created_at", Supplier.created_at, _DATETIME),
    ),
    sorts=(
        SortField("number", Supplier.number, _STRING),
        SortField("name_en", Supplier.name_en, _STRING, nullable=True),
        SortField("name_ar", Supplier.name_ar, _STRING, nullable=True),
        SortField("created_at", Supplier.created_at, _DATETIME),
        SortField("updated_at", Supplier.updated_at, _DATETIME),
    ),
    search_columns=(
        *(Supplier.number, Supplier.name_en, Supplier.name_ar),
        *(Supplier.tax_registration_no, Supplier.phone, Supplier.email),
    ),
    allow_total=True,
)

# The last one first.
EVALUATION_SPEC: Final = QuerySpec(
    tiebreaker=SupplierEvaluation.id,
    default_sort=("-evaluated_on",),
    sorts=(SortField("evaluated_on", SupplierEvaluation.evaluated_on, _DATE),),
)

# `valid_on` is the route's own. Prices in different currencies aren't sorted by amount.
PRICE_SPEC: Final = QuerySpec(
    tiebreaker=SupplierPrice.id,
    default_sort=("-valid_from",),
    filters=(
        FilterField("supplier_id", SupplierPrice.supplier_id, _UUID),
        FilterField("product_id", SupplierPrice.product_id, _UUID),
        FilterField("currency_code", SupplierPrice.currency_code, _STRING),
    ),
    sorts=(
        SortField("valid_from", SupplierPrice.valid_from, _DATE),
        SortField("created_at", SupplierPrice.created_at, _DATETIME),
    ),
    search_columns=(SupplierPrice.supplier_part_number,),
)

# `status=pending` are those that wait for somebody.
BANK_ACCOUNT_SPEC: Final = QuerySpec(
    tiebreaker=SupplierBankAccount.id,
    default_sort=("-created_at",),
    filters=(
        FilterField("supplier_id", SupplierBankAccount.supplier_id, _UUID),
        FilterField("status", SupplierBankAccount.status, _CHOICE, choices=tuple(DecisionStatus)),
    ),
    sorts=(SortField("created_at", SupplierBankAccount.created_at, _DATETIME),),
)

# `status=approved` are those to be purchased.
REQUEST_SPEC: Final = QuerySpec(
    tiebreaker=PurchaseRequest.id,
    default_sort=("-created_at",),
    filters=(
        FilterField(
            "status", PurchaseRequest.status, _CHOICE, choices=tuple(PurchaseRequestStatus)
        ),
        FilterField("requested_by_id", PurchaseRequest.requested_by_id, _UUID),
        FilterField("department_id", PurchaseRequest.department_id, _UUID, nullable=True),
        FilterField("warehouse_id", PurchaseRequest.warehouse_id, _UUID, nullable=True),
        FilterField("source_type", PurchaseRequest.source_type, _STRING, nullable=True),
        FilterField("source_id", PurchaseRequest.source_id, _UUID, nullable=True),
        FilterField("needed_by", PurchaseRequest.needed_by, _DATE, nullable=True),
        FilterField("created_at", PurchaseRequest.created_at, _DATETIME),
    ),
    sorts=(
        SortField("created_at", PurchaseRequest.created_at, _DATETIME),
        SortField("updated_at", PurchaseRequest.updated_at, _DATETIME),
        SortField("number", PurchaseRequest.number, _STRING),
        SortField("needed_by", PurchaseRequest.needed_by, _DATE, nullable=True),
    ),
    search_columns=(PurchaseRequest.number, PurchaseRequest.title),
    allow_total=True,
)

# `status=sent` are those that wait for quotations, or for one to be selected.
RFQ_SPEC: Final = QuerySpec(
    tiebreaker=Rfq.id,
    default_sort=("-created_at",),
    filters=(
        FilterField("status", Rfq.status, _CHOICE, choices=tuple(RfqStatus)),
        FilterField("purchase_request_id", Rfq.purchase_request_id, _UUID),
        FilterField("respond_by", Rfq.respond_by, _DATE, nullable=True),
        FilterField("created_at", Rfq.created_at, _DATETIME),
    ),
    sorts=(
        SortField("created_at", Rfq.created_at, _DATETIME),
        SortField("updated_at", Rfq.updated_at, _DATETIME),
        SortField("number", Rfq.number, _STRING),
        SortField("respond_by", Rfq.respond_by, _DATE, nullable=True),
    ),
    search_columns=(Rfq.number, Rfq.title),
    allow_total=True,
)

# Totals in different currencies aren't sorted by amount: the comparison does that.
QUOTATION_SPEC: Final = QuerySpec(
    tiebreaker=SupplierQuotation.id,
    default_sort=("-received_on",),
    filters=(
        FilterField("rfq_id", SupplierQuotation.rfq_id, _UUID),
        FilterField("supplier_id", SupplierQuotation.supplier_id, _UUID),
        FilterField("received_on", SupplierQuotation.received_on, _DATE),
    ),
    sorts=(
        SortField("received_on", SupplierQuotation.received_on, _DATE),
        SortField("created_at", SupplierQuotation.created_at, _DATETIME),
    ),
    search_columns=(SupplierQuotation.reference,),
)

# `status=approved` are those to be sent.
ORDER_SPEC: Final = QuerySpec(
    tiebreaker=PurchaseOrder.id,
    default_sort=("-created_at",),
    filters=(
        FilterField("status", PurchaseOrder.status, _CHOICE, choices=tuple(PurchaseOrderStatus)),
        FilterField("supplier_id", PurchaseOrder.supplier_id, _UUID),
        FilterField("purchase_request_id", PurchaseOrder.purchase_request_id, _UUID),
        FilterField("warehouse_id", PurchaseOrder.warehouse_id, _UUID, nullable=True),
        FilterField("expected_on", PurchaseOrder.expected_on, _DATE, nullable=True),
        FilterField("created_at", PurchaseOrder.created_at, _DATETIME),
    ),
    sorts=(
        SortField("created_at", PurchaseOrder.created_at, _DATETIME),
        SortField("updated_at", PurchaseOrder.updated_at, _DATETIME),
        SortField("number", PurchaseOrder.number, _STRING),
        SortField("expected_on", PurchaseOrder.expected_on, _DATE, nullable=True),
    ),
    search_columns=(PurchaseOrder.number, PurchaseOrder.title),
    allow_total=True,
)
RECEIPT_SPEC: Final = QuerySpec(
    tiebreaker=GoodsReceipt.id,
    default_sort=("-created_at",),
    filters=(
        FilterField("purchase_order_id", GoodsReceipt.purchase_order_id, _UUID),
        FilterField("warehouse_id", GoodsReceipt.warehouse_id, _UUID, nullable=True),
        FilterField("received_on", GoodsReceipt.received_on, _DATE),
        FilterField("created_at", GoodsReceipt.created_at, _DATETIME),
    ),
    sorts=(
        SortField("created_at", GoodsReceipt.created_at, _DATETIME),
        SortField("number", GoodsReceipt.number, _STRING),
        SortField("received_on", GoodsReceipt.received_on, _DATE),
    ),
    search_columns=(GoodsReceipt.number, GoodsReceipt.delivery_note),
    allow_total=True,
)
RETURN_SPEC: Final = QuerySpec(
    tiebreaker=PurchaseReturn.id,
    default_sort=("-created_at",),
    filters=(
        FilterField("goods_receipt_id", PurchaseReturn.goods_receipt_id, _UUID),
        FilterField("reason", PurchaseReturn.reason, _CHOICE, choices=tuple(ReturnReason)),
        FilterField("returned_on", PurchaseReturn.returned_on, _DATE),
        FilterField("created_at", PurchaseReturn.created_at, _DATETIME),
    ),
    sorts=(
        SortField("created_at", PurchaseReturn.created_at, _DATETIME),
        SortField("number", PurchaseReturn.number, _STRING),
        SortField("returned_on", PurchaseReturn.returned_on, _DATE),
    ),
    search_columns=(PurchaseReturn.number,),
    allow_total=True,
)
INVOICE_SPEC: Final = QuerySpec(
    tiebreaker=SupplierInvoice.id,
    default_sort=("-created_at",),
    filters=(
        FilterField("supplier_id", SupplierInvoice.supplier_id, _UUID),
        FilterField("purchase_order_id", SupplierInvoice.purchase_order_id, _UUID, nullable=True),
        FilterField(
            "status", SupplierInvoice.status, _CHOICE, choices=tuple(SupplierInvoiceStatus)
        ),
        FilterField("invoice_date", SupplierInvoice.invoice_date, _DATE),
        FilterField("due_date", SupplierInvoice.due_date, _DATE, nullable=True),
        FilterField("created_at", SupplierInvoice.created_at, _DATETIME),
    ),
    sorts=(
        SortField("created_at", SupplierInvoice.created_at, _DATETIME),
        SortField("number", SupplierInvoice.number, _STRING),
        SortField("invoice_date", SupplierInvoice.invoice_date, _DATE),
        SortField("due_date", SupplierInvoice.due_date, _DATE, nullable=True),
    ),
    search_columns=(SupplierInvoice.number, SupplierInvoice.supplier_invoice_no),
    allow_total=True,
)
