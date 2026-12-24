"""Schemas for how suppliers did (D-166)."""

import uuid
from datetime import date, datetime
from typing import Annotated

from pydantic import Field, StringConstraints

from app.modules.procurement.models.suppliers import SCORE_RANGE
from app.modules.users.interface import UserSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema
from app.shared.schemas.fields import Day

type SupplierScore = Annotated[
    int, Field(ge=SCORE_RANGE[0], le=SCORE_RANGE[1], description="5 is the best")
]


class SupplierEvaluationCreate(RequestSchema):
    evaluated_on: Day
    quality: SupplierScore
    delivery: SupplierScore
    price: SupplierScore
    service: SupplierScore
    comment: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]
        | None
    ) = None


class SupplierEvaluationRead(ResponseSchema):
    id: uuid.UUID
    evaluated_on: date
    quality: int
    delivery: int
    price: int
    service: int
    comment: str | None
    created_by: UserSummary | None
    created_at: datetime


class SupplierPerformance(ResponseSchema):
    """The averages over every evaluation so far. `overall` weighs the four alike."""

    overall: str = Field(examples=["4.3"])
    quality: str
    delivery: str
    price: str
    service: str
    count: int
