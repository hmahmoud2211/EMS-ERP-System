"""Schemas for the lists that an organization sets up for its CRM (D-121)."""

import uuid
from datetime import datetime
from typing import Annotated, ClassVar

from pydantic import Field

from app.modules.crm.enums import StageOutcome
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import ShortText
from app.shared.schemas.money import DecimalText, PlainDecimal

type Percent = Annotated[
    DecimalText, Field(ge=0, le=100, decimal_places=2, description="In percent", examples=["40"])
]


class CatalogCreate(RequestSchema):
    """At least one name is required."""

    name_en: ShortText | None = None
    name_ar: ShortText | None = None


class CatalogUpdate(UpdateSchema):
    """`active: false` takes an entry out of use; records that have it keep it."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"active"})

    name_en: ShortText | None = None
    name_ar: ShortText | None = None
    active: bool | None = None


class CrmEntrySummary(ResponseSchema):
    id: uuid.UUID
    name_en: str | None
    name_ar: str | None


class CatalogRead(CrmEntrySummary):
    active: bool
    version: int
    created_at: datetime
    updated_at: datetime


class StageCreate(CatalogCreate):
    """It goes in after the other stages of its outcome."""

    outcome: StageOutcome = Field(
        default=StageOutcome.OPEN, description="What the stage means. It never changes"
    )
    probability: Percent | None = Field(
        default=None, description="Of an open stage. One that is won is 100, and one lost is 0"
    )


class StageUpdate(CatalogUpdate):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"active", "probability"})

    probability: Percent | None = None


class StageOrder(RequestSchema):
    stage_ids: list[uuid.UUID] = Field(
        min_length=1, max_length=100, description="Every stage of the pipeline, once"
    )


class StageSummary(CrmEntrySummary):
    outcome: StageOutcome


class StageRead(CatalogRead):
    outcome: StageOutcome
    position: int
    probability: PlainDecimal


class StageList(ResponseSchema):
    items: list[StageRead]
