"""Who prepares a quotation, and telling them when somebody else says so (D-126, as D-122)."""

import uuid

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.sales.events import QUOTATION_ASSIGNED, QuotationAssigned
from app.modules.sales.models import Quotation
from app.modules.sales.services.access import SalesDesk
from app.modules.users.interface import may_take
from app.shared.services.outbox import emit


async def check_owner(desk: SalesDesk, permission: str, user_id: uuid.UUID) -> None:
    """The caller, or anybody else whose quotations they may change."""
    if await may_take(desk.session, desk.registry, desk.caller, permission, user_id):
        return
    detail = field_detail("owner_user_id", FieldErrorCode.INVALID_REFERENCE)
    raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])


async def tell_owner(desk: SalesDesk, quotation: Quotation) -> None:
    """Nobody is told what they did themselves."""
    if quotation.owner_user_id == desk.user_id:
        return
    await emit(
        desk.session,
        QUOTATION_ASSIGNED,
        QuotationAssigned(quotation_id=quotation.id, user_id=quotation.owner_user_id),
        aggregate_id=quotation.id,
        organization_id=desk.organization_id,
    )
