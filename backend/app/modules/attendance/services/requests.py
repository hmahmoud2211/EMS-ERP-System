"""What corrections and overtime requests share (D-104): who may read one, and its way through the
approval engine.

Whoever raises one is the employee it is about, with no permission. It is read by them, by whoever
sees their attendance, and by whoever is asked to approve it, while they are.
"""

import uuid
from collections.abc import Mapping
from datetime import date, datetime, timedelta
from typing import Any, ClassVar
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import Member
from app.modules.approvals import interface as approvals
from app.modules.attendance.exceptions import AttendanceError, attendance_error
from app.modules.attendance.models import AttendanceRequest
from app.modules.attendance.models.requests import OPEN_STATUSES
from app.modules.attendance.permissions import VIEW
from app.modules.attendance.repositories.requests import RequestRepository
from app.modules.attendance.schemas.requests import AttendanceRequestCancel
from app.modules.attendance.services.attendance_settings import settings_of
from app.modules.attendance.services.record_keeping import lock_employee
from app.modules.employees.interface import own_employee_id
from app.modules.organizations.interface import Organization
from app.modules.settings.interface import allocate_number
from app.shared.registries import ModuleRegistry
from app.shared.services.approvables import ApprovalSubject, FactValue
from app.shared.services.numbering import DocumentType
from app.shared.services.records import found
from app.shared.services.scope import OrgScope
from app.shared.services.versioning import ensure_version


class RequestService[ModelT: AttendanceRequest]:
    model: ClassVar[type[Any]]
    entity_type: ClassVar[str]
    numbers: ClassVar[DocumentType]

    def __init__(
        self, session: AsyncSession, registry: ModuleRegistry, member: Member, now: datetime
    ) -> None:
        self.session = session
        self.registry = registry
        self.member = member
        self.organization_id = member.organization_id
        self.user_id = member.principal.user_id
        self.now = now
        self.records: RequestRepository[ModelT] = RequestRepository(
            session, self.model, member.organization_id
        )

    async def get(self, request_id: uuid.UUID) -> ModelT:
        request = found(await self.records.get(request_id))
        if not await self._may_read(request):
            raise AppError(ErrorCode.NOT_FOUND)
        return request

    async def cancel(self, request_id: uuid.UUID, payload: AttendanceRequestCancel) -> ModelT:
        """Once returned, or in review where its workflow allows it."""
        request = await self._to_change(request_id, payload.version)
        subject = await self._subject_again(request, {})
        await approvals.cancel(self.session, self.registry, subject, self.user_id, payload.comment)
        return await self._committed(request)

    async def _may_read(self, request: ModelT) -> bool:
        if request.employee_id == await own_employee_id(self.session, self.member):
            return True
        grant = await self.member.grant_for(VIEW)
        if grant is not None:
            scope = OrgScope(self.organization_id, grant.scope, grant.reach)
            if await self.records.reached(scope, request.id):
                return True
        return await approvals.reviews(
            self.session, self.organization_id, self.user_id, self.entity_type, request.id
        )

    async def _employee(self) -> uuid.UUID:
        """The caller's, with their lock."""
        employee_id = found(await own_employee_id(self.session, self.member))
        await lock_employee(self.session, employee_id)
        return employee_id

    async def _to_change(self, request_id: uuid.UUID, version: int) -> ModelT:
        """One's own, still to be decided, and at the version they read. Locked after its
        approval, the order an approver's decision takes too."""
        request = await self.get(request_id)
        await approvals.lock_approval(
            self.session, self.organization_id, self.entity_type, request_id
        )
        employee_id = await self._employee()
        request = found(await self.records.get(request_id, lock=True))
        if request.employee_id != employee_id:
            raise AppError(ErrorCode.PERMISSION_DENIED)
        ensure_version(request.version, version)
        if request.status not in OPEN_STATUSES:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        return request

    async def _check_day(self, employee_id: uuid.UUID, on: date, *, ahead: timedelta) -> None:
        """Not longer ago than the organization allows, and no other request open for it."""
        today = await self._today()
        settings = await settings_of(self.session, self.organization_id)
        earliest, latest = today - timedelta(days=settings.correction_days), today + ahead
        if not earliest <= on <= latest:
            bounds = {"min": earliest.isoformat(), "max": latest.isoformat()}
            detail = field_detail("work_date", FieldErrorCode.OUT_OF_RANGE, bounds)
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
        if await self.records.is_open(employee_id, on):
            raise attendance_error(AttendanceError.REQUEST_OPEN)

    async def _today(self) -> date:
        organization = await self.session.get_one(Organization, self.organization_id)
        return self.now.astimezone(ZoneInfo(organization.timezone)).date()

    async def _chosen(self, request_type_id: uuid.UUID | None) -> approvals.AvailableType:
        chosen = await approvals.chosen_type(
            self.session, self.registry, self.organization_id, self.entity_type, request_type_id
        )
        if chosen is None:
            raise attendance_error(AttendanceError.APPROVAL_UNAVAILABLE)
        return chosen

    async def _number(self) -> str:
        return await allocate_number(
            self.session, self.numbers, self.organization_id, await self._today()
        )

    async def _submit(
        self, request: ModelT, kind: approvals.AvailableType, facts: Mapping[str, FactValue]
    ) -> ModelT:
        subject = self._subject(request, self.user_id, kind.id, facts)
        await approvals.submit(self.session, self.registry, subject, kind.workflow_definition_id)
        return await self._committed(request)

    async def _resubmit(self, request: ModelT, facts: Mapping[str, FactValue]) -> ModelT:
        """Under the same workflow version, and for the same requester."""
        subject = await self._subject_again(request, facts)
        request.status = approvals.InstanceStatus.IN_REVIEW
        await self.session.flush()  # Before the engine, whose outcome may already move it on.
        await approvals.resubmit(self.session, self.registry, subject, self.user_id)
        return await self._committed(request)

    def _subject(
        self,
        request: ModelT,
        requester: uuid.UUID,
        request_type_id: uuid.UUID | None,
        facts: Mapping[str, FactValue],
    ) -> ApprovalSubject:
        return ApprovalSubject(
            entity_type=self.entity_type,
            entity_id=request.id,
            organization_id=self.organization_id,
            requester_user_id=requester,
            reference=getattr(request, "number", None) or "",
            facts=facts,
            request_type_id=request_type_id,
        )

    async def _subject_again(
        self, request: ModelT, facts: Mapping[str, FactValue]
    ) -> ApprovalSubject:
        state = found(
            await approvals.current_approval(
                self.session, self.organization_id, self.entity_type, request.id
            )
        )
        return self._subject(request, state.requester_user_id, state.request_type_id, facts)

    async def _committed(self, request: ModelT) -> ModelT:
        await self.session.commit()
        return found(await self.records.get(request.id))
