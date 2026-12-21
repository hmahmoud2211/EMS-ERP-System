"""Who prepares a tender, and telling them when somebody else says so (D-129, as D-122)."""

import uuid

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.tenders.events import TENDER_ASSIGNED, TenderAssigned
from app.modules.tenders.models import Tender
from app.modules.tenders.services.access import TenderDesk
from app.modules.users.interface import may_take
from app.shared.services.outbox import emit


async def check_owner(desk: TenderDesk, permission: str, user_id: uuid.UUID) -> None:
    """The caller, or anybody else whose tenders they may change."""
    if await may_take(desk.session, desk.registry, desk.caller, permission, user_id):
        return
    detail = field_detail("owner_user_id", FieldErrorCode.INVALID_REFERENCE)
    raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])


async def tell_owner(desk: TenderDesk, tender: Tender) -> None:
    """Nobody is told what they did themselves."""
    if tender.owner_user_id == desk.user_id:
        return
    await emit(
        desk.session,
        TENDER_ASSIGNED,
        TenderAssigned(tender_id=tender.id, user_id=tender.owner_user_id),
        aggregate_id=tender.id,
        organization_id=desk.organization_id,
    )
