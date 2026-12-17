"""What employees have left, the ledger it comes from, and adjustments of it (D-107):
`/api/v1/leave-balances`, `/leave-ledger-entries`, and `/leave-adjustments`. One's own are under
`/me`, and need no permission (PERMISSIONS §6.2)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.core.database import DbSession
from app.core.idempotency import require_idempotency_key
from app.modules.employees.interface import (
    EMPLOYED_SPEC,
    employed_page,
    employees_in,
    own_record,
)
from app.modules.leave.repositories.ledger import LedgerRepository
from app.modules.leave.repositories.specs import LEDGER_SPEC
from app.modules.leave.routers.common import TAGS, CanAdjustBalances, CanView, Now, Own
from app.modules.leave.schemas.balances import (
    LeaveAdjustmentCreate,
    LeaveBalances,
    LeaveLedgerEntryRead,
)
from app.modules.leave.services.adjustments import adjust
from app.modules.leave.services.balances import BalanceViews
from app.modules.leave.services.setup import clock_of
from app.modules.leave.services.views import LeaveViews
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency
from app.shared.services.records import found
from app.shared.services.scope import OrgScope

router = APIRouter(tags=TAGS)
employee_query = ListQueryDependency(EMPLOYED_SPEC)
ledger_query = ListQueryDependency(LEDGER_SPEC)
BALANCES = "/leave-balances"
LEDGER = "/leave-ledger-entries"


async def _balances(
    session: DbSession, scope: OrgScope, employee_id: uuid.UUID, now: Now
) -> LeaveBalances:
    employment = found((await employees_in(session, scope, [employee_id])).get(employee_id))
    clock = await clock_of(session, scope.organization_id, now)
    [read] = await BalanceViews(session, scope.organization_id, clock).of([employment])
    return read


async def _entries(
    session: DbSession, scope: OrgScope, query: ListQuery
) -> ListResponse[LeaveLedgerEntryRead]:
    page = await LedgerRepository(session, scope.organization_id).page_in(scope, query)
    return listed(page, await LeaveViews(session, scope.organization_id).entries(page.items))


@router.get(BALANCES, name="leave_list_balances", openapi_extra=employee_query.openapi_extra)
async def list_balances(
    session: DbSession,
    access: CanView,
    now: Now,
    query: Annotated[ListQuery, Depends(employee_query)],
) -> ListResponse[LeaveBalances]:
    """Of the employees in reach, this leave year, whoever left in it included."""
    clock = await clock_of(session, access.organization_id, now)
    page = await employed_page(session, access.scope, query, clock.year.start, clock.today)
    views = BalanceViews(session, access.organization_id, clock)
    return listed(page, await views.of(page.items))


@router.get(f"{BALANCES}/{{employee_id}}", name="leave_get_balances")
async def get_balances(
    employee_id: uuid.UUID, session: DbSession, access: CanView, now: Now
) -> LeaveBalances:
    return await _balances(session, access.scope, employee_id, now)


@router.get(f"/me{BALANCES}", name="leave_get_own_balances")
async def get_own_balances(session: DbSession, member: Own, now: Now) -> LeaveBalances:
    """Every type they can ask for, with or without a balance. `404` for a member of the
    organization who is no employee there."""
    own = await own_record(session, member)
    return await _balances(session, own.scope, own.employee_id, now)


@router.get(LEDGER, name="leave_list_ledger_entries", openapi_extra=ledger_query.openapi_extra)
async def list_ledger_entries(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(ledger_query)]
) -> ListResponse[LeaveLedgerEntryRead]:
    """Every change of every balance of the employees in reach."""
    return await _entries(session, access.scope, query)


@router.get(
    f"/me{LEDGER}", name="leave_list_own_ledger_entries", openapi_extra=ledger_query.openapi_extra
)
async def list_own_ledger_entries(
    session: DbSession, member: Own, query: Annotated[ListQuery, Depends(ledger_query)]
) -> ListResponse[LeaveLedgerEntryRead]:
    return await _entries(session, (await own_record(session, member)).scope, query)


@router.post(
    "/leave-adjustments",
    name="leave_adjust_balance",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_idempotency_key)],
)
async def adjust_balance(
    payload: LeaveAdjustmentCreate, session: DbSession, access: CanAdjustBalances, now: Now
) -> LeaveLedgerEntryRead:
    """Gives or takes days by hand, with a reason the employee sees: another entry of the ledger,
    which another puts right. `403 leave.own_leave` for one's own."""
    entry = await adjust(session, access, payload, now)
    [read] = await LeaveViews(session, access.organization_id).entries([entry])
    return read
