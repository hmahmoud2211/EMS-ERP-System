"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from enum import StrEnum
from typing import Final

from app.core.exceptions import AppError, ErrorDetail


class ProcurementError(StrEnum):
    # A supplier of this name is kept already. The caller may say that they are two.
    SUPPLIER_EXISTS = "procurement.supplier_exists"
    # One out of use isn't put on the approved list.
    SUPPLIER_INACTIVE = "procurement.supplier_inactive"
    # One supplier has as many contacts, prices for a product, or accounts as it can.
    LIST_FULL = "procurement.list_full"
    # The check of the file found something wrong: nothing was imported.
    IMPORT_HAS_PROBLEMS = "procurement.import_has_problems"
    # The same product, currency, and quantity has another price on some of these days.
    PRICE_OVERLAPS = "procurement.price_overlaps"

    # Somebody else decides on a bank account one asked for (SoD-09), and only whoever asked
    # withdraws it.
    OWN_REQUEST = "procurement.own_request"
    NOT_OWN_REQUEST = "procurement.not_own_request"
    BANK_ACCOUNT_UNREADABLE = "procurement.bank_account_unreadable"

    # A purchase request changes as a draft or once returned, and is deleted as a draft.
    REQUEST_LOCKED = "procurement.request_locked"
    # No request type with a published workflow for it, or approvals are off.
    APPROVAL_UNAVAILABLE = "procurement.approval_unavailable"

    # Quotations are asked for, and selected, for an approved purchase request only.
    REQUEST_NOT_APPROVED = "procurement.request_not_approved"
    # A request for quotation changes as a draft, and takes quotations while it is sent.
    RFQ_LOCKED = "procurement.rfq_locked"
    # It isn't sent to nobody.
    RFQ_WITHOUT_SUPPLIERS = "procurement.rfq_without_suppliers"
    # This supplier was asked already.
    SUPPLIER_ASKED = "procurement.supplier_asked"
    # One that was taken off the approved list isn't asked, nor selected.
    SUPPLIER_REFUSED = "procurement.supplier_refused"
    # One quotation for each supplier: it is corrected, not written twice.
    QUOTATION_EXISTS = "procurement.quotation_exists"
    # The supplier doesn't hold to it any more.
    QUOTATION_EXPIRED = "procurement.quotation_expired"

    # None of the quotations is selected, or another one is by now.
    QUOTATION_NOT_SELECTED = "procurement.quotation_not_selected"
    # What it asks for is ordered: that order is deleted or cancelled first.
    ALREADY_ORDERED = "procurement.already_ordered"
    # More than the purchase request asks for, with what other orders have of it.
    QUANTITY_EXCEEDED = "procurement.quantity_exceeded"
    # An order goes for approval only for a supplier on the approved list.
    SUPPLIER_NOT_APPROVED = "procurement.supplier_not_approved"
    ORDER_LOCKED = "procurement.order_locked"
    # The workflow has no step for this order, and nobody approves it by leaving it out (SoD-05).
    ORDER_NEEDS_APPROVER = "procurement.order_needs_approver"

    # Goods come for an order that the supplier has, until all of it came or it was closed.
    ORDER_NOT_OPEN = "procurement.order_not_open"
    # More than is still expected. What came too much is ordered first, or refused.
    EXCEEDS_ORDER = "procurement.exceeds_order"
    # Goods in another currency are worth what that day's rate says, and it isn't known.
    RATE_UNKNOWN = "procurement.rate_unknown"
    # More than the receipt brought, less what was inspected or went back already.
    EXCEEDS_RECEIPT = "procurement.exceeds_receipt"

    # Suppliers bill what was sent to them, not a draft or an order that was cancelled.
    ORDER_NOT_SENT = "procurement.order_not_sent"
    # An order that was billed is neither changed nor cancelled while the invoice stands.
    ALREADY_INVOICED = "procurement.already_invoiced"
    # Whoever entered the invoice, or had a part in its order, doesn't decide on it (SoD-05).
    INVOLVED = "procurement.involved"
    # Costs of an invoice that nobody owes yet, or any more, aren't put on goods.
    INVOICE_NOT_PAYABLE = "procurement.invoice_not_payable"
    # It bills goods only.
    NO_CHARGES = "procurement.no_charges"
    CHARGES_SPREAD = "procurement.charges_spread"
    CHARGES_NOT_SPREAD = "procurement.charges_not_spread"


_STATUSES: Final = {
    ProcurementError.OWN_REQUEST: 403,
    ProcurementError.NOT_OWN_REQUEST: 403,
    ProcurementError.INVOLVED: 403,
}


def procurement_error(code: ProcurementError, *details: ErrorDetail) -> AppError:
    return AppError(code, status_code=_STATUSES.get(code, 409), details=list(details))
