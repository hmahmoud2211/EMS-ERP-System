"""A tender's deadlines: `/tenders/{id}/deadlines`, and every tender's: `/tender-deadlines`
(D-129). Each change moves the tender's version on."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.modules.tenders.repositories.specs import DEADLINE_SPEC
from app.modules.tenders.routers.common import CONFLICT_RESPONSES, ITEM, TAGS, UpdateDesk, ViewDesk
from app.modules.tenders.schemas.deadlines import (
    DeadlineCreate,
    DeadlineRead,
    DeadlineUpdate,
    UpcomingDeadline,
)
from app.modules.tenders.services.deadlines import DeadlineService
from app.modules.tenders.services.views import TenderViews
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(tags=TAGS)
list_query = ListQueryDependency(DEADLINE_SPEC)
DEADLINE = f"{ITEM}/deadlines/{{deadline_id}}"


@router.get(
    "/tender-deadlines", name="tenders_list_deadlines", openapi_extra=list_query.openapi_extra
)
async def list_deadlines(
    desk: ViewDesk,
    query: Annotated[ListQuery, Depends(list_query)],
) -> ListResponse[UpcomingDeadline]:
    """Of the tenders the caller sees, the soonest first: `due_at__gte` for those to
    come."""
    page = await DeadlineService(desk).page(query)
    return listed(page, await TenderViews(desk).upcoming(page.items))


@router.post(
    f"{ITEM}/deadlines",
    name="tenders_create_deadline",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_deadline(
    tender_id: uuid.UUID, payload: DeadlineCreate, desk: UpdateDesk
) -> DeadlineRead:
    """While the tender is pending: open, or handed in."""
    return DeadlineRead.model_validate(await DeadlineService(desk).create(tender_id, payload))


@router.patch(DEADLINE, name="tenders_update_deadline", responses=CONFLICT_RESPONSES)
async def update_deadline(
    tender_id: uuid.UUID, deadline_id: uuid.UUID, payload: DeadlineUpdate, desk: UpdateDesk
) -> DeadlineRead:
    """The submission deadline moves the tender's, while it is open."""
    deadline = await DeadlineService(desk).update(tender_id, deadline_id, payload)
    return DeadlineRead.model_validate(deadline)


@router.delete(
    DEADLINE,
    name="tenders_delete_deadline",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_deadline(tender_id: uuid.UUID, deadline_id: uuid.UUID, desk: UpdateDesk) -> None:
    """Any but the submission deadline (`409 tenders.deadline_required`)."""
    await DeadlineService(desk).delete(tender_id, deadline_id)
