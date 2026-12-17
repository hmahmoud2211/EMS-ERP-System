"""The stages of the pipeline (D-034, D-122): whoever sets up the CRM names them, orders them, and
takes them out of use. Each is open, won, or lost for good, and one of each stays in use.
"""

import uuid
from collections.abc import Sequence
from decimal import Decimal
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.crm.enums import StageOutcome
from app.modules.crm.exceptions import CrmError, crm_error
from app.modules.crm.models import Opportunity, PipelineStage
from app.modules.crm.schemas.catalogs import StageCreate, StageOrder, StageUpdate
from app.modules.crm.services.catalogs import NAMES, unique_names
from app.modules.crm.services.references import invalid
from app.shared.repositories.records import RecordRepository
from app.shared.services.integrity import guarded_write
from app.shared.services.locks import lock_for_transaction
from app.shared.services.records import (
    apply,
    ensure_named,
    found,
    merged,
    organization_wide_scope,
)
from app.shared.services.versioning import ensure_version

MAX_STAGES: Final = 30
_CERTAIN: Final = {StageOutcome.WON: Decimal(100), StageOutcome.LOST: Decimal(0)}
_SEQUENCE: Final = tuple(StageOutcome)


async def pipeline(session: AsyncSession, organization_id: uuid.UUID) -> Sequence[PipelineStage]:
    """Every stage in its order, also those out of use."""
    stages = RecordRepository(session, PipelineStage, organization_id)
    return await stages.all(order_by=(PipelineStage.position, PipelineStage.id))


async def stage_in_use(
    session: AsyncSession, organization_id: uuid.UUID, stage_id: uuid.UUID
) -> PipelineStage:
    """A stage that something moves into: it stays in use until the transaction ends."""
    stages = RecordRepository(session, PipelineStage, organization_id)
    stage = (await stages.among([stage_id], share=True)).get(stage_id)
    if stage is None:
        raise invalid("stage_id")
    if not stage.active:
        raise invalid("stage_id", FieldErrorCode.INACTIVE_REFERENCE)
    return stage


async def opening_stage(
    session: AsyncSession, organization_id: uuid.UUID, stage_id: uuid.UUID | None
) -> PipelineStage:
    """Where an opportunity starts: the stage chosen, or the first of the pipeline."""
    if stage_id is None:
        stages = await pipeline(session, organization_id)
        opening = (s.id for s in stages if s.active and s.outcome == StageOutcome.OPEN)
        stage_id = next(opening, None)
    if stage_id is None:
        raise invalid("stage_id", FieldErrorCode.REQUIRED)
    stage = await stage_in_use(session, organization_id, stage_id)
    if stage.outcome != StageOutcome.OPEN:
        raise invalid("stage_id", FieldErrorCode.INVALID_CHOICE)
    return stage


class StageService:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.organization_id = organization_wide_scope(access).organization_id
        self.stages = RecordRepository(session, PipelineStage, self.organization_id)

    async def create(self, payload: StageCreate) -> PipelineStage:
        values = payload.model_dump()
        ensure_named(values, *NAMES)
        values["probability"] = self._probability(payload.outcome, payload.probability)
        stages = list(await self._locked())
        if len(stages) >= MAX_STAGES:
            raise crm_error(CrmError.LIST_FULL)
        stage = PipelineStage(
            id=uuid.uuid7(), organization_id=self.organization_id, position=0, **values
        )
        async with guarded_write(self.session, unique_names(PipelineStage)):
            self.session.add(stage)
        # After the others that lead as far as it does.
        order = _SEQUENCE.index(payload.outcome)
        before = sum(1 for each in stages if _SEQUENCE.index(StageOutcome(each.outcome)) <= order)
        stages.insert(before, stage)
        return await self._placed(stages, stage.id)

    async def update(self, stage_id: uuid.UUID, payload: StageUpdate) -> PipelineStage:
        stages = await self._locked()
        stage = found(next((each for each in stages if each.id == stage_id), None))
        ensure_version(stage.version, payload.version)
        changes = payload.changes()
        ensure_named(merged(stage, changes, *NAMES), *NAMES)
        if "probability" in changes:
            self._probability(StageOutcome(stage.outcome), changes["probability"])
        if stage.active and not changes.get("active", True):
            await self._check_idle(stage, stages)
        async with guarded_write(self.session, unique_names(PipelineStage)):
            apply(stage, changes)
        await self.session.commit()
        return found(await self.stages.get(stage_id))

    async def reorder(self, payload: StageOrder) -> Sequence[PipelineStage]:
        stages = {stage.id: stage for stage in await self._locked()}
        if sorted(stages) != sorted(payload.stage_ids):
            raise invalid("stage_ids")
        await self._place([stages[stage_id] for stage_id in payload.stage_ids])
        await self.session.commit()
        return await pipeline(self.session, self.organization_id)

    async def _locked(self) -> Sequence[PipelineStage]:
        """Changes to one pipeline wait for each other. Its rows are locked too, so nothing moves
        into a stage that is going out of use."""
        await lock_for_transaction(self.session, "crm.pipeline", self.organization_id)
        statement = (
            self.stages.scoped()
            .order_by(PipelineStage.position, PipelineStage.id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return (await self.session.execute(statement)).scalars().all()

    async def _placed(self, stages: list[PipelineStage], stage_id: uuid.UUID) -> PipelineStage:
        await self._place(stages)
        await self.session.commit()
        return found(await self.stages.get(stage_id))

    async def _place(self, stages: Sequence[PipelineStage]) -> None:
        for position, stage in enumerate(stages, start=1):
            stage.position = position
        await self.session.flush()

    def _probability(self, outcome: StageOutcome, given: Decimal | None) -> Decimal:
        """What is won is certain, and so is what is lost."""
        certain = _CERTAIN.get(outcome)
        if certain is None:
            if given is None:
                raise invalid("probability", FieldErrorCode.REQUIRED)
            return given
        if given is not None and given != certain:
            raise invalid("probability", FieldErrorCode.OUT_OF_RANGE)
        return certain

    async def _check_idle(self, stage: PipelineStage, stages: Sequence[PipelineStage]) -> None:
        others = [s for s in stages if s.active and s.outcome == stage.outcome and s is not stage]
        if not others:
            raise crm_error(CrmError.STAGE_REQUIRED)
        opportunities = RecordRepository(self.session, Opportunity, self.organization_id)
        if stage.outcome == StageOutcome.OPEN and await opportunities.any(
            Opportunity.stage_id == stage.id
        ):
            raise crm_error(CrmError.STAGE_OCCUPIED)
