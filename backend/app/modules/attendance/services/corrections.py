"""Corrections that employees ask for (D-104). Once approved, the day has the stays they ask for."""

import uuid
from collections.abc import Sequence
from datetime import timedelta
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.interface import InstanceStatus
from app.modules.attendance.enums import CorrectionOrigin
from app.modules.attendance.models import CORRECTION, AttendanceCorrection, CorrectionStay
from app.modules.attendance.repositories.requests import CorrectionStays
from app.modules.attendance.schemas.requests import (
    AttendanceCorrectionCreate,
    AttendanceCorrectionResubmit,
    AttendanceEntryCreate,
    CorrectedStay,
)
from app.modules.attendance.services.corrected_days import CorrectedDay
from app.modules.attendance.services.numbers import CORRECTION_NUMBERS
from app.modules.attendance.services.requests import RequestService
from app.shared.services.approvables import FactValue


class CorrectionService(RequestService[AttendanceCorrection]):
    model = AttendanceCorrection
    entity_type = CORRECTION
    numbers = CORRECTION_NUMBERS

    async def create(self, payload: AttendanceCorrectionCreate) -> AttendanceCorrection:
        employee_id = await self._employee()
        await self._check_day(employee_id, payload.work_date, ahead=timedelta(0))
        day = await CorrectedDay.of(
            self.session, self.organization_id, employee_id, payload.work_date, self.now
        )
        await day.check_over()
        await day.check(payload.stays)
        await day.check_free(payload.stays)
        kind = await self._chosen(payload.request_type_id)
        correction = new_correction(
            self.organization_id, employee_id, payload, CorrectionOrigin.REQUEST
        )
        correction.number = await self._number()
        await add_correction(self.session, correction, payload.stays)
        return await self._submit(correction, kind, await self._facts(correction))

    async def resubmit(
        self, correction_id: uuid.UUID, payload: AttendanceCorrectionResubmit
    ) -> AttendanceCorrection:
        """A returned one, with what it asks for now. Its day stays the same."""
        correction = await self._to_change(correction_id, payload.version)
        day = await CorrectedDay.of(
            self.session,
            self.organization_id,
            correction.employee_id,
            correction.work_date,
            self.now,
        )
        await day.check(payload.stays)
        await day.check_free(payload.stays)
        correction.reason = payload.reason
        asked = await CorrectionStays(self.session, self.organization_id).of([correction.id])
        for stay in asked[correction.id]:
            await self.session.delete(stay)
        await add_correction(self.session, correction, payload.stays)
        return await self._resubmit(correction, await self._facts(correction))

    async def _facts(self, correction: AttendanceCorrection) -> dict[str, FactValue]:
        """How long ago the day was, for a workflow that routes late requests further."""
        return {"days_ago": Decimal((await self._today() - correction.work_date).days)}


def new_correction(
    organization_id: uuid.UUID,
    employee_id: uuid.UUID,
    payload: AttendanceCorrectionCreate | AttendanceEntryCreate,
    origin: CorrectionOrigin,
) -> AttendanceCorrection:
    return AttendanceCorrection(
        id=uuid.uuid7(),
        organization_id=organization_id,
        employee_id=employee_id,
        work_date=payload.work_date,
        reason=payload.reason,
        origin=origin,
        status=InstanceStatus.IN_REVIEW,
    )


async def add_correction(
    session: AsyncSession, correction: AttendanceCorrection, stays: Sequence[CorrectedStay]
) -> None:
    session.add(correction)
    await session.flush()
    session.add_all(
        CorrectionStay(
            organization_id=correction.organization_id,
            correction_id=correction.id,
            position=position,
            **stay.model_dump(),
        )
        for position, stay in enumerate(stays, start=1)
    )
    await session.flush()
