"""The files of a generic request (D-092): what its `file` fields hold.

A requester uploads them for `approvals.attachment`, through `/files`, and gives their ids as the
field's value. Saving the request makes them its files, and gives up those it no longer names,
which the cleanup job then deletes.

Who may download them is who may open the request: its requester, whoever has a task of its
approval, and whoever oversees the requester's approvals.
"""

import uuid
from collections.abc import Collection, Mapping
from datetime import UTC, datetime
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import Member
from app.modules.approvals import permissions
from app.modules.approvals.models import GENERIC_REQUEST, GenericRequest
from app.modules.approvals.repositories.instances import InstanceRepository
from app.modules.approvals.repositories.requests import RequestRepository
from app.modules.approvals.services.oversight import overseen
from app.shared.registries import ModuleRegistry
from app.shared.services.files.attachments import FileOwner, attach, release
from app.shared.services.files.kinds import ATTACHMENTS, FilePurpose
from app.shared.services.scope import OrgScope

ATTACHMENT: Final = FilePurpose(f"{permissions.MODULE_ID}.attachment", ATTACHMENTS)


def file_owner(record: GenericRequest) -> FileOwner:
    return FileOwner(record.organization_id, GENERIC_REQUEST, record.id)


async def take_files(
    session: AsyncSession, record: GenericRequest, files: Mapping[str, Collection[uuid.UUID]]
) -> None:
    """Makes the files of each field the request's, and gives up the others. `422` for a field
    with one that isn't the requester's own inspected upload, or is another record's."""
    wanted = {file_id for file_ids in files.values() for file_id in file_ids}
    given = await attach(
        session,
        file_owner(record),
        wanted,
        uploaded_by=record.requester_user_id,
        purpose=ATTACHMENT.code,
    )
    details = [
        field_detail(f"values.{key}", FieldErrorCode.INVALID_REFERENCE)
        for key, file_ids in files.items()
        if not given.issuperset(file_ids)
    ]
    if details:
        raise AppError(ErrorCode.VALIDATION_ERROR, details=details)
    await release(session, file_owner(record), keep=wanted)


class RequestReader:
    """The generic request's `MayRead`."""

    def __init__(self, registry: ModuleRegistry) -> None:
        self.registry = registry

    async def __call__(self, session: AsyncSession, member: Member, request_id: uuid.UUID) -> bool:
        organization_id, user_id = member.organization_id, member.principal.user_id
        record = await RequestRepository(session, organization_id).generic_request(request_id)
        if record is None:
            return False
        if record.requester_user_id == user_id:
            return True
        instances = InstanceRepository(session, organization_id)
        if await member.grant_for(permissions.TASKS_ACT) is not None and await instances.has_task(
            user_id, GENERIC_REQUEST, request_id, datetime.now(UTC)
        ):
            return True
        grant = await member.grant_for(permissions.REQUESTS_VIEW)
        latest = await instances.latest_for(GENERIC_REQUEST, request_id)
        if grant is None or latest is None:
            return False
        visible = overseen(OrgScope(organization_id, grant.scope, grant.reach), self.registry)
        return await instances.visible_instance(latest.id, visible) is not None
