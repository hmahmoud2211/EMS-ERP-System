"""What the ledger counts by, and its settings: `/analytic-accounts`, `/finance-partners`, and
`/finance-settings` (D-095)."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.modules.finance.repositories.specs import ANALYTIC_ACCOUNT_SPEC, FINANCE_PARTNER_SPEC
from app.modules.finance.routers.common import (
    STEP_UP,
    TAGS,
    CanManageSettings,
    CanView,
    CanViewAnalyticAccounts,
)
from app.modules.finance.schemas.journals import (
    AnalyticAccountRead,
    FinancePartnerRead,
    FinanceSettingsRead,
    FinanceSettingsUpdate,
)
from app.modules.finance.services.dimensions import DimensionService
from app.modules.finance.services.finance_settings import FinanceSettingsService
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(tags=TAGS)
analytic_query = ListQueryDependency(ANALYTIC_ACCOUNT_SPEC)
partner_query = ListQueryDependency(FINANCE_PARTNER_SPEC)
SETTINGS = "/finance-settings"


@router.get(
    "/analytic-accounts",
    name="finance_list_analytic_accounts",
    openapi_extra=analytic_query.openapi_extra,
)
async def list_analytic_accounts(
    session: DbSession,
    access: CanViewAnalyticAccounts,
    query: Annotated[ListQuery, Depends(analytic_query)],
) -> ListResponse[AnalyticAccountRead]:
    """One for each project, contract, or the like. Their modules keep them up to date."""
    page = await DimensionService(session, access).analytic_accounts(query)
    return ListResponse[AnalyticAccountRead].from_page(page, AnalyticAccountRead)


@router.get(
    "/finance-partners",
    name="finance_list_finance_partners",
    openapi_extra=partner_query.openapi_extra,
)
async def list_finance_partners(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(partner_query)]
) -> ListResponse[FinancePartnerRead]:
    """Customers, suppliers, and employees. Their modules keep them up to date."""
    page = await DimensionService(session, access).partners(query)
    return ListResponse[FinancePartnerRead].from_page(page, FinancePartnerRead)


@router.get(SETTINGS, name="finance_get_finance_settings")
async def get_finance_settings(session: DbSession, access: CanView) -> FinanceSettingsRead:
    return await FinanceSettingsService(session, access).get()


@router.put(
    SETTINGS,
    name="finance_update_finance_settings",
    dependencies=STEP_UP,
    responses=error_responses(422),
)
async def update_finance_settings(
    payload: FinanceSettingsUpdate, session: DbSession, access: CanManageSettings
) -> FinanceSettingsRead:
    return await FinanceSettingsService(session, access).replace(payload)
