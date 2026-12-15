"""What every service of the module starts from (D-095)."""

import uuid
from collections.abc import Collection, Mapping
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, ErrorDetail, FieldErrorCode
from app.core.permissions import AccessContext
from app.shared.repositories.reference import get_currency
from app.shared.services.locks import lock_for_transaction
from app.shared.services.records import organization_wide_scope

NAMES: Final = ("name_en", "name_ar")


class FinanceService:
    """The ledger is the whole organization's, and so is every grant of it: a narrower one is
    refused, for reading too."""

    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.access = access
        self.organization_id: uuid.UUID = organization_wide_scope(access).organization_id

    @property
    def user_id(self) -> uuid.UUID:
        return self.access.principal.user_id

    async def one_at_a_time(self, records: str) -> None:
        """For rules that several rows decide together, such as one default journal per type."""
        await lock_for_transaction(self.session, f"finance.{records}", self.organization_id)


def invalid(*details: ErrorDetail | None) -> None:
    """`422 validation_error` with every problem there is, or nothing without one."""
    problems = [each for each in details if each is not None]
    if problems:
        raise AppError(ErrorCode.VALIDATION_ERROR, details=problems)


def problem(
    field: str, code: FieldErrorCode, message: str, params: Mapping[str, Any] | None = None
) -> ErrorDetail:
    """A field problem with the module's own message, `errors.finance.<message>`."""
    values = dict(params or {})
    return field_detail(field, code, values, message_key=f"errors.finance.{message}")


async def currency_problem(
    session: AsyncSession, code: str | None, field: str = "currency_code"
) -> ErrorDetail | None:
    if code is None:
        return None
    currency = await get_currency(session, code)
    if currency is None:
        return field_detail(field, FieldErrorCode.INVALID_REFERENCE)
    return None if currency.is_active else field_detail(field, FieldErrorCode.INACTIVE_REFERENCE)


def changes_any(record: object, changes: Mapping[str, Any], fields: Collection[str]) -> bool:
    """Whether any of `fields` gets another value."""
    return any(name in changes and changes[name] != getattr(record, name) for name in fields)
