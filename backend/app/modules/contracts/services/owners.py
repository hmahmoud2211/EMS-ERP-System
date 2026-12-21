"""Who is in charge of a contract, and telling them when somebody else says so (D-130, as D-122)."""

import uuid

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.contracts.events import CONTRACT_ASSIGNED, ContractAssigned
from app.modules.contracts.models import Contract
from app.modules.contracts.services.access import ContractDesk
from app.modules.users.interface import may_take
from app.shared.services.outbox import emit


async def check_owner(desk: ContractDesk, permission: str, user_id: uuid.UUID) -> None:
    """The caller, or anybody else whose contracts they may change."""
    if await may_take(desk.session, desk.registry, desk.caller, permission, user_id):
        return
    detail = field_detail("owner_user_id", FieldErrorCode.INVALID_REFERENCE)
    raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])


async def tell_owner(desk: ContractDesk, contract: Contract) -> None:
    """Nobody is told what they did themselves."""
    if contract.owner_user_id == desk.user_id:
        return
    await emit(
        desk.session,
        CONTRACT_ASSIGNED,
        ContractAssigned(contract_id=contract.id, user_id=contract.owner_user_id),
        aggregate_id=contract.id,
        organization_id=desk.organization_id,
    )
