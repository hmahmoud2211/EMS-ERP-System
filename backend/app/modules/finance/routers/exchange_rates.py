"""Exchange rates to the base currency: `/exchange-rates` (D-095)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.finance.repositories.specs import EXCHANGE_RATE_SPEC
from app.modules.finance.routers.common import CONFLICT_RESPONSES, TAGS, CanManageRates, CanView
from app.modules.finance.schemas.journals import (
    ExchangeRateCreate,
    ExchangeRateRead,
    ExchangeRateUpdate,
)
from app.modules.finance.services.exchange_rates import ExchangeRateService
from app.shared.http import set_location
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/exchange-rates", tags=TAGS)
list_query = ListQueryDependency(EXCHANGE_RATE_SPEC)
ITEM = "/{exchange_rate_id}"


@router.get("", name="finance_list_exchange_rates", openapi_extra=list_query.openapi_extra)
async def list_exchange_rates(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[ExchangeRateRead]:
    page = await ExchangeRateService(session, access).page(query)
    return ListResponse[ExchangeRateRead].from_page(page, ExchangeRateRead)


@router.get(ITEM, name="finance_get_exchange_rate")
async def get_exchange_rate(
    exchange_rate_id: uuid.UUID, session: DbSession, access: CanView
) -> ExchangeRateRead:
    rate = await ExchangeRateService(session, access).get(exchange_rate_id)
    return ExchangeRateRead.model_validate(rate)


@router.post(
    "",
    name="finance_create_exchange_rate",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_exchange_rate(
    payload: ExchangeRateCreate,
    session: DbSession,
    access: CanManageRates,
    request: Request,
    response: Response,
) -> ExchangeRateRead:
    """One per currency and day. Posting an entry uses its own day's rate, and no other."""
    rate = await ExchangeRateService(session, access).create(payload)
    set_location(request, response, "finance_get_exchange_rate", exchange_rate_id=rate.id)
    return ExchangeRateRead.model_validate(rate)


@router.patch(ITEM, name="finance_update_exchange_rate", responses=CONFLICT_RESPONSES)
async def update_exchange_rate(
    exchange_rate_id: uuid.UUID,
    payload: ExchangeRateUpdate,
    session: DbSession,
    access: CanManageRates,
) -> ExchangeRateRead:
    """For the entries posted from then on."""
    rate = await ExchangeRateService(session, access).update(exchange_rate_id, payload)
    return ExchangeRateRead.model_validate(rate)


@router.delete(ITEM, name="finance_delete_exchange_rate", status_code=status.HTTP_204_NO_CONTENT)
async def delete_exchange_rate(
    exchange_rate_id: uuid.UUID, session: DbSession, access: CanManageRates
) -> None:
    await ExchangeRateService(session, access).delete(exchange_rate_id)
