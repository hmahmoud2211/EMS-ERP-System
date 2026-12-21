"""The module's outbox events (D-087, D-130). Ids and dates only, never a contract's texts or
figures. `services/notices.py` says whom each of these tells.
"""

import uuid
from datetime import date
from typing import Final

from pydantic import BaseModel

from app.shared.services.outbox import EventType


class ContractAssigned(BaseModel):
    """Somebody else put this person in charge of the contract."""

    contract_id: uuid.UUID
    user_id: uuid.UUID


class GuaranteeExpiring(BaseModel):
    guarantee_id: uuid.UUID
    # The day it was reminded of: one moved since is reminded of again.
    expires_on: date


class WarrantyEnding(BaseModel):
    contract_id: uuid.UUID
    ends_on: date


class ContractAmended(BaseModel):
    """A variation the customer accepted changed it (BUSINESS_WORKFLOWS G5). Projects adjust their
    budget on it from Phase 5 on (G6)."""

    contract_id: uuid.UUID
    amendment_id: uuid.UUID


CONTRACT_ASSIGNED: Final = EventType("contracts.contract.assigned", ContractAssigned)
GUARANTEE_EXPIRING: Final = EventType("contracts.guarantee.expiring", GuaranteeExpiring)
WARRANTY_ENDING: Final = EventType("contracts.warranty.ending", WarrantyEnding)
CONTRACT_AMENDED: Final = EventType("contracts.contract.amended", ContractAmended)
EVENT_TYPES: Final = (CONTRACT_ASSIGNED, GUARANTEE_EXPIRING, WARRANTY_ENDING, CONTRACT_AMENDED)
