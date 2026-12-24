"""Builds the read models of reservations, exceptions, and reorder rules, with a fixed number of
queries for a page (D-163)."""

import uuid
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.inventory.enums import ReservationStatus
from app.modules.inventory.models import NegativeStockException, ReorderRule, StockReservation
from app.modules.inventory.repositories.reorder import available_for
from app.modules.inventory.schemas.adjustments import NegativeStockExceptionRead
from app.modules.inventory.schemas.moves import LotSummary
from app.modules.inventory.schemas.reorder import ReorderRuleRead
from app.modules.inventory.schemas.reservations import StockReservationRead
from app.modules.inventory.services.places import StockNames
from app.modules.inventory.services.requests import people_of, request_fields
from app.modules.users.interface import user_summaries
from app.shared.schemas.sources import SourceRead


async def reservation_reads(
    session: AsyncSession, organization_id: uuid.UUID, reservations: Sequence[StockReservation]
) -> list[StockReservationRead]:
    names = StockNames(session, organization_id)
    await names.load(reservations)
    places = await names.places({each.location_id for each in reservations})
    authors = await user_summaries(
        session, {each.created_by_id for each in reservations if each.created_by_id}
    )
    return [
        StockReservationRead(
            id=each.id,
            **names.of(each),
            location=places[each.location_id],
            quantity=each.quantity,
            issued_quantity=each.issued_quantity,
            status=ReservationStatus(each.status),
            source=SourceRead(type=each.source_type, id=each.source_id)
            if each.source_type and each.source_id
            else None,
            note=each.note,
            created_by=authors.get(each.created_by_id) if each.created_by_id else None,
            version=each.version,
            created_at=each.created_at,
        )
        for each in reservations
    ]


async def exception_reads(
    session: AsyncSession, organization_id: uuid.UUID, exceptions: Sequence[NegativeStockException]
) -> list[NegativeStockExceptionRead]:
    names = StockNames(session, organization_id)
    products = await names.products({each.product_id for each in exceptions})
    lots = await names.lots({each.lot_id for each in exceptions})
    places = await names.places({each.location_id for each in exceptions})
    people = await people_of(session, exceptions)
    return [
        NegativeStockExceptionRead(
            id=each.id,
            product=products[each.product_id],
            lot=LotSummary.model_validate(lots[each.lot_id]) if each.lot_id else None,
            location=places[each.location_id],
            quantity=each.quantity,
            reason=each.reason,
            **request_fields(each, people),
        )
        for each in exceptions
    ]


async def rule_reads(
    session: AsyncSession, organization_id: uuid.UUID, rules: Sequence[ReorderRule]
) -> list[ReorderRuleRead]:
    names = StockNames(session, organization_id)
    products = await names.products({each.product_id for each in rules})
    warehouses = await names.warehouses({each.warehouse_id for each in rules})
    available = await available_for(session, organization_id, {each.id for each in rules})
    return [
        ReorderRuleRead(
            id=each.id,
            product=products[each.product_id],
            warehouse=warehouses[each.warehouse_id],
            minimum_quantity=each.minimum_quantity,
            reorder_point=each.reorder_point,
            reorder_quantity=each.reorder_quantity,
            available_quantity=available[each.id],
            is_due=available[each.id] <= each.reorder_point,
            below_minimum=available[each.id] < each.minimum_quantity,
            version=each.version,
            created_at=each.created_at,
            updated_at=each.updated_at,
        )
        for each in rules
    ]
