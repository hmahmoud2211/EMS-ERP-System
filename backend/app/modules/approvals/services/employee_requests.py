"""What an employee asks for themselves and somebody else decides (D-104, D-107), such as a
correction of their attendance, or leave: who may read it, and its way through the engine.

Whoever raises one is the employee it is about, with no permission. It is read by them, by whoever
sees the employee's records of that kind, and by whoever is asked to approve it, while they are.

A module subclasses `EmployeeRequestService` for each kind, whose model has the columns of
`EmployeeRequest` and the engine's statuses. Its hook calls `decided_request`
(`decided_requests.py`).
"""

import uuid
from collections.abc import Collection, Mapping
from datetime import date, datetime
from typing import Any, ClassVar, Final, Protocol
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import Member
from app.modules.approvals.enums import InstanceStatus
from app.modules.approvals.repositories.employee_requests import EmployeeRequestRepository
from app.modules.approvals.repositories.instances import InstanceRepository
from app.modules.approvals.services.available import AvailableType, chosen_type
from app.modules.approvals.services.submissions import Submissions
from app.modules.employees.interface import own_employee_id
from app.modules.organizations.interface import Organization
from app.modules.settings.interface import allocate_number
from app.shared.registries import ModuleRegistry
from app.shared.services.approvables import ApprovalSubject, FactValue
from app.shared.services.numbering import DocumentType
from app.shared.services.records import found
from app.shared.services.scope import OrgScope
from app.shared.services.versioning import ensure_version

# Still to be decided, or waiting for the employee to answer.
OPEN_STATUSES: Final = (InstanceStatus.IN_REVIEW, InstanceStatus.RETURNED)


class EmployeeRequest(Protocol):
    id: Any
    organization_id: Any
    employee_id: Any
    status: Any
    decided_at: Any
    version: Any


class EmployeeRequestService[ModelT: EmployeeRequest]:
    model: ClassVar[type[Any]]
    entity_type: ClassVar[str]
    numbers: ClassVar[DocumentType]
    # Shows the requests of the employees its scope reaches.
    view_permission: ClassVar[str]
    # No request type raises such a record, or the approvals module is off.
    unavailable: ClassVar[AppError]

    def __init__(
        self, session: AsyncSession, registry: ModuleRegistry, member: Member, now: datetime
    ) -> None:
        self.session = session
        self.registry = registry
        self.member = member
        self.organization_id = member.organization_id
        self.user_id = member.principal.user_id
        self.now = now
        self.submissions = Submissions(session, registry)
        self.instances = InstanceRepository(session, member.organization_id)
        self.records: EmployeeRequestRepository[ModelT] = EmployeeRequestRepository(
            session, self.model, member.organization_id
        )

    @staticmethod
    async def lock(session: AsyncSession, employee_id: uuid.UUID) -> None:
        """Keeps everything else that changes the employee's records of the kind waiting."""
        raise NotImplementedError

    async def get(self, request_id: uuid.UUID) -> ModelT:
        request = found(await self.records.get(request_id))
        if not await self._may_read(request):
            raise AppError(ErrorCode.NOT_FOUND)
        return request

    async def _may_read(self, request: ModelT) -> bool:
        if request.employee_id == await own_employee_id(self.session, self.member):
            return True
        if await self._reaches(self.view_permission, request):
            return True
        return await self.instances.reviews(self.user_id, self.entity_type, request.id, self.now)

    async def _reaches(self, permission: str, request: ModelT) -> bool:
        grant = await self.member.grant_for(permission)
        if grant is None:
            return False
        scope = OrgScope(self.organization_id, grant.scope, grant.reach)
        return await self.records.reached(scope, request.id)

    async def _employee(self) -> uuid.UUID:
        """The caller's, with their lock."""
        employee_id = found(await own_employee_id(self.session, self.member))
        await self.lock(self.session, employee_id)
        return employee_id

    async def _to_change(
        self, request_id: uuid.UUID, version: int, statuses: Collection[str] = OPEN_STATUSES
    ) -> ModelT:
        """One's own, in one of the statuses, and at the version they read. Locked after its
        approval, the order an approver's decision takes too."""
        request = await self.get(request_id)
        await self.instances.open_for(self.entity_type, request_id, lock=True)
        employee_id = await self._employee()
        request = found(await self.records.get(request_id, lock=True))
        if request.employee_id != employee_id:
            raise AppError(ErrorCode.PERMISSION_DENIED)
        ensure_version(request.version, version)
        if request.status not in statuses:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        return request

    async def _today(self) -> date:
        organization = await self.session.get_one(Organization, self.organization_id)
        return self.now.astimezone(ZoneInfo(organization.timezone)).date()

    async def _chosen(self, request_type_id: uuid.UUID | None) -> AvailableType:
        chosen = await chosen_type(
            self.session, self.registry, self.organization_id, self.entity_type, request_type_id
        )
        if chosen is None:
            raise self.unavailable
        return chosen

    async def _number(self) -> str:
        return await allocate_number(
            self.session, self.numbers, self.organization_id, await self._today()
        )

    async def _submit(
        self, request: ModelT, kind: AvailableType, facts: Mapping[str, FactValue]
    ) -> ModelT:
        subject = self._subject(request, self.user_id, kind.id, facts)
        await self.submissions.submit(subject, kind.workflow_definition_id)
        return await self._committed(request)

    async def _resubmit(self, request: ModelT, facts: Mapping[str, FactValue]) -> ModelT:
        """Under the same workflow version, and for the same requester."""
        instance = found(await self.instances.latest_for(self.entity_type, request.id))
        subject = self._subject(
            request, instance.requester_user_id, instance.request_type_id, facts
        )
        request.status = InstanceStatus.IN_REVIEW
        await self.session.flush()  # Before the engine, whose outcome may already move it on.
        await self.submissions.resubmit(subject, self.user_id)
        return await self._committed(request)

    async def _cancel(self, request: ModelT, comment: str | None) -> ModelT:
        """Once returned, or in review where its workflow allows it."""
        await self.submissions.cancel(
            self.entity_type, request.id, self.organization_id, self.user_id, comment
        )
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

    async def _committed(self, request: ModelT) -> ModelT:
        request_id = request.id
        await self.session.commit()
        return found(await self.records.get(request_id))
