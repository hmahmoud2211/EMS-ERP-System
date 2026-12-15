"""Fiscal years and their periods: `/fiscal-years` and `/accounting-periods` (D-095)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.modules.finance.repositories.specs import FISCAL_YEAR_SPEC
from app.modules.finance.routers.common import (
    CONFLICT_RESPONSES,
    STEP_UP,
    TAGS,
    CanLockPeriods,
    CanManageFiscalYears,
    CanView,
)
from app.modules.finance.schemas.journals import (
    AccountingPeriodRead,
    FiscalYearCreate,
    FiscalYearRead,
)
from app.modules.finance.services.fiscal_years import FiscalYearService
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(tags=TAGS)
list_query = ListQueryDependency(FISCAL_YEAR_SPEC)
YEARS, YEAR = "/fiscal-years", "/fiscal-years/{fiscal_year_id}"
PERIOD = "/accounting-periods/{accounting_period_id}"


@router.get(YEARS, name="finance_list_fiscal_years", openapi_extra=list_query.openapi_extra)
async def list_fiscal_years(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[FiscalYearRead]:
    """The latest first, each with its periods."""
    service = FiscalYearService(session, access)
    page = await service.page(query)
    return listed(page, await service.read(page.items))


@router.get(YEAR, name="finance_get_fiscal_year")
async def get_fiscal_year(
    fiscal_year_id: uuid.UUID, session: DbSession, access: CanView
) -> FiscalYearRead:
    service = FiscalYearService(session, access)
    [year] = await service.read([await service.get(fiscal_year_id)])
    return year


@router.post(
    YEARS,
    name="finance_create_fiscal_year",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_fiscal_year(
    payload: FiscalYearCreate,
    session: DbSession,
    access: CanManageFiscalYears,
    request: Request,
    response: Response,
) -> FiscalYearRead:
    """With its twelve periods, all open. `409 finance.fiscal_year_overlaps` when a day of it is
    in another year already."""
    service = FiscalYearService(session, access)
    year = await service.create(payload)
    set_location(request, response, "finance_get_fiscal_year", fiscal_year_id=year.id)
    [read] = await service.read([year])
    return read


@router.delete(
    YEAR,
    name="finance_delete_fiscal_year",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=error_responses(409),
)
async def delete_fiscal_year(
    fiscal_year_id: uuid.UUID, session: DbSession, access: CanManageFiscalYears
) -> None:
    """Only while nothing was posted into it and none of its periods is locked."""
    await FiscalYearService(session, access).delete(fiscal_year_id)


@router.post(
    f"{PERIOD}/actions/lock",
    name="finance_lock_accounting_period",
    dependencies=STEP_UP,
    responses=CONFLICT_RESPONSES,
)
async def lock_accounting_period(
    accounting_period_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanLockPeriods,
) -> AccountingPeriodRead:
    """Nothing is posted into it until it is unlocked."""
    service = FiscalYearService(session, access)
    return await service.read_period(await service.lock(accounting_period_id, payload.version))


@router.post(
    f"{PERIOD}/actions/unlock",
    name="finance_unlock_accounting_period",
    dependencies=STEP_UP,
    responses=CONFLICT_RESPONSES,
)
async def unlock_accounting_period(
    accounting_period_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanLockPeriods,
) -> AccountingPeriodRead:
    service = FiscalYearService(session, access)
    return await service.read_period(await service.unlock(accounting_period_id, payload.version))
