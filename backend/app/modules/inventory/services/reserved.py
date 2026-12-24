"""What is kept for something, when it is issued to it (D-163)."""

import uuid
from collections.abc import Collection, Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.inventory.enums import ReservationStatus
from app.modules.inventory.models import StockReservation
from app.modules.inventory.services.bins import Bins, Item
from app.shared.repositories.records import RecordRepository


def held_by(reservation: StockReservation, field: str = "") -> Item:
    """What it still keeps."""
    return Item(
        field,
        reservation.product_id,
        reservation.quantity - reservation.issued_quantity,
        reservation.lot_id,
        reservation.serial_id,
    )


class ReservedStock:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.reservations = RecordRepository(session, StockReservation, organization_id)
        self.known: dict[uuid.UUID, StockReservation] = {}

    async def lock(self, ids: Collection[uuid.UUID]) -> None:
        """Once the ledger is open for their products, which is what everybody waits for."""
        for reservation_id in sorted(ids):
            found = await self.reservations.get(reservation_id, lock=True)
            if found is not None:
                self.known[reservation_id] = found

    def consume(
        self, bins: Bins, reservation_id: uuid.UUID, items: Sequence[Item], location_id: uuid.UUID
    ) -> None:
        """Lets go of what the line takes, so that the line can take it. No line takes more than
        its reservation still keeps, or anything else."""
        reservation = self.known.get(reservation_id)
        item = items[0]
        if (
            reservation is None
            or reservation.status != ReservationStatus.ACTIVE
            or len(items) > 1
            or held_by(reservation).key(reservation.location_id) != item.key(location_id)
            or item.quantity > held_by(reservation).quantity
        ):
            detail = field_detail(
                f"{item.field}.reservation_id",
                FieldErrorCode.INVALID_REFERENCE,
                message_key="errors.inventory.reservation_differs",
            )
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
        bins.free(item, location_id)
        reservation.issued_quantity += item.quantity
        if reservation.issued_quantity == reservation.quantity:
            reservation.status = ReservationStatus.CONSUMED
