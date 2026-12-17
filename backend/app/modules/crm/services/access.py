"""Who sees and changes which records of the CRM (D-121, D-122, PERMISSIONS §3).

A customer is its account manager's; a lead, an opportunity, and an activity are whoever's follows
them up. A caller sees a record when their `crm.view` covers that person, and changes it when the
permission for that covers them too. A customer also shows to whoever sees a lead or an opportunity
of it, and an activity to whoever sees what it is about. What they can't see is `404`; what they see
but may not change is `403`.
"""

import uuid
from collections.abc import Awaitable, Callable
from typing import Any

from sqlalchemy import ColumnElement, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import Caller
from app.modules.crm import permissions
from app.modules.crm.models import CrmActivity, Customer, Lead, Opportunity
from app.modules.users.interface import may_take
from app.shared.registries import ModuleRegistry
from app.shared.repositories.records import RecordRepository
from app.shared.services.coverage import covers
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import found
from app.shared.services.versioning import ensure_version

type Also = Callable[[], Awaitable[list[ColumnElement[bool]]]]


class OwnedRecords[RecordT: Customer | Lead | Opportunity | CrmActivity]:
    """One kind of the caller's records. `also` gives the other ways to see one than through its
    owner."""

    def __init__(self, desk: CrmDesk, model: type[RecordT], also: Also | None = None) -> None:
        self.desk = desk
        self.model: Any = model
        self.also = also
        self.repository = RecordRepository(desk.session, model, desk.organization_id)

    async def owned(self, permission: str) -> ColumnElement[bool]:
        """Those whose owner the caller's grant covers."""
        desk = self.desk
        return await covers(desk.registry, desk.caller, permission, self.model.owner_user_id)

    async def visible(self) -> ColumnElement[bool]:
        others = await self.also() if self.also is not None else []
        return or_(await self.owned(permissions.VIEW), *others)

    async def page(self, query: ListQuery) -> Page[RecordT]:
        statement = self.repository.scoped(await self.visible())
        return await paginate(self.desk.session, statement, query)

    async def seen(self, record_id: uuid.UUID | None) -> RecordT | None:
        if record_id is None:
            return None
        return await self.repository.one(self.model.id == record_id, await self.visible())

    async def to_read(self, record_id: uuid.UUID) -> RecordT:
        return found(await self.seen(record_id))

    async def may(self, permission: str, record_id: uuid.UUID) -> bool:
        return await self.repository.any(self.model.id == record_id, await self.owned(permission))

    async def to_change(
        self, record_id: uuid.UUID, permission: str, version: int | None = None
    ) -> RecordT:
        """Locked, so changes to the record and to what belongs to it wait for each other."""
        await self.to_read(record_id)
        record = found(await self.repository.get(record_id, lock=True))
        if not await self.may(permission, record_id):
            raise AppError(ErrorCode.PERMISSION_DENIED)
        if version is not None:
            ensure_version(record.version, version)
        return record


class CrmDesk:
    """The caller's records, for the module's services."""

    def __init__(self, session: AsyncSession, registry: ModuleRegistry, caller: Caller) -> None:
        self.session = session
        self.registry = registry
        self.caller = caller
        self.organization_id = caller.organization_id
        self.user_id = caller.principal.user_id
        self.customers = OwnedRecords(self, Customer, self._dealt_with)
        self.leads = OwnedRecords(self, Lead)
        self.opportunities = OwnedRecords(self, Opportunity)
        self.activities = OwnedRecords(self, CrmActivity, self._about_what_they_see)

    async def _dealt_with(self) -> list[ColumnElement[bool]]:
        """Customers of the leads and opportunities that the caller sees."""
        return [
            Customer.id.in_(
                select(model.customer_id).where(
                    model.organization_id == self.organization_id,
                    model.customer_id.is_not(None),
                    await records.visible(),
                )
            )
            for model, records in ((Lead, self.leads), (Opportunity, self.opportunities))
        ]

    async def _about_what_they_see(self) -> list[ColumnElement[bool]]:
        """Activities of the customers, leads, and opportunities whose owners the caller covers,
        and the caller's own."""
        about: list[tuple[Any, OwnedRecords[Any]]] = [
            (CrmActivity.customer_id, self.customers),
            (CrmActivity.lead_id, self.leads),
            (CrmActivity.opportunity_id, self.opportunities),
        ]
        if await self.caller.grant_for(permissions.VIEW) is None:
            return []
        conditions: list[ColumnElement[bool]] = [CrmActivity.owner_user_id == self.user_id]
        for column, records in about:
            theirs = records.repository.scoped(await records.owned(permissions.VIEW))
            conditions.append(column.in_(theirs.with_only_columns(records.model.id)))
        return conditions

    async def check_owner(self, permission: str, user_id: uuid.UUID) -> None:
        """Somebody who can be put in charge: the caller, or anybody else they may change the
        records of."""
        if await may_take(self.session, self.registry, self.caller, permission, user_id):
            return
        detail = field_detail("owner_user_id", FieldErrorCode.INVALID_REFERENCE)
        raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
