"""The papers of a leave (D-092, D-107): a medical certificate, for one. They are as confidential as
what it is for: the employee opens them, whoever is asked to approve the leave while they are, and
whoever may see leave documents of the employee."""

import uuid
from collections.abc import Sequence
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller, Member
from app.modules.approvals.interface import reviews
from app.modules.employees.interface import own_employee_id
from app.modules.leave.models import LEAVE_REQUEST, LeaveRequest
from app.modules.leave.permissions import DOCUMENTS_VIEW, MODULE_ID
from app.modules.leave.repositories.requests import LeaveRequestRepository
from app.shared.services.files.kinds import IMAGES, PDF, FilePurpose
from app.shared.services.files.papers import take_files
from app.shared.services.files.registry import MayRead
from app.shared.services.scope import OrgScope

LEAVE_DOCUMENT: Final = FilePurpose(f"{MODULE_ID}.document", (*IMAGES, PDF))


async def set_documents(
    session: AsyncSession,
    request: LeaveRequest,
    file_ids: Sequence[uuid.UUID],
    uploaded_by: uuid.UUID,
) -> None:
    await take_files(
        session, request, "file_ids", file_ids, purpose=LEAVE_DOCUMENT, uploaded_by=uploaded_by
    )
    request.file_ids = list(file_ids)


async def may_see_confidential(
    session: AsyncSession, member: Caller, request: LeaveRequest
) -> bool:
    if await own_employee_id(session, member) == request.employee_id:
        return True
    grant = await member.grant_for(DOCUMENTS_VIEW)
    if grant is not None:
        scope = OrgScope(member.organization_id, grant.scope, grant.reach)
        requests = LeaveRequestRepository(session, member.organization_id)
        if await requests.reached(scope, request.id):
            return True
    user_id = member.principal.user_id
    return await reviews(session, member.organization_id, user_id, LEAVE_REQUEST, request.id)


async def may_read(session: AsyncSession, member: Member, record_id: uuid.UUID) -> bool:
    request = await LeaveRequestRepository(session, member.organization_id).get(record_id)
    return request is not None and await may_see_confidential(session, member, request)


# entity type -> who may read its files.
FILE_OWNERS: Final[dict[str, MayRead]] = {LEAVE_REQUEST: may_read}
