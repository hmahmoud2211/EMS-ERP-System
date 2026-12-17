"""Downloading: the record's own rules decide, and every URL is on record (D-092)."""

import uuid
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import Member
from app.shared.models.files import FileDownload, StoredFile
from app.shared.services.files.attachments import FileOwner, attach, release
from tests.shared.files.conftest import PURPOSE, RECORD, FileDesk
from tests.support.files import PDF_BYTES


async def _attached(desk: FileDesk, entity_type: str | None = None) -> StoredFile:
    file, owner = await desk.stored(), desk.owner()
    if entity_type is not None:
        owner = FileOwner(owner.organization_id, entity_type, owner.entity_id)
    await attach(desk.session, owner, [file.id], uploaded_by=desk.user_id, purpose=PURPOSE)
    await desk.session.commit()
    return file


async def _refused(desk: FileDesk, file_id: uuid.UUID, **who: uuid.UUID) -> ErrorCode | str:
    with pytest.raises(AppError) as raised:
        await desk.downloads(**who).url(file_id)
    return raised.value.code


async def test_a_file_of_no_record_is_its_uploaders_only(desk: FileDesk) -> None:
    file = await desk.stored()
    download = await desk.downloads().url(file.id)
    async with httpx.AsyncClient() as client:
        assert (await client.get(download.url)).content == PDF_BYTES
    left = download.expires_at - datetime.now(UTC)
    assert timedelta(minutes=4) < left <= timedelta(minutes=5)
    assert await _refused(desk, file.id, user_id=desk.other_id) == ErrorCode.NOT_FOUND


async def test_a_records_rules_decide_even_for_the_uploader(desk: FileDesk) -> None:
    file = await _attached(desk)
    assert file.entity_id is not None
    assert await _refused(desk, file.id) == ErrorCode.NOT_FOUND
    desk.readable[desk.other_id] = {file.entity_id}
    assert (await desk.downloads(desk.other_id).get(file.id)).id == file.id
    assert (await desk.downloads(desk.other_id).url(file.id)).url
    elsewhere = {"user_id": desk.other_id, "organization_id": uuid.uuid7()}
    assert await _refused(desk, file.id, **elsewhere) == ErrorCode.NOT_FOUND


async def test_another_module_lets_its_own_people_read_them_too(desk: FileDesk) -> None:
    """Those who go on with a record, such as whoever does what a request asked for (D-111)."""
    file = await _attached(desk)
    doing: set[uuid.UUID] = set()

    async def may_do(_: AsyncSession, member: Member, entity_id: uuid.UUID) -> bool:
        return entity_id == file.entity_id and member.principal.user_id in doing

    desk.registry.add_reader(RECORD, may_do)
    assert await _refused(desk, file.id, user_id=desk.other_id) == ErrorCode.NOT_FOUND
    doing.add(desk.other_id)
    assert (await desk.downloads(desk.other_id).url(file.id)).url
    assert await _refused(desk, file.id) == ErrorCode.NOT_FOUND
    assert file.entity_id is not None
    desk.readable[desk.user_id] = {file.entity_id}  # Its own module's people still read it.
    assert (await desk.downloads().url(file.id)).url


async def test_nobody_reads_the_files_of_an_unknown_record_type(desk: FileDesk) -> None:
    file = await _attached(desk, "probes.unknown")
    assert await _refused(desk, file.id) == ErrorCode.NOT_FOUND


async def test_a_released_file_is_gone_for_everyone(desk: FileDesk) -> None:
    file = await _attached(desk)
    assert file.entity_type is not None
    assert file.entity_id is not None
    owner = FileOwner(desk.organization_id, file.entity_type, file.entity_id)
    await release(desk.session, owner)
    await desk.session.commit()
    desk.session.expunge_all()  # As a later request would find it.
    assert await _refused(desk, file.id) == ErrorCode.NOT_FOUND
    with pytest.raises(AppError):
        await desk.uploads().complete(file.id)


async def test_an_unfinished_upload_cannot_be_downloaded(desk: FileDesk) -> None:
    assert await _refused(desk, (await desk.started()).file.id) == ErrorCode.CONFLICT


async def test_every_url_handed_out_is_recorded(desk: FileDesk) -> None:
    file = await _attached(desk)
    assert file.entity_id is not None
    desk.readable[desk.other_id] = {file.entity_id}
    await desk.downloads(desk.other_id).url(file.id)
    await desk.downloads(desk.other_id).get(file.id)  # Looking is no download.
    await _refused(desk, file.id)
    rows = (await desk.session.execute(select(FileDownload))).scalars().all()
    assert [(row.file_id, row.user_id, row.organization_id) for row in rows] == [
        (file.id, desk.other_id, desk.organization_id)
    ]
