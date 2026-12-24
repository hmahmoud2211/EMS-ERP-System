"""How the module's records are numbered, until the organization chooses otherwise (D-088)."""

import uuid
from datetime import UTC, datetime
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.procurement.models import (
    GOODS_RECEIPT,
    PURCHASE_ORDER,
    PURCHASE_REQUEST,
    PURCHASE_RETURN,
    RFQ,
    SUPPLIER,
    SUPPLIER_INVOICE,
)
from app.modules.settings.interface import allocate_number
from app.shared.services.numbering import DocumentType, NumberFormat, ResetPolicy

SUPPLIER_NUMBERS: Final = DocumentType(SUPPLIER, NumberFormat("SUP-", 5, ResetPolicy.NEVER))
REQUEST_NUMBERS: Final = DocumentType(
    PURCHASE_REQUEST, NumberFormat("PR-{YYYY}-", 5, ResetPolicy.YEARLY)
)
RFQ_NUMBERS: Final = DocumentType(RFQ, NumberFormat("RFQ-{YYYY}-", 5, ResetPolicy.YEARLY))
ORDER_NUMBERS: Final = DocumentType(
    PURCHASE_ORDER, NumberFormat("PO-{YYYY}-", 5, ResetPolicy.YEARLY)
)
RECEIPT_NUMBERS: Final = DocumentType(
    GOODS_RECEIPT, NumberFormat("GRN-{YYYY}-", 5, ResetPolicy.YEARLY)
)
RETURN_NUMBERS: Final = DocumentType(
    PURCHASE_RETURN, NumberFormat("PRT-{YYYY}-", 5, ResetPolicy.YEARLY)
)
INVOICE_NUMBERS: Final = DocumentType(
    SUPPLIER_INVOICE, NumberFormat("SI-{YYYY}-", 5, ResetPolicy.YEARLY)
)
DOCUMENT_TYPES: Final = (
    *(SUPPLIER_NUMBERS, REQUEST_NUMBERS, RFQ_NUMBERS, ORDER_NUMBERS),
    *(RECEIPT_NUMBERS, RETURN_NUMBERS, INVOICE_NUMBERS),
)


async def next_supplier_number(session: AsyncSession, organization_id: uuid.UUID) -> str:
    return await _next(session, SUPPLIER_NUMBERS, organization_id)


async def next_request_number(session: AsyncSession, organization_id: uuid.UUID) -> str:
    return await _next(session, REQUEST_NUMBERS, organization_id)


async def next_rfq_number(session: AsyncSession, organization_id: uuid.UUID) -> str:
    return await _next(session, RFQ_NUMBERS, organization_id)


async def next_order_number(session: AsyncSession, organization_id: uuid.UUID) -> str:
    return await _next(session, ORDER_NUMBERS, organization_id)


async def next_receipt_number(session: AsyncSession, organization_id: uuid.UUID) -> str:
    return await _next(session, RECEIPT_NUMBERS, organization_id)


async def next_return_number(session: AsyncSession, organization_id: uuid.UUID) -> str:
    return await _next(session, RETURN_NUMBERS, organization_id)


async def next_invoice_number(session: AsyncSession, organization_id: uuid.UUID) -> str:
    return await _next(session, INVOICE_NUMBERS, organization_id)


async def _next(session: AsyncSession, numbers: DocumentType, organization_id: uuid.UUID) -> str:
    return await allocate_number(session, numbers, organization_id, datetime.now(UTC).date())
