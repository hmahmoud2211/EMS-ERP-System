"""What the module tells whom (D-091, D-130): the person put in charge of a contract by somebody
else, and the owner before a guarantee expires or a warranty ends.

The app's texts name the contract, which its recipient may see there; email and push don't. A notice
that is out of date by the time it is dispatched tells nobody.
"""

from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.contracts.enums import GUARANTEED, ContractStatus, GuaranteeStatus
from app.modules.contracts.events import (
    CONTRACT_ASSIGNED,
    GUARANTEE_EXPIRING,
    WARRANTY_ENDING,
    ContractAssigned,
    GuaranteeExpiring,
    WarrantyEnding,
)
from app.modules.contracts.models import CONTRACT, Contract, ContractGuarantee
from app.shared.repositories.records import RecordRepository
from app.shared.services.notification_types import NotificationMessage, NotificationType, Priority
from app.shared.services.outbox import Event

_LINK: Final = "/contracts/{id}"


def _tell_owner(contract: Contract) -> NotificationMessage:
    return NotificationMessage(
        recipient_user_ids=frozenset({contract.owner_user_id}),
        entity_type=CONTRACT,
        entity_id=contract.id,
        params={"name": f"{contract.number} · {contract.title}"},
    )


async def assigned(
    session: AsyncSession, event: Event[ContractAssigned]
) -> NotificationMessage | None:
    if event.organization_id is None:
        return None
    contract = await RecordRepository(session, Contract, event.organization_id).get(
        event.payload.contract_id
    )
    if contract is None or contract.owner_user_id != event.payload.user_id:
        return None
    return _tell_owner(contract)


async def expiring(
    session: AsyncSession, event: Event[GuaranteeExpiring]
) -> NotificationMessage | None:
    """Nobody, once it moved or was given back."""
    if event.organization_id is None:
        return None
    guarantee = await RecordRepository(session, ContractGuarantee, event.organization_id).get(
        event.payload.guarantee_id
    )
    if (
        guarantee is None
        or guarantee.status != GuaranteeStatus.ACTIVE
        or guarantee.expires_on != event.payload.expires_on
    ):
        return None
    contract = await RecordRepository(session, Contract, event.organization_id).get(
        guarantee.contract_id
    )
    if contract is None or contract.status not in GUARANTEED:
        return None
    return _tell_owner(contract)


async def warranty(
    session: AsyncSession, event: Event[WarrantyEnding]
) -> NotificationMessage | None:
    if event.organization_id is None:
        return None
    contract = await RecordRepository(session, Contract, event.organization_id).get(
        event.payload.contract_id
    )
    if (
        contract is None
        or contract.status != ContractStatus.COMPLETED
        or contract.warranty_ends_on != event.payload.ends_on
    ):
        return None
    return _tell_owner(contract)


NOTIFICATION_TYPES: Final = (
    NotificationType("contracts.contract_assigned", CONTRACT_ASSIGNED, assigned, _LINK),
    NotificationType(
        "contracts.guarantee_expiring", GUARANTEE_EXPIRING, expiring, _LINK, Priority.HIGH
    ),
    NotificationType("contracts.warranty_ending", WARRANTY_ENDING, warranty, _LINK),
)
