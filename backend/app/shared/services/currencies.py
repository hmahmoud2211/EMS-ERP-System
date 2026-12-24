"""The currency that a request names: one in use, or `422` for its field."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.shared.repositories.reference import get_currency


async def check_currency(
    session: AsyncSession, code: str | None, field: str = "currency_code"
) -> None:
    if code is None:
        return
    currency = await get_currency(session, code)
    if currency is None or not currency.is_active:
        error = (
            FieldErrorCode.INVALID_REFERENCE
            if currency is None
            else FieldErrorCode.INACTIVE_REFERENCE
        )
        raise AppError(ErrorCode.VALIDATION_ERROR, details=[field_detail(field, error)])
