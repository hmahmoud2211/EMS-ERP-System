"""Summaries of the records that others name, whoever's they are: one query for each kind."""

import uuid
from collections.abc import Iterable
from typing import Any

from app.modules.crm.services.access import CrmDesk
from app.modules.users.interface import UserSummary, user_summaries
from app.shared.repositories.records import RecordRepository
from app.shared.schemas.base import ResponseSchema


class Related:
    def __init__(self, desk: CrmDesk) -> None:
        self.session = desk.session
        self.organization_id = desk.organization_id

    async def of[SchemaT: ResponseSchema](
        self, model: type[Any], schema: type[SchemaT], ids: Iterable[uuid.UUID | None]
    ) -> Named[SchemaT]:
        records: RecordRepository[Any] = RecordRepository(self.session, model, self.organization_id)
        wanted = {each for each in ids if each is not None}
        found = await records.among(wanted)
        return Named({key: schema.model_validate(record) for key, record in found.items()})

    async def users(self, ids: Iterable[uuid.UUID | None]) -> Named[UserSummary]:
        wanted = {each for each in ids if each is not None}
        return Named(await user_summaries(self.session, wanted))


class Named[SchemaT]:
    """The summaries by id. A record that names nothing has none."""

    def __init__(self, by_id: dict[uuid.UUID, SchemaT]) -> None:
        self._by_id = by_id

    def get(self, record_id: uuid.UUID | None) -> SchemaT | None:
        return self._by_id.get(record_id) if record_id is not None else None

    def __getitem__(self, record_id: uuid.UUID) -> SchemaT:
        return self._by_id[record_id]
