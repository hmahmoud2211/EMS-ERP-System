"""The rules of each leave type: `/api/v1/leave-policies` (D-107)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.leave.models import LeavePolicy
from app.modules.leave.repositories.specs import POLICY_SPEC
from app.modules.leave.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManagePolicies,
    CanView,
    Now,
)
from app.modules.leave.schemas.policies import (
    LeavePolicyCreate,
    LeavePolicyRead,
    LeavePolicyUpdate,
)
from app.modules.leave.services.policies import LeavePolicyService
from app.modules.leave.services.views import LeaveViews
from app.shared.http import set_location
from app.shared.repositories.records import RecordRepository
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency
from app.shared.services.records import found

router = APIRouter(prefix="/leave-policies", tags=TAGS)
list_query = ListQueryDependency(POLICY_SPEC)
ITEM = "/{leave_policy_id}"


def _service(session: DbSession, access: CanManagePolicies, now: Now) -> LeavePolicyService:
    return LeavePolicyService(session, access, now)


Service = Annotated[LeavePolicyService, Depends(_service)]


async def _read(session: DbSession, policy: LeavePolicy) -> LeavePolicyRead:
    [read] = await LeaveViews(session, policy.organization_id).policies([policy])
    return read


@router.get("", name="leave_list_policies", openapi_extra=list_query.openapi_extra)
async def list_policies(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[LeavePolicyRead]:
    """The latest first. A branch's own comes before the organization's."""
    page = await RecordRepository(session, LeavePolicy, access.organization_id).page(query)
    return listed(page, await LeaveViews(session, access.organization_id).policies(page.items))


@router.get(ITEM, name="leave_get_policy")
async def get_policy(
    leave_policy_id: uuid.UUID, session: DbSession, access: CanView
) -> LeavePolicyRead:
    policies = RecordRepository(session, LeavePolicy, access.organization_id)
    return await _read(session, found(await policies.get(leave_policy_id)))


@router.post(
    "",
    name="leave_create_policy",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_policy(
    payload: LeavePolicyCreate,
    session: DbSession,
    service: Service,
    request: Request,
    response: Response,
) -> LeavePolicyRead:
    """From the current leave year on. One that was in force for good ends the day before, and the
    balances follow within a moment. `409 leave.policy_overlap` if another has those days."""
    policy = await service.create(payload)
    set_location(request, response, "leave_get_policy", leave_policy_id=policy.id)
    return await _read(session, policy)


@router.patch(ITEM, name="leave_update_policy", responses=CONFLICT_RESPONSES)
async def update_policy(
    leave_policy_id: uuid.UUID, payload: LeavePolicyUpdate, session: DbSession, service: Service
) -> LeavePolicyRead:
    """What it gave this year changes with it. One from an earlier leave year can only be given a
    last day: `409 leave.policy_in_use`."""
    return await _read(session, await service.update(leave_policy_id, payload))


@router.delete(
    ITEM,
    name="leave_delete_policy",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_policy(leave_policy_id: uuid.UUID, service: Service) -> None:
    """What it gave this year is taken back. One from an earlier leave year stays."""
    await service.delete(leave_policy_id)
