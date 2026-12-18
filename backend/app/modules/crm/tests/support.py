"""Test support for the CRM: one organization's sales office, with records made directly (D-121).

Records are as the services would leave them, so a test of one endpoint doesn't depend on others.
Everything is synthetic.
"""

import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any, Final

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.tests.support import Person, Staff
from app.modules.crm.enums import ActivityKind, CustomerKind, StageOutcome
from app.modules.crm.models import (
    CUSTOMER,
    CatalogEntry,
    CrmActivity,
    Customer,
    CustomerContact,
    CustomerRating,
    CustomerSegment,
    Lead,
    LostReason,
    Opportunity,
    PipelineStage,
)
from app.modules.crm.permissions import PERMISSIONS
from app.modules.crm.services.setup import set_up_pipeline
from app.modules.crm.services.stages import pipeline
from app.modules.finance.interface import PartnerKind, SourceRef, keep_partner
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import FeatureFlagDefinition
from app.shared.services.scope import DataScope, Reach
from tests.support.access import Caller, GrantTable

MODULES: Final = (
    *("users", "organizations", "employees", "access", "settings"),
    *("approvals", "notifications", "documents", "finance", "search", "crm"),
)
ALL_PERMISSIONS: Final = tuple(definition.code for definition in PERMISSIONS)
CUSTOMERS: Final = "/api/v1/customers"
SEGMENTS: Final = "/api/v1/customer-segments"
SOURCES: Final = "/api/v1/lead-sources"
LOST_REASONS: Final = "/api/v1/lost-reasons"
STAGES: Final = "/api/v1/pipeline-stages"
LEADS: Final = "/api/v1/leads"
OPPORTUNITIES: Final = "/api/v1/opportunities"
ACTIVITIES: Final = "/api/v1/crm-activities"
# When the activities made here take place, unless a test says otherwise.
LONG_AGO: Final = datetime(2026, 11, 2, 9, tzinfo=UTC)


def switched_on(registry: ModuleRegistry) -> None:
    """The module's flag starts off until Phase 4 passes its gate."""
    flag = FeatureFlagDefinition("module.crm", default=True)
    registry.feature_flags[flag.key] = flag


def reach_of(*people: Person) -> Reach:
    """What a narrow grant covers: these people's records."""
    return Reach(user_ids=frozenset(person.user_id for person in people))


@dataclass
class SalesOffice:
    session: AsyncSession
    staff: Staff
    grants: GrantTable
    _sequence: int = field(default=0)

    @property
    def organization_id(self) -> uuid.UUID:
        return self.staff.records.organization_id

    async def person(self, **options: Any) -> Person:
        person = await self.staff.person(**options)
        await self.session.commit()
        return person

    def caller(self, person: Person, *codes: str, over: Reach | None = None) -> Caller:
        """The person as an API caller, holding the codes over the whole organization, or over the
        records in `over`."""
        scope = DataScope.ORGANIZATION if over is None else DataScope.DEPARTMENT
        self.grants.grant(person.user_id, self.organization_id, *codes, scope=scope, reach=over)
        return Caller(person.user_id, self.organization_id)

    def next(self) -> int:
        self._sequence += 1
        return self._sequence

    async def add(self, record: Any) -> uuid.UUID:
        self.session.add(record)
        await self.session.commit()
        record_id: uuid.UUID = record.id
        return record_id

    def ids(self) -> dict[str, uuid.UUID]:
        return {"id": uuid.uuid7(), "organization_id": self.organization_id}

    async def entry(self, model: type[CatalogEntry] = CustomerSegment, **values: Any) -> uuid.UUID:
        """An entry of one of the organization's lists."""
        defaults = {"name_en": f"Synthetic entry {self.next():03d}"}
        return await self.add(model(**self.ids(), **(defaults | values)))

    async def customer(self, owner: Person, **values: Any) -> uuid.UUID:
        number = self.next()
        defaults: dict[str, Any] = {
            "number": f"CUS-TEST-{uuid.uuid7().hex[-6:].upper()}-{number:03d}",
            "kind": CustomerKind.COMPANY,
            "name_en": f"Synthetic customer {number:03d}",
            "owner_user_id": owner.user_id,
        }
        ids, values = self.ids(), defaults | values
        partner_id = await keep_partner(
            self.session,
            self.organization_id,
            PartnerKind.CUSTOMER,
            SourceRef(CUSTOMER, ids["id"]),
            name_en=values["name_en"],
            name_ar=values.get("name_ar"),
        )
        return await self.add(Customer(**ids, finance_partner_id=partner_id, **values))

    async def contact(self, customer_id: uuid.UUID, **values: Any) -> uuid.UUID:
        defaults = {"customer_id": customer_id, "name": f"Synthetic contact {self.next():03d}"}
        return await self.add(CustomerContact(**self.ids(), **(defaults | values)))

    async def rating(self, customer_id: uuid.UUID, score: int = 4, **values: Any) -> uuid.UUID:
        defaults = {"customer_id": customer_id, "score": score, "rated_on": date(2026, 12, 1)}
        return await self.add(CustomerRating(**self.ids(), **(defaults | values)))

    async def stages(self) -> dict[str, uuid.UUID]:
        """The default pipeline's stages by their English names, set up on first use."""
        if not await pipeline(self.session, self.organization_id):
            await set_up_pipeline(self.session, self.organization_id)
            await self.session.commit()
        stages = await pipeline(self.session, self.organization_id)
        return {str(stage.name_en): stage.id for stage in stages}

    async def lead(self, owner: Person, **values: Any) -> uuid.UUID:
        number = self.next()
        defaults: dict[str, Any] = {
            "number": f"LEAD-TEST-{uuid.uuid7().hex[-6:].upper()}-{number:03d}",
            "subject": f"Synthetic need {number:03d}",
            "company_name": f"Synthetic company {number:03d}",
            "owner_user_id": owner.user_id,
        }
        return await self.add(Lead(**self.ids(), **(defaults | values)))

    async def opportunity(self, owner: Person, stage: str = "New lead", **values: Any) -> uuid.UUID:
        """Of a new customer of the owner's, in one of the default pipeline's stages."""
        stage_id = (await self.stages())[stage]
        at = await self.session.get_one(PipelineStage, stage_id)
        number = self.next()
        defaults: dict[str, Any] = {
            "number": f"OPP-TEST-{uuid.uuid7().hex[-6:].upper()}-{number:03d}",
            "title": f"Synthetic opportunity {number:03d}",
            "owner_user_id": owner.user_id,
            "stage_id": stage_id,
            "outcome": at.outcome,
            "probability": at.probability,
        }
        if "customer_id" not in values:
            defaults["customer_id"] = await self.customer(owner)
        if at.outcome != StageOutcome.OPEN:
            defaults["closed_at"] = datetime.now(UTC)
        if at.outcome == StageOutcome.LOST:
            defaults["lost_reason_id"] = await self.entry(LostReason)
        return await self.add(Opportunity(**self.ids(), **(defaults | values)))

    async def activity(self, owner: Person, **values: Any) -> uuid.UUID:
        """With a new customer of the owner's, unless `values` say with whom."""
        defaults: dict[str, Any] = {
            "kind": ActivityKind.CALL,
            "subject": f"Synthetic call {self.next():03d}",
            "scheduled_at": LONG_AGO,
            "owner_user_id": owner.user_id,
        }
        if not {"customer_id", "lead_id"} & set(values):
            defaults["customer_id"] = await self.customer(owner)
        return await self.add(CrmActivity(**self.ids(), **(defaults | values)))

    async def reload[RecordT](self, model: type[RecordT], record_id: uuid.UUID) -> RecordT | None:
        return await self.session.get(model, record_id, populate_existing=True)

    async def all[RecordT](self, model: type[RecordT], *conditions: Any) -> list[RecordT]:
        mine = model.organization_id == self.organization_id  # type: ignore[attr-defined]
        statement = select(model).where(mine, *conditions).execution_options(populate_existing=True)
        return list((await self.session.execute(statement)).scalars())


async def listed(
    client: httpx.AsyncClient, caller: Caller, url: str = CUSTOMERS, **params: Any
) -> list[uuid.UUID]:
    """The ids of a list, in its order."""
    response = await client.get(url, params=params, headers=caller.headers)
    assert response.status_code == 200, response.text
    return [uuid.UUID(item["id"]) for item in response.json()["items"]]


def worth(amount: str, currency: str = "EGP") -> dict[str, Any]:
    """An estimated value, for a record made directly."""
    return {"estimated_value": Decimal(amount), "currency_code": currency}
