"""What is known about a product, in order (D-161). A change sends all of it."""

import uuid
from collections.abc import Sequence
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, ErrorDetail, FieldErrorCode
from app.modules.inventory.models import Product, ProductSpecification
from app.modules.inventory.schemas.products import SpecificationWrite
from app.shared.repositories.records import RecordRepository
from app.shared.services.records import apply

VALUES: Final = ("text_value", "number_value", "yes_no_value")


def _problems(index: int, written: SpecificationWrite) -> list[ErrorDetail]:
    prefix = f"specifications.{index}"
    problems = []
    if written.label_en is None and written.label_ar is None:
        params = {"any_of": ["label_en", "label_ar"]}
        problems += [
            field_detail(f"{prefix}.{name}", FieldErrorCode.REQUIRED, params)
            for name in ("label_en", "label_ar")
        ]
    given = [name for name in VALUES if getattr(written, name) is not None]
    if not given:
        problems.append(field_detail(f"{prefix}.text_value", FieldErrorCode.REQUIRED))
    # One thing has one value: the others don't belong there.
    problems += [
        field_detail(f"{prefix}.{name}", FieldErrorCode.INVALID_CHOICE) for name in given[1:]
    ]
    if written.number_unit is not None and written.number_value is None:
        problems.append(field_detail(f"{prefix}.number_value", FieldErrorCode.REQUIRED))
    return problems


def check_specifications(specifications: Sequence[SpecificationWrite]) -> None:
    """Every problem of all of them at once."""
    details = [
        detail
        for index, written in enumerate(specifications)
        for detail in _problems(index, written)
    ]
    if details:
        raise AppError(ErrorCode.VALIDATION_ERROR, details=details)


async def specifications_of(
    session: AsyncSession, organization_id: uuid.UUID, product_id: uuid.UUID
) -> Sequence[ProductSpecification]:
    records = RecordRepository(session, ProductSpecification, organization_id)
    return await records.all(
        ProductSpecification.product_id == product_id, order_by=(ProductSpecification.position,)
    )


async def keep_specifications(
    session: AsyncSession, product: Product, specifications: Sequence[SpecificationWrite]
) -> None:
    """Changes those it has, in place, so the audit trail shows only what changed."""
    kept = list(await specifications_of(session, product.organization_id, product.id))
    for index, written in enumerate(specifications):
        values = written.model_dump()
        if index < len(kept):
            apply(kept[index], values)
            continue
        session.add(
            ProductSpecification(
                id=uuid.uuid7(),
                organization_id=product.organization_id,
                product_id=product.id,
                position=index + 1,
                **values,
            )
        )
    for extra in kept[len(specifications) :]:
        await session.delete(extra)
