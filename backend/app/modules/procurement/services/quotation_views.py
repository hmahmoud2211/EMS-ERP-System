"""Builds the read models of suppliers' quotations and their comparison (D-168). Confidential: the
routers ask for `procurement.prices.view`, or for the permission to write them down."""

from collections import defaultdict
from collections.abc import Collection, Mapping
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from app.modules.finance.interface import rates_to_base
from app.modules.procurement.enums import RfqStatus, SupplierApproval
from app.modules.procurement.models import (
    Rfq,
    Supplier,
    SupplierQuotation,
    SupplierQuotationLine,
)
from app.modules.procurement.repositories.rfqs import quantities_of
from app.modules.procurement.schemas.quotations import (
    ComparedLine,
    ComparedQuotation,
    QuotationComparison,
    SupplierQuotationLineRead,
    SupplierQuotationListItem,
    SupplierQuotationRead,
)
from app.modules.procurement.schemas.suppliers import SupplierSummary
from app.modules.procurement.services.comparison import ComparedOffer, Offer, compare, line_amount
from app.modules.procurement.services.rfq_desk import RfqDesk
from app.modules.procurement.services.rfq_views import (
    asked_suppliers,
    rfq_lines,
    selection_of,
    selection_read,
)
from app.modules.procurement.services.scores import overall
from app.shared.schemas.money import Money

type _Quantities = Mapping[UUID, Decimal]


async def quotation_items(
    desk: RfqDesk, quotations: Collection[SupplierQuotation]
) -> list[SupplierQuotationListItem]:
    suppliers = await desk.suppliers.among({each.supplier_id for each in quotations})
    return [_item(each, suppliers[each.supplier_id]) for each in quotations]


async def quotation_read(desk: RfqDesk, quotation: SupplierQuotation) -> SupplierQuotationRead:
    [item] = await quotation_items(desk, [quotation])
    quantities = await quantities_of(desk.session, desk.organization_id, quotation.rfq_id)
    lines = (await _lines_of(desk, [quotation]))[quotation.id]
    return SupplierQuotationRead(
        **dict(item),
        currency_code=quotation.currency_code,
        delivery_cost=quotation.delivery_cost,
        lines_total=quotation.lines_total,
        lead_time_days=quotation.lead_time_days,
        payment_terms_days=quotation.payment_terms_days,
        notes=quotation.notes,
        lines=[
            SupplierQuotationLineRead.model_validate(_line(lines[each], quantities[each]))
            for each in quantities
            if each in lines
        ],
    )


async def comparison_read(desk: RfqDesk, rfq: Rfq) -> QuotationComparison:
    """As of today, or of the day that one was selected."""
    session, organization_id = desk.session, desk.organization_id
    quotations = await desk.quotations_of(rfq.id)
    quantities = await quantities_of(session, organization_id, rfq.id)
    lines = await _lines_of(desk, quotations)
    on = (rfq.closed_at or datetime.now(UTC)).date()
    currencies = {each.currency_code for each in quotations}
    currency: str | None
    rates: Mapping[str, Decimal]
    if len(currencies) > 1:
        base = await rates_to_base(session, organization_id, currencies, on)
        currency, rates = base.base_currency, base.rates
    else:
        currency = next(iter(currencies), None)
        rates = {each: Decimal(1) for each in currencies}
    offers = [
        Offer(
            *(each.id, each.currency_code, each.delivery_cost),
            {line_id: line.unit_price for line_id, line in lines[each.id].items()},
        )
        for each in quotations
    ]
    compared = compare(offers, quantities, rates)
    suppliers = await desk.suppliers.among({each.supplier_id for each in quotations})
    scores = await desk.suppliers.performances(suppliers.keys())
    selection = await selection_of(desk, rfq.id)
    columns = []
    for each in quotations:
        supplier, result, quoted = suppliers[each.supplier_id], compared[each.id], lines[each.id]
        columns.append(
            ComparedQuotation(
                **dict(_item(each, supplier)),
                lines=_compared_lines(quoted, quantities, result),
                delivery_cost=each.delivery_cost,
                compared_total=result.total,
                is_complete=result.is_complete,
                is_lowest=result.is_lowest,
                is_late=rfq.respond_by is not None and each.received_on > rfq.respond_by,
                is_expired=each.valid_until is not None and each.valid_until < on,
                lead_time_days=each.lead_time_days,
                payment_terms_days=each.payment_terms_days,
                notes=each.notes,
                approval_status=SupplierApproval(supplier.approval_status),
                performance=overall(scores[supplier.id][0]) if supplier.id in scores else None,
            )
        )
    return QuotationComparison(
        rfq_id=rfq.id,
        version=rfq.version,
        status=RfqStatus(rfq.status),
        compared_on=on,
        currency_code=currency,
        currencies_without_rate=sorted(currencies - rates.keys()),
        lines=await rfq_lines(desk, rfq.id),
        quotations=columns,
        suppliers=await asked_suppliers(desk, rfq.id),
        selection=await selection_read(desk, selection) if selection else None,
        selection_reason=selection.reason if selection else None,
    )


def _item(quotation: SupplierQuotation, supplier: Supplier) -> SupplierQuotationListItem:
    return SupplierQuotationListItem(
        id=quotation.id,
        rfq_id=quotation.rfq_id,
        supplier=SupplierSummary.model_validate(supplier),
        reference=quotation.reference,
        received_on=quotation.received_on,
        valid_until=quotation.valid_until,
        total=Money(amount=quotation.total, currency=quotation.currency_code),
        version=quotation.version,
        created_at=quotation.created_at,
        updated_at=quotation.updated_at,
    )


async def _lines_of(
    desk: RfqDesk, quotations: Collection[SupplierQuotation]
) -> dict[UUID, dict[UUID, SupplierQuotationLine]]:
    """Each quotation's, by the line they are for."""
    ids = {each.id for each in quotations}
    by_quotation: dict[UUID, dict[UUID, SupplierQuotationLine]] = defaultdict(dict)
    for line in await desk.quoted.all(SupplierQuotationLine.quotation_id.in_(ids)):
        by_quotation[line.quotation_id][line.rfq_line_id] = line
    return by_quotation


def _line(line: SupplierQuotationLine, quantity: Decimal) -> dict[str, object]:
    return {
        "rfq_line_id": line.rfq_line_id,
        "unit_price": line.unit_price,
        "amount": line_amount(quantity, line.unit_price),
        "note": line.note,
    }


def _compared_lines(
    quoted: Mapping[UUID, SupplierQuotationLine], quantities: _Quantities, result: ComparedOffer
) -> list[ComparedLine]:
    return [
        ComparedLine.model_validate(
            _line(quoted[each], quantity)
            | {
                "compared_amount": result.amounts[each],
                "is_lowest": each in result.lowest_lines,
            }
        )
        for each, quantity in quantities.items()
        if each in quoted
    ]
