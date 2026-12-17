"""The stages of the pipeline: `/pipeline-stages` (D-034, D-122)."""

import uuid

from fastapi import APIRouter, status

from app.core.database import DbSession
from app.modules.crm.routers.common import CONFLICT_RESPONSES, TAGS, CanManagePipeline, CanView
from app.modules.crm.schemas.catalogs import (
    StageCreate,
    StageList,
    StageOrder,
    StageRead,
    StageUpdate,
)
from app.modules.crm.services.stages import StageService, pipeline

router = APIRouter(prefix="/pipeline-stages", tags=TAGS)


@router.get("", name="crm_list_pipeline_stages")
async def list_stages(session: DbSession, access: CanView) -> StageList:
    """All of them in their order, also those out of use."""
    stages = await pipeline(session, access.organization_id)
    return StageList(items=[StageRead.model_validate(stage) for stage in stages])


@router.post(
    "",
    name="crm_create_pipeline_stage",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_stage(
    payload: StageCreate, session: DbSession, access: CanManagePipeline
) -> StageRead:
    return StageRead.model_validate(await StageService(session, access).create(payload))


@router.post("/actions/reorder", name="crm_reorder_pipeline_stages")
async def reorder_stages(
    payload: StageOrder, session: DbSession, access: CanManagePipeline
) -> StageList:
    """Names every stage once, in the new order."""
    stages = await StageService(session, access).reorder(payload)
    return StageList(items=[StageRead.model_validate(stage) for stage in stages])


@router.patch("/{stage_id}", name="crm_update_pipeline_stage", responses=CONFLICT_RESPONSES)
async def update_stage(
    stage_id: uuid.UUID, payload: StageUpdate, session: DbSession, access: CanManagePipeline
) -> StageRead:
    """`409 crm.stage_occupied` while open opportunities are in a stage going out of use, and
    `409 crm.stage_required` for the last one of its outcome. A new probability counts from now
    on: opportunities keep theirs."""
    return StageRead.model_validate(await StageService(session, access).update(stage_id, payload))
