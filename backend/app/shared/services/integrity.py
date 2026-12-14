"""Turns database constraint violations into the error envelope (Rule §13, API_CONVENTIONS §7).

Constraints are the last line of defence against duplicates and dangling references. Services make
their changes inside `guarded_write`, which runs them in a savepoint: a violation rolls back only
that savepoint and becomes a field-level error instead of a 500.

`begin_nested()` flushes pending changes before the savepoint starts, so every change a guarded
write should cover must be made inside the `async with` block.
"""

from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode

UNIQUE_VIOLATION = "23505"
FOREIGN_KEY_VIOLATION = "23503"


def _violation(exc: IntegrityError) -> tuple[str | None, str | None]:
    """The SQLSTATE and the constraint name reported by PostgreSQL."""
    original: Any = exc.orig
    diag = getattr(original, "diag", None)
    return getattr(original, "sqlstate", None), getattr(diag, "constraint_name", None)


@asynccontextmanager
async def guarded_write(session: AsyncSession, fields: Mapping[str, str]) -> AsyncIterator[None]:
    """Maps violations of the named constraints to the request field they concern.

    `fields` maps a constraint name to a field: a unique constraint becomes `409 duplicate_record`
    (not_unique) and a foreign key becomes `422 validation_error` (invalid_reference). Any other
    violation is a bug and propagates as a 500.
    """
    try:
        async with session.begin_nested():
            yield
            await session.flush()
    except IntegrityError as exc:
        sqlstate, constraint = _violation(exc)
        field = fields.get(constraint or "")
        if field is not None and sqlstate == UNIQUE_VIOLATION:
            detail = field_detail(field, FieldErrorCode.NOT_UNIQUE)
            raise AppError(ErrorCode.DUPLICATE_RECORD, details=[detail]) from exc
        if field is not None and sqlstate == FOREIGN_KEY_VIOLATION:
            detail = field_detail(field, FieldErrorCode.INVALID_REFERENCE)
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail]) from exc
        raise


async def delete_unreferenced(session: AsyncSession, instance: object) -> None:
    """Deletes a record that nothing references; otherwise `409 record_in_use`."""
    try:
        async with session.begin_nested():
            await session.delete(instance)
            await session.flush()
    except IntegrityError as exc:
        if _violation(exc)[0] == FOREIGN_KEY_VIOLATION:
            raise AppError(ErrorCode.RECORD_IN_USE) from exc
        raise
