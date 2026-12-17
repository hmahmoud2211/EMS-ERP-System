"""The state of one seed run: whom it acts as, the ids found or made, and what it created."""

import uuid
from collections import Counter
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cli.inputs import Inputs
from app.cli.runtime import NO_ORGANIZATION, Operator, Runtime
from app.core.permissions import AccessContext


@dataclass
class Seeding:
    runtime: Runtime
    inputs: Inputs
    operator: Operator
    organization_id: uuid.UUID = NO_ORGANIZATION
    # Every record by its code (accounts by their email, those without a code by their name),
    # whether found or created.
    ids: dict[str, uuid.UUID] = field(default_factory=dict)
    created: Counter[str] = field(default_factory=Counter)
    _password: str | None = None

    @property
    def session(self) -> AsyncSession:
        return self.runtime.session

    def access(self, permission: str) -> AccessContext:
        return self.operator.access(self.organization_id, permission)

    def password(self) -> str:
        """Asked only when an account has to be created, then reused for the others."""
        if self._password is None:
            self._password = self.inputs.secret(
                "EMS_SEED_PASSWORD", "Password for the synthetic accounts"
            )
        return self._password

    async def ensure(
        self,
        kind: str,
        key: str,
        model: Any,
        create: Callable[[], Awaitable[Any]],
        *,
        by: str = "code",
    ) -> uuid.UUID:
        """The organization's record with this code, created if it is missing. Records without one
        are found `by` their name: nothing keeps that unique, so the first one counts."""
        statement = (
            select(model.id)
            .where(model.organization_id == self.organization_id, getattr(model, by) == key)
            .order_by(model.id)
            .limit(1)
        )
        found: uuid.UUID | None = (await self.session.execute(statement)).scalar_one_or_none()
        if found is None:
            record = await create()
            found = record.id
            self.created[kind] += 1
        record_id: uuid.UUID = found
        self.ids[key] = record_id
        return record_id
