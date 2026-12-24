"""How suppliers did, as the people who bought from them judge it (D-166)."""

import uuid
from datetime import UTC, datetime, timedelta

from app.core.exceptions import FieldErrorCode
from app.modules.procurement.models import SupplierEvaluation
from app.modules.procurement.schemas.evaluations import SupplierEvaluationCreate
from app.modules.procurement.services.desk import SupplierDesk, invalid
from app.shared.repositories.records import RecordRepository
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import found


class EvaluationService:
    def __init__(self, desk: SupplierDesk) -> None:
        self.desk = desk
        self.session = desk.session
        self.evaluations = RecordRepository(desk.session, SupplierEvaluation, desk.organization_id)

    async def of(self, supplier_id: uuid.UUID, query: ListQuery) -> Page[SupplierEvaluation]:
        await self.desk.to_read(supplier_id)
        of_supplier = SupplierEvaluation.supplier_id == supplier_id
        return await paginate(self.session, self.evaluations.scoped(of_supplier), query)

    async def create(
        self, supplier_id: uuid.UUID, payload: SupplierEvaluationCreate
    ) -> SupplierEvaluation:
        await self.desk.to_change(supplier_id)
        # Today, wherever the caller is.
        if payload.evaluated_on > (datetime.now(UTC) + timedelta(days=1)).date():
            raise invalid("evaluated_on", FieldErrorCode.OUT_OF_RANGE)
        evaluation = SupplierEvaluation(
            id=uuid.uuid7(),
            organization_id=self.desk.organization_id,
            supplier_id=supplier_id,
            **payload.model_dump(),
        )
        self.session.add(evaluation)
        await self.session.commit()
        return found(await self.evaluations.get(evaluation.id))

    async def delete(self, supplier_id: uuid.UUID, evaluation_id: uuid.UUID) -> None:
        """One entered by mistake."""
        await self.desk.to_change(supplier_id)
        of_supplier = SupplierEvaluation.supplier_id == supplier_id
        mine = SupplierEvaluation.id == evaluation_id
        await self.session.delete(found(await self.evaluations.one(mine, of_supplier)))
        await self.session.commit()
