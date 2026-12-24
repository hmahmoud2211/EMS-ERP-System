"""What a purchase request says, before anything it names is looked up (D-167), and what it comes
to."""

from collections.abc import Collection, Sequence
from decimal import Decimal

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, ErrorDetail, FieldErrorCode
from app.modules.inventory.interface import WantedItem
from app.modules.procurement.models import PurchaseRequestLine
from app.modules.procurement.schemas.requests import (
    MAX_TOTAL,
    PurchaseRequestCreate,
    PurchaseRequestLineWrite,
)
from app.modules.procurement.services.desk import invalid
from app.shared.services.rounding import rounded


def check_one_origin(payload: PurchaseRequestCreate) -> None:
    """A department, a warehouse, or a source: one of the three."""
    fields = ("department_id", "warehouse_id", "source")
    named = [name for name in fields if getattr(payload, name) is not None]
    if named:
        details = [field_detail(name, FieldErrorCode.INVALID_CHOICE) for name in named[1:]]
    else:
        details = [field_detail(name, FieldErrorCode.REQUIRED) for name in fields]
    _raise_if_any(details)


def check_named(lines: Sequence[PurchaseRequestLineWrite]) -> None:
    """Each names a product, whose unit is known, or describes something and names its unit."""
    details = []
    for index, line in enumerate(lines):
        described = line.product_id is None
        code = FieldErrorCode.REQUIRED if described else FieldErrorCode.INVALID_CHOICE
        details += [
            field_detail(f"lines.{index}.{name}", code)
            for name in ("description", "unit_id")
            if (getattr(line, name) is None) == described
        ]
    _raise_if_any(details)


def wanted_items(
    lines: Collection[PurchaseRequestLineWrite | PurchaseRequestLine],
) -> list[WantedItem]:
    return [
        WantedItem(
            f"lines.{index}",
            line.quantity,
            line.product_id,
            line.unit_id if line.product_id is None else None,
        )
        for index, line in enumerate(lines)
    ]


def expected_total(lines: Collection[PurchaseRequestLineWrite]) -> Decimal | None:
    """None while one of them has no price: a part of it would pass for the whole."""
    total = Decimal(0)
    for line in lines:
        if line.estimated_unit_price is None:
            return None
        total += rounded(line.quantity * line.estimated_unit_price, 4)
    if total > MAX_TOTAL:
        raise invalid("lines", FieldErrorCode.OUT_OF_RANGE)
    return total


def _raise_if_any(details: list[ErrorDetail]) -> None:
    if details:
        raise AppError(ErrorCode.VALIDATION_ERROR, details=details)
