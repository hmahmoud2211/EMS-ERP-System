"""The files of the HR record (D-092, D-101): an employee's photo, and the papers of their
contracts, qualifications, and certificates.

A file is as open as the record it belongs to. The photo is the directory's, the papers of a
contract need `employees.contracts.view`, and those of a qualification or a certificate
`employees.view`. Everyone may open their own.
"""

import uuid
from collections.abc import Collection
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import Member
from app.modules.employees.enums import EmployeeStatus
from app.modules.employees.models import (
    Certification,
    Employee,
    EmploymentContract,
    Qualification,
)
from app.modules.employees.models.papers import PapersMixin
from app.modules.employees.permissions import CONTRACTS_VIEW, DIRECTORY_VIEW, MODULE_ID, VIEW
from app.modules.employees.repositories.employees import EmployeeRepository
from app.modules.employees.services.own import own_employee_id
from app.shared.repositories.records import RecordRepository
from app.shared.services.files.attachments import FileOwner, attach, release
from app.shared.services.files.kinds import IMAGES, PDF, FilePurpose
from app.shared.services.files.registry import MayRead
from app.shared.services.scope import OrgScope

PHOTO: Final = FilePurpose(f"{MODULE_ID}.photo", IMAGES)
PAPER: Final = FilePurpose(f"{MODULE_ID}.paper", (*IMAGES, PDF))


def file_owner(record: Any) -> FileOwner:
    """Of a saved record, or of one about to be: it has its id and its organization."""
    return FileOwner(record.organization_id, type(record).__audit__.entity_type, record.id)


async def take_files(
    session: AsyncSession,
    record: Any,
    field: str,
    file_ids: Collection[uuid.UUID],
    *,
    purpose: FilePurpose,
    uploaded_by: uuid.UUID,
) -> None:
    """Makes these the record's files, and gives up its others. `422` for one that isn't the
    caller's own inspected upload for this, or is another record's."""
    owner = file_owner(record)
    given = await attach(session, owner, file_ids, uploaded_by=uploaded_by, purpose=purpose.code)
    if not given.issuperset(file_ids):
        detail = field_detail(field, FieldErrorCode.INVALID_REFERENCE)
        raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
    await release(session, owner, keep=file_ids)


async def delete_with_papers(session: AsyncSession, record: Any) -> None:
    """In the caller's transaction. Nobody can read its papers any more."""
    if isinstance(record, PapersMixin):
        await release(session, file_owner(record))
    await session.delete(record)


async def _reaches(
    session: AsyncSession, member: Member, permission: str, employee_id: uuid.UUID, *condition: Any
) -> bool:
    grant = await member.grant_for(permission)
    if grant is None:
        return False
    scope = OrgScope(member.organization_id, grant.scope, grant.reach)
    return await EmployeeRepository(session, scope).reaches(employee_id, *condition)


async def may_see_photo(session: AsyncSession, member: Member, employee_id: uuid.UUID) -> bool:
    """Whoever sees the person in the directory, which lists active employees, or their record."""
    if await own_employee_id(session, member) == employee_id:
        return True
    active = Employee.status == EmployeeStatus.ACTIVE
    return await _reaches(session, member, DIRECTORY_VIEW, employee_id, active) or await _reaches(
        session, member, VIEW, employee_id
    )


def _papers_of(model: Any, permission: str) -> MayRead:
    async def may_read(session: AsyncSession, member: Member, record_id: uuid.UUID) -> bool:
        records: RecordRepository[Any] = RecordRepository(session, model, member.organization_id)
        record = await records.get(record_id)
        if record is None:
            return False
        if await own_employee_id(session, member) == record.employee_id:
            return True
        return await _reaches(session, member, permission, record.employee_id)

    return may_read


# entity type -> who may read its files.
FILE_OWNERS: Final[dict[str, MayRead]] = {
    Employee.__audit__.entity_type: may_see_photo,
    EmploymentContract.__audit__.entity_type: _papers_of(EmploymentContract, CONTRACTS_VIEW),
    Qualification.__audit__.entity_type: _papers_of(Qualification, VIEW),
    Certification.__audit__.entity_type: _papers_of(Certification, VIEW),
}
