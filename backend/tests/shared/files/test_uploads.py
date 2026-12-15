"""Uploading: signed for one file, inspected before it is kept, and refused on record (D-092)."""

import uuid

import httpx
import pytest

from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.shared.models.audit import SecurityEventType, SecuritySeverity
from app.shared.models.files import FileStatus, Rejection, StoredFile
from tests.shared.files.conftest import OTHER_PURPOSE, PURPOSE, FileDesk, send
from tests.support.files import CAMERA, DOCX, DWG, JPEG, PDF, PDF_BYTES, keys_in, office, photo

MIB = 1_048_576


async def test_a_genuine_file_moves_out_of_quarantine(desk: FileDesk) -> None:
    upload = await desk.started(name="../Pump report.pdf")
    file = upload.file
    assert (file.status, file.sha256, file.completed_at) == (FileStatus.UPLOADING, None, None)
    assert upload.headers == {"Content-Type": PDF}
    assert file.quarantine_key in await keys_in(desk.storage)

    done = await desk.uploads().complete(file.id)
    assert (done.status, done.file_name) == (FileStatus.AVAILABLE, "Pump report.pdf")
    assert (done.content_type, done.size_bytes) == (PDF, len(PDF_BYTES))
    assert done.sha256 is not None
    assert done.completed_at is not None
    assert (done.organization_id, done.uploaded_by_id) == (desk.organization_id, desk.user_id)
    assert (done.entity_type, done.entity_id) == (None, None)
    keys = await keys_in(desk.storage)
    assert done.object_key in keys
    assert done.quarantine_key not in keys
    assert not await desk.security_events()


async def test_what_is_kept_is_what_was_inspected(desk: FileDesk) -> None:
    upload = await desk.started(photo(), "site.jpg", JPEG)
    file = await desk.uploads().complete(upload.file.id)
    # The URL still works for a few minutes; nothing sent now reaches the kept file.
    await send(upload, photo())
    download = await _available(desk, file)
    assert CAMERA.encode() in photo()
    assert CAMERA.encode() not in download
    assert file.size_bytes == len(download)


async def _available(desk: FileDesk, file: StoredFile) -> bytes:
    download = await desk.downloads().url(file.id)
    async with httpx.AsyncClient() as client:
        return (await client.get(download.url)).content


async def test_completing_twice_answers_the_same(desk: FileDesk) -> None:
    upload = await desk.started()
    first = await desk.uploads().complete(upload.file.id)
    decided = (first.status, first.sha256, first.completed_at)
    again = await desk.uploads().complete(upload.file.id)
    assert (again.status, again.sha256, again.completed_at) == decided


async def test_completing_before_the_bytes_arrive_is_a_conflict(desk: FileDesk) -> None:
    upload = await desk.uploads().start(PURPOSE, "Report.pdf", PDF, len(PDF_BYTES))
    with pytest.raises(AppError) as raised:
        await desk.uploads().complete(upload.file.id)
    assert raised.value.code == ErrorCode.CONFLICT
    await send(upload, PDF_BYTES)
    assert (await desk.uploads().complete(upload.file.id)).status == FileStatus.AVAILABLE


@pytest.mark.parametrize(
    ("content", "name", "content_type", "reason"),
    [
        (b"<html>synthetic</html>", "report.pdf", PDF, Rejection.TYPE),
        (office(DOCX, "word/vbaProject.bin"), "plan.docx", DOCX, Rejection.MACROS),
        (photo()[:60], "site.jpg", JPEG, Rejection.IMAGE),
    ],
    ids=["type", "macros", "image"],
)
async def test_a_refused_file_is_gone_and_on_record(
    content: bytes, name: str, content_type: str, reason: Rejection, desk: FileDesk
) -> None:
    upload = await desk.started(content, name, content_type)
    for _ in range(2):  # Asking again gives the same answer, and records nothing more.
        with pytest.raises(AppError) as raised:
            await desk.uploads().complete(upload.file.id)
        assert (raised.value.code, raised.value.status_code) == (ErrorCode.FILE_REJECTED, 422)
        assert [(d.field, d.params) for d in raised.value.details] == [("file", {"reason": reason})]
    file = upload.file
    assert (file.status, file.rejection) == (FileStatus.REJECTED, reason)
    assert not {file.quarantine_key, file.object_key} & await keys_in(desk.storage)
    [event] = await desk.security_events()
    assert (event.event_type, event.severity) == (
        SecurityEventType.FILE_REJECTED,
        SecuritySeverity.WARNING,
    )
    assert event.user_id == desk.user_id
    assert event.details == {"file_id": str(file.id), "purpose": PURPOSE, "reason": reason}


async def test_bytes_of_another_size_are_refused(desk: FileDesk) -> None:
    upload = await desk.uploads().start(PURPOSE, "Report.pdf", PDF, len(PDF_BYTES))
    # Storage refuses this through the URL; here something wrote the object another way.
    await desk.storage._call(
        lambda client: client.put_object(
            Bucket=desk.storage.bucket, Key=upload.file.quarantine_key, Body=PDF_BYTES * 2
        )
    )
    with pytest.raises(AppError) as raised:
        await desk.uploads().complete(upload.file.id)
    assert raised.value.details[0].params == {"reason": Rejection.SIZE}


async def test_with_scanning_on_a_file_waits_for_the_scan(desk: FileDesk) -> None:
    file = await desk.stored(scan=True)
    assert file.status == FileStatus.PENDING_SCAN
    with pytest.raises(AppError) as raised:
        await desk.downloads().url(file.id)
    assert raised.value.code == ErrorCode.CONFLICT


async def test_only_the_uploader_can_complete(desk: FileDesk) -> None:
    upload = await desk.started()
    with pytest.raises(AppError) as raised:
        await desk.uploads(desk.other_id).complete(upload.file.id)
    assert raised.value.code == ErrorCode.NOT_FOUND
    with pytest.raises(AppError) as raised:
        await desk.uploads().complete(uuid.uuid7())
    assert raised.value.code == ErrorCode.NOT_FOUND
    assert upload.file.status == FileStatus.UPLOADING


@pytest.mark.parametrize(
    ("declared", "problems"),
    [
        (("probes.unknown", "a.pdf", PDF, 1), {"purpose": FieldErrorCode.INVALID_CHOICE}),
        ((PURPOSE, "a.svg", "image/svg+xml", 1), {"content_type": FieldErrorCode.INVALID_CHOICE}),
        ((PURPOSE, "a.dwg", DWG, 1), {"content_type": FieldErrorCode.INVALID_CHOICE}),
        ((PURPOSE, "a.exe", PDF, 1), {"file_name": FieldErrorCode.INVALID_FORMAT}),
        ((PURPOSE, "report", PDF, 1), {"file_name": FieldErrorCode.INVALID_FORMAT}),
        (
            (PURPOSE, "a.exe", PDF, 25 * MIB + 1),
            {
                "size_bytes": FieldErrorCode.OUT_OF_RANGE,
                "file_name": FieldErrorCode.INVALID_FORMAT,
            },
        ),
        ((PURPOSE, "a.jpeg", JPEG, 10 * MIB + 1), {"size_bytes": FieldErrorCode.OUT_OF_RANGE}),
        (
            (OTHER_PURPOSE, "a.dwg", DWG, 100 * MIB + 1),
            {"size_bytes": FieldErrorCode.OUT_OF_RANGE},
        ),
    ],
    ids=[
        *("unknown-purpose", "svg", "not-for-this-purpose", "extension", "no-extension"),
        *("document-size-and-name", "image-size", "drawing-size"),
    ],
)
async def test_what_may_not_be_uploaded_gets_no_url(
    declared: tuple[str, str, str, int], problems: dict[str, FieldErrorCode], desk: FileDesk
) -> None:
    with pytest.raises(AppError) as raised:
        await desk.uploads().start(*declared)
    assert raised.value.code == ErrorCode.VALIDATION_ERROR
    assert {detail.field: detail.code for detail in raised.value.details} == problems


async def test_the_largest_allowed_size_gets_a_url(desk: FileDesk) -> None:
    for purpose, name, content_type, size in (
        (PURPOSE, "a.pdf", PDF, 25 * MIB),
        (PURPOSE, "a.JPEG", JPEG, 10 * MIB),
        (OTHER_PURPOSE, "a.dwg", DWG, 100 * MIB),
    ):
        upload = await desk.uploads().start(purpose, name, content_type, size)
        assert upload.url.startswith("http")
