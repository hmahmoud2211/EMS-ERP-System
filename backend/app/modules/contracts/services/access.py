"""Who sees and changes which contracts (D-130, PERMISSIONS §3).

A contract is its owner's. A caller sees one when their `contracts.view` covers the owner, and
changes it when the permission for that covers them too. Its approvers, and those of a variation of
it, read it while they decide, without any permission of the module. What the caller can't see is
`404`; what they see but may not change is `403`.
"""

import uuid

from sqlalchemy import ColumnElement
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import Caller
from app.modules.approvals.interface import lock_approval, reviews
from app.modules.contracts import permissions
from app.modules.contracts.enums import VariationStatus
from app.modules.contracts.models import (
    CONTRACT,
    VARIATION,
    Contract,
    ContractAmendment,
    ContractGuarantee,
    ContractMilestone,
    ContractVariation,
)
from app.shared.registries import ModuleRegistry
from app.shared.repositories.records import RecordRepository
from app.shared.services.coverage import covers
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import found
from app.shared.services.versioning import ensure_version


class ContractDesk:
    """The caller's contracts, for the module's services."""

    def __init__(self, session: AsyncSession, registry: ModuleRegistry, caller: Caller) -> None:
        self.session = session
        self.registry = registry
        self.caller = caller
        self.organization_id = organization_id = caller.organization_id
        self.user_id = caller.principal.user_id
        self.contracts = RecordRepository(session, Contract, organization_id)
        self.milestones = RecordRepository(session, ContractMilestone, organization_id)
        self.guarantees = RecordRepository(session, ContractGuarantee, organization_id)
        self.variations = RecordRepository(session, ContractVariation, organization_id)
        self.amendments = RecordRepository(session, ContractAmendment, organization_id)

    async def owned(self, permission: str) -> ColumnElement[bool]:
        """Those whose owner the caller's grant of the permission covers."""
        return await covers(self.registry, self.caller, permission, Contract.owner_user_id)

    async def page(self, query: ListQuery) -> Page[Contract]:
        statement = self.contracts.scoped(await self.owned(permissions.VIEW))
        return await paginate(self.session, statement, query)

    async def seen(self, contract_id: uuid.UUID) -> Contract | None:
        contract = await self.contracts.one(
            Contract.id == contract_id, await self.owned(permissions.VIEW)
        )
        if contract is not None or not await self.reviews(contract_id):
            return contract
        return await self.contracts.get(contract_id)

    async def reviews(self, contract_id: uuid.UUID) -> bool:
        """Whether the caller is one of its approvers now, or of one of its variations."""
        if await self._reviews(CONTRACT, contract_id):
            return True
        in_review = await self.variations.all(
            ContractVariation.contract_id == contract_id,
            ContractVariation.status == VariationStatus.IN_REVIEW,
        )
        for variation in in_review:
            if await self._reviews(VARIATION, variation.id):
                return True
        return False

    async def to_read(self, contract_id: uuid.UUID) -> Contract:
        return found(await self.seen(contract_id))

    async def may(self, permission: str, contract_id: uuid.UUID) -> bool:
        return await self.contracts.any(Contract.id == contract_id, await self.owned(permission))

    async def to_change(
        self, contract_id: uuid.UUID, permission: str, version: int | None = None
    ) -> Contract:
        """Locked after its approval in progress, the order an approver's decision takes too, and
        still at the version the caller read."""
        await self.to_read(contract_id)
        await lock_approval(self.session, self.organization_id, CONTRACT, contract_id)
        contract = found(await self.contracts.get(contract_id, lock=True))
        if not await self.may(permission, contract_id):
            raise AppError(ErrorCode.PERMISSION_DENIED)
        if version is not None:
            ensure_version(contract.version, version)
        return contract

    async def variation(self, variation_id: uuid.UUID) -> tuple[Contract, ContractVariation]:
        """One of a contract the caller sees, or one they approve."""
        variation = found(await self.variations.get(variation_id))
        contract = await self.seen(variation.contract_id)
        if contract is None:
            if not await self._reviews(VARIATION, variation_id):
                raise AppError(ErrorCode.NOT_FOUND)
            contract = found(await self.contracts.get(variation.contract_id))
        return contract, variation

    async def variation_to_change(
        self,
        contract_id: uuid.UUID,
        variation_id: uuid.UUID,
        permission: str,
        version: int | None = None,
    ) -> tuple[Contract, ContractVariation]:
        """Its contract, then its approval, then the variation: locked in the order the engine
        takes them, and still at the version the caller read."""
        contract = await self.to_change(contract_id, permission)
        await lock_approval(self.session, self.organization_id, VARIATION, variation_id)
        variation = await self.variations.one(
            ContractVariation.id == variation_id,
            ContractVariation.contract_id == contract_id,
            lock=True,
        )
        variation = found(variation)
        if version is not None:
            ensure_version(variation.version, version)
        return contract, variation

    async def _reviews(self, entity_type: str, entity_id: uuid.UUID) -> bool:
        return await reviews(
            self.session, self.organization_id, self.user_id, entity_type, entity_id
        )
