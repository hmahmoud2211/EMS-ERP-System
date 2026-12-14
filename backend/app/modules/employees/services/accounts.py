"""The link between an employee and their sign-in account (D-062).

Only an internal account can be linked; portal and service accounts never belong to an employee.
An account is linked to at most one employee per organization.
"""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.users.interface import UserType, get_user_type


async def check_account(session: AsyncSession, user_id: uuid.UUID | None) -> None:
    if user_id is None:
        return
    user_type = await get_user_type(session, user_id)
    if user_type is None:
        code = FieldErrorCode.INVALID_REFERENCE
    elif user_type is not UserType.INTERNAL:
        code = FieldErrorCode.INVALID_CHOICE
    else:
        return
    raise AppError(ErrorCode.VALIDATION_ERROR, details=[field_detail("user_id", code)])
