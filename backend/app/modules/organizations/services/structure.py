"""The service base for branches, departments, teams, positions, cost centers, and locations.

Subclasses add their own create and update rules. This base owns what they share: the
organization scope, lookups, status actions, deletion, and the transaction (Rule §11: services
own the unit of work and commit once it succeeds).

Reading works with a narrow `organizations.view` grant, filtered by its reach in the repository.
Every change needs an organization-wide grant of the record type's `manage` permission (D-072).
"""

import uuid
from collections.abc import Awaitable, Callable, Mapping
from typing import Any, ClassVar

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.core.permissions import AccessContext
from app.modules.organizations.enums import RecordStatus
from app.modules.organizations.exceptions import OrganizationsError, organizations_error
from app.modules.organizations.models import TenantStructureRecord
from app.modules.organizations.repositories.structure import StructureRepository
from app.shared.services.integrity import delete_unreferenced, guarded_write
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import (
    ReferenceCheck,
    StatusRecord,
    apply,
    change_status,
    ensure_named,
    found,
    merged,
    record_scope,
)
from app.shared.services.usage import UsageChecks
from app.shared.services.versioning import ensure_version


class StructureService[ModelT: TenantStructureRecord]:
    model: ClassVar[type[Any]]
    # Constraint name -> request field, for violations reported by the database.
    constraints: ClassVar[Mapping[str, str]]
    # The bilingual pair of which at least one value is required.
    names: ClassVar[tuple[str, str]] = ("name_en", "name_ar")
    # The name other modules register usage checks under (`organizations.usage`).
    usage_target: ClassVar[str]

    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.access = access
        self.scope = record_scope(access)
        self.repository: StructureRepository[ModelT] = StructureRepository(session, self.model)

    async def page(self, query: ListQuery) -> Page[ModelT]:
        return await self.repository.page(self.scope, query)

    async def get(self, record_id: uuid.UUID) -> ModelT:
        return found(await self.repository.get(self.scope, record_id))

    async def activate(self, record_id: uuid.UUID, version: int) -> ModelT:
        record = await self.get(record_id)
        blocker = await self.activation_blocker(record)
        return await self._change_status(record, RecordStatus.ACTIVE, version, blocker)

    async def deactivate(self, record_id: uuid.UUID, version: int, usage: UsageChecks) -> ModelT:
        """Refused while active structure records, or records of other modules, depend on it."""
        record = await self.get(record_id)
        blocker = await self.deactivation_blocker(record)
        if blocker is None and await usage.in_use(
            self.session, self.usage_target, record.organization_id, record.id
        ):
            blocker = organizations_error(OrganizationsError.ACTIVE_DEPENDENTS)
        return await self._change_status(record, RecordStatus.INACTIVE, version, blocker)

    async def delete(self, record_id: uuid.UUID) -> None:
        """Deletes a record nothing refers to. A record in use must be deactivated instead."""
        record = await self.get(record_id)
        await delete_unreferenced(self.session, record)
        await self.session.commit()

    async def activation_blocker(self, record: ModelT) -> AppError | None:
        """The error that forbids activating `record`, if any. Overridden per record type."""
        return None

    async def deactivation_blocker(self, record: ModelT) -> AppError | None:
        """The error that forbids deactivating `record`, if any. Overridden per record type."""
        return None

    async def _change_status(
        self, record: ModelT, target: RecordStatus, version: int, blocker: AppError | None
    ) -> ModelT:
        async with guarded_write(self.session, self.constraints):
            change_status(record, target, version, blocker)
        return await self._committed(record.id)

    async def _insert(self, values: Mapping[str, Any]) -> ModelT:
        ensure_named(values, *self.names)
        record: ModelT = self.model(organization_id=self.scope.organization_id, **values)
        async with guarded_write(self.session, self.constraints):
            self.session.add(record)
        return await self._committed(record.id)

    async def _update(
        self,
        record: ModelT,
        version: int,
        changes: Mapping[str, Any],
        also: Callable[[], Awaitable[None]] | None = None,
    ) -> ModelT:
        """Applies `changes`, plus `also` in the same savepoint, then commits."""
        ensure_version(record.version, version)
        ensure_named(merged(record, changes, *self.names), *self.names)
        async with guarded_write(self.session, self.constraints):
            apply(record, changes)
            if also is not None:
                await also()
        return await self._committed(record.id)

    async def _require_active[RefT: TenantStructureRecord](
        self, field: str, model: type[RefT], record_id: uuid.UUID | None
    ) -> RefT | None:
        """The referenced record of the same organization; `422` if it is missing or inactive."""
        if record_id is None:
            return None
        checks = ReferenceCheck()
        record = checks.check(
            field, await StructureRepository(self.session, model).get(self.scope, record_id)
        )
        checks.raise_if_any()
        return record

    @staticmethod
    def _parent_blocker(*parents: StatusRecord | None) -> AppError | None:
        """A record can't be activated while a record it belongs to is inactive."""
        if any(parent is not None and parent.status != RecordStatus.ACTIVE for parent in parents):
            return organizations_error(OrganizationsError.PARENT_INACTIVE)
        return None

    async def _committed(self, record_id: uuid.UUID) -> ModelT:
        await self.session.commit()
        return await self.get(record_id)
