"""Opportunities and the pipeline: `/opportunities` (D-122). The scope of the caller's permission
says whose."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.modules.crm.repositories.pipeline import sums_by_stage
from app.modules.crm.repositories.specs import OPPORTUNITY_SPEC
from app.modules.crm.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CreateDesk,
    DeleteDesk,
    UpdateDesk,
    ViewDesk,
)
from app.modules.crm.schemas.opportunities import (
    OpportunityCreate,
    OpportunityListItem,
    OpportunityMove,
    OpportunityRead,
    OpportunityUpdate,
    PipelineSummary,
    StageChangeList,
)
from app.modules.crm.services.opportunities import OpportunityService
from app.modules.crm.services.pipeline_views import OpportunityViews, pipeline_summary
from app.modules.crm.services.stages import pipeline
from app.shared.http import set_location
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/opportunities", tags=TAGS)
list_query = ListQueryDependency(OPPORTUNITY_SPEC)
ITEM = "/{opportunity_id}"


@router.get("", name="crm_list_opportunities", openapi_extra=list_query.openapi_extra)
async def list_opportunities(
    desk: ViewDesk, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[OpportunityListItem]:
    page = await desk.opportunities.page(query)
    return listed(page, await OpportunityViews(desk).list_items(page.items))


@router.get("/summary", name="crm_summarize_pipeline", openapi_extra=list_query.openapi_extra)
async def summarize(
    desk: ViewDesk, query: Annotated[ListQuery, Depends(list_query)]
) -> PipelineSummary:
    """How many opportunities are in each stage, and what they are worth: over all that the list
    would show with the same filters and search. Sorting and paging make no difference."""
    opportunities = desk.opportunities
    visible = opportunities.repository.scoped(await opportunities.visible())
    sums = await sums_by_stage(desk.session, visible, query)
    return pipeline_summary(await pipeline(desk.session, desk.organization_id), sums)


@router.post("", name="crm_create_opportunity", status_code=status.HTTP_201_CREATED)
async def create_opportunity(
    payload: OpportunityCreate, desk: CreateDesk, request: Request, response: Response
) -> OpportunityRead:
    opportunity = await OpportunityService(desk).create(payload)
    set_location(request, response, "crm_get_opportunity", opportunity_id=opportunity.id)
    return await OpportunityViews(desk).read(opportunity)


@router.get(ITEM, name="crm_get_opportunity")
async def get_opportunity(opportunity_id: uuid.UUID, desk: ViewDesk) -> OpportunityRead:
    return await OpportunityViews(desk).read(await desk.opportunities.to_read(opportunity_id))


@router.patch(ITEM, name="crm_update_opportunity", responses=CONFLICT_RESPONSES)
async def update_opportunity(
    opportunity_id: uuid.UUID, payload: OpportunityUpdate, desk: UpdateDesk
) -> OpportunityRead:
    opportunity = await OpportunityService(desk).update(opportunity_id, payload)
    return await OpportunityViews(desk).read(opportunity)


@router.delete(
    ITEM,
    name="crm_delete_opportunity",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_opportunity(opportunity_id: uuid.UUID, desk: DeleteDesk) -> None:
    """One entered by mistake. `409 record_in_use` once an activity names it: lose it then."""
    await OpportunityService(desk).delete(opportunity_id)


@router.post(f"{ITEM}/actions/move", name="crm_move_opportunity", responses=CONFLICT_RESPONSES)
async def move_opportunity(
    opportunity_id: uuid.UUID, payload: OpportunityMove, desk: UpdateDesk
) -> OpportunityRead:
    """To any other stage in use. It takes the stage's probability, and losing it needs a
    reason."""
    opportunity = await OpportunityService(desk).move(opportunity_id, payload)
    return await OpportunityViews(desk).read(opportunity)


@router.get(f"{ITEM}/stage-changes", name="crm_list_opportunity_stage_changes")
async def list_stage_changes(opportunity_id: uuid.UUID, desk: ViewDesk) -> StageChangeList:
    """Its way through the pipeline, the last step first."""
    steps = await OpportunityService(desk).history(opportunity_id)
    return StageChangeList(items=await OpportunityViews(desk).steps(steps))
