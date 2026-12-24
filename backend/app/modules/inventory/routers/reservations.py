"""Stock kept for something: `/stock-reservations` (D-163)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.core.idempotency import require_idempotency_key
from app.modules.inventory.repositories.control_specs import RESERVATION_SPEC
from app.modules.inventory.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanReserveStock,
    CanView,
)
from app.modules.inventory.schemas.reservations import StockReservationCreate, StockReservationRead
from app.modules.inventory.services.control_views import reservation_reads
from app.modules.inventory.services.reservations import ReservationService
from app.shared.http import set_location
from app.shared.registries import get_registry
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.configuration import get_configuration
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/stock-reservations", tags=TAGS)
list_query = ListQueryDependency(RESERVATION_SPEC)
ITEM = "/{reservation_id}"


@router.get("", name="inventory_list_reservations", openapi_extra=list_query.openapi_extra)
async def list_reservations(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[StockReservationRead]:
    """The newest first, in the warehouses that the caller's grant reaches."""
    page = await ReservationService(session, access).page(query)
    return listed(page, await reservation_reads(session, access.organization_id, page.items))


@router.post(
    "",
    name="inventory_create_reservation",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_idempotency_key)],
    responses=CONFLICT_RESPONSES,
)
async def create_reservation(
    payload: StockReservationCreate,
    session: DbSession,
    access: CanReserveStock,
    request: Request,
    response: Response,
) -> StockReservationRead:
    """Some of what a bin has, which only an issue that names the reservation takes. `409
    insufficient_stock` when less of it is free."""
    current = await get_configuration(request).for_organization(session, access.organization_id)
    service = ReservationService(session, access)
    reservation = await service.create(payload, get_registry(request.app), current)
    set_location(request, response, "inventory_get_reservation", reservation_id=reservation.id)
    [read] = await reservation_reads(session, access.organization_id, [reservation])
    return read


@router.get(ITEM, name="inventory_get_reservation")
async def get_reservation(
    reservation_id: uuid.UUID, session: DbSession, access: CanView
) -> StockReservationRead:
    reservation = await ReservationService(session, access).get(reservation_id)
    [read] = await reservation_reads(session, access.organization_id, [reservation])
    return read


@router.post(
    f"{ITEM}/actions/release",
    name="inventory_release_reservation",
    responses=CONFLICT_RESPONSES,
)
async def release_reservation(
    reservation_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanReserveStock,
) -> StockReservationRead:
    """Frees what wasn't issued of it."""
    service = ReservationService(session, access)
    reservation = await service.release(reservation_id, payload.version)
    [read] = await reservation_reads(session, access.organization_id, [reservation])
    return read
