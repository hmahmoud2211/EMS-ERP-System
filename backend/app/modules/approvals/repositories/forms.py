"""Queries for form definitions and their versions. Repositories never commit (Rule §11)."""

import uuid
from collections.abc import Collection

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.enums import VersionStatus
from app.modules.approvals.models import FormDefinition, FormVersion
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.scope import OrgScope


def _locked[RowT: FormDefinition | FormVersion](
    statement: Select[RowT], lock: bool
) -> Select[RowT]:
    if not lock:
        return statement
    return statement.with_for_update().execution_options(populate_existing=True)


class FormRepository:
    def __init__(self, session: AsyncSession, scope: OrgScope) -> None:
        self.session = session
        self.scope = scope

    def _definitions(self) -> Select[FormDefinition]:
        return select(FormDefinition).where(self.scope.where(FormDefinition.organization_id))

    async def page(self, query: ListQuery) -> Page[FormDefinition]:
        return await paginate(self.session, self._definitions(), query)

    async def definition(
        self, definition_id: uuid.UUID, *, lock: bool = False
    ) -> FormDefinition | None:
        statement = self._definitions().where(FormDefinition.id == definition_id)
        return (await self.session.execute(_locked(statement, lock))).scalar_one_or_none()

    def _versions(self) -> Select[FormVersion]:
        return select(FormVersion).where(self.scope.where(FormVersion.organization_id))

    async def versions(self, definition_id: uuid.UUID) -> list[FormVersion]:
        statement = self._versions().where(FormVersion.form_definition_id == definition_id)
        rows = await self.session.execute(statement.order_by(FormVersion.version_no.desc()))
        return list(rows.scalars())

    async def version(self, version_id: uuid.UUID, *, lock: bool = False) -> FormVersion | None:
        statement = self._versions().where(FormVersion.id == version_id)
        return (await self.session.execute(_locked(statement, lock))).scalar_one_or_none()

    async def versions_by_id(
        self, version_ids: Collection[uuid.UUID]
    ) -> dict[uuid.UUID, FormVersion]:
        if not version_ids:
            return {}
        statement = self._versions().where(FormVersion.id.in_(version_ids))
        return {
            version.id: version for version in (await self.session.execute(statement)).scalars()
        }

    async def version_in(
        self, definition_id: uuid.UUID, status: VersionStatus
    ) -> FormVersion | None:
        """The form's draft or published version, if it has one."""
        statement = self._versions().where(
            FormVersion.form_definition_id == definition_id, FormVersion.status == status
        )
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def last_version_no(self, definition_id: uuid.UUID) -> int:
        statement = select(func.coalesce(func.max(FormVersion.version_no), 0)).where(
            FormVersion.form_definition_id == definition_id
        )
        return int((await self.session.execute(statement)).scalar_one())

    def add(self, record: FormDefinition | FormVersion) -> None:
        self.session.add(record)
