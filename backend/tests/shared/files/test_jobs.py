"""The malware scan and the cleanup (D-092)."""

import logging
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.integrations.object_storage import ObjectStorage, StorageUnavailableError
from app.shared.models.audit import SecurityEventType, SecuritySeverity
from app.shared.models.files import FileDownload, FileStatus, Rejection, StoredFile
from app.shared.services.files.attachments import attach, release
from app.shared.services.files.jobs import delete_unneeded, scan_pending
from tests.shared.files.conftest import PURPOSE, FileDesk
from tests.support.clamav import MALWARE_MARKER, FakeClamav, fake_clamav
from tests.support.files import PDF_BYTES, keys_in


def _at(scanner: FakeClamav) -> dict[str, object]:
    return {"clamav_host": scanner.host, "clamav_port": scanner.port, "clamav_timeout_seconds": 2}


async def test_a_clean_file_becomes_available_and_malware_goes(desk: FileDesk) -> None:
    clean = await desk.stored(scan=True)
    infected = await desk.stored(PDF_BYTES + MALWARE_MARKER, scan=True)
    unscanned = await desk.stored()  # Uploaded while scanning was off.
    async with fake_clamav() as scanner:
        assert await scan_pending(desk.jobs(**_at(scanner))) == 2
        assert await scan_pending(desk.jobs(**_at(scanner))) == 0
    assert sorted(scanner.received, key=len) == [PDF_BYTES, PDF_BYTES + MALWARE_MARKER]
    for file in (clean, infected, unscanned):
        await desk.session.refresh(file)
    assert (clean.status, unscanned.status) == (FileStatus.AVAILABLE, FileStatus.AVAILABLE)
    assert (infected.status, infected.rejection) == (FileStatus.REJECTED, Rejection.MALWARE)
    keys = await keys_in(desk.storage)
    assert clean.object_key in keys
    assert infected.object_key not in keys
    [event] = await desk.security_events()
    assert (event.event_type, event.severity, event.user_id) == (
        SecurityEventType.MALWARE_DETECTED,
        SecuritySeverity.HIGH,
        desk.user_id,
    )


async def test_a_storage_failure_after_a_finding_does_not_stop_the_scan(
    desk: FileDesk, caplog: pytest.LogCaptureFixture
) -> None:
    infected = await desk.stored(PDF_BYTES + MALWARE_MARKER, scan=True)
    clean = await desk.stored(scan=True)

    class NothingDeleted(ObjectStorage):
        async def delete(self, *_: str) -> None:
            msg = "SlowDown"
            raise StorageUnavailableError(msg)

    async with fake_clamav() as scanner:
        context = desk.jobs(**_at(scanner))
        assert await scan_pending(context, NothingDeleted(desk.settings)) == 2
    for file in (infected, clean):
        await desk.session.refresh(file)
    assert (infected.status, clean.status) == (FileStatus.REJECTED, FileStatus.AVAILABLE)
    [record] = [each for each in caplog.records if "infected file" in each.getMessage()]
    assert record.__dict__["file_id"] == str(infected.id)


async def test_without_a_working_scanner_files_wait(
    desk: FileDesk, caplog: pytest.LogCaptureFixture
) -> None:
    file = await desk.stored(scan=True)
    assert await scan_pending(desk.jobs(clamav_host=None)) == 0
    assert "none is configured" in caplog.text
    assert await scan_pending(desk.jobs(clamav_host="127.0.0.1", clamav_port=9)) == 0
    async with fake_clamav(answer="ERROR") as scanner:
        assert await scan_pending(desk.jobs(**_at(scanner))) == 0
    await desk.session.refresh(file)
    assert file.status == FileStatus.PENDING_SCAN
    assert caplog.text.count("malware scan failed") == 2


async def test_nothing_waiting_says_nothing(
    desk: FileDesk, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.WARNING)
    assert await scan_pending(desk.jobs(clamav_host=None)) == 0
    assert not caplog.records


async def test_deletes_what_no_record_needs(desk: FileDesk) -> None:
    kept, released, abandoned = [await desk.stored() for _ in range(3)]
    started = (await desk.started()).file
    owner, other = desk.owner(), desk.owner()
    for target, file in ((owner, kept), (other, released)):
        await attach(desk.session, target, [file.id], uploaded_by=desk.user_id, purpose=PURPOSE)
    await release(desk.session, other)
    desk.readable[desk.user_id] = {owner.entity_id}
    await desk.downloads().url(abandoned.id)
    await desk.session.commit()

    async def left() -> set[object]:
        return set(await desk.session.scalars(select(StoredFile.id)))

    assert await delete_unneeded(desk.jobs()) == 1  # A released file goes at once.
    assert await left() == {kept.id, abandoned.id, started.id}
    soon = datetime.now(UTC) + timedelta(hours=23)
    assert await delete_unneeded(desk.jobs(), now=soon) == 0
    tomorrow = datetime.now(UTC) + timedelta(hours=25)
    assert await delete_unneeded(desk.jobs(), now=tomorrow) == 2
    assert await left() == {kept.id}
    assert kept.object_key in await keys_in(desk.storage)
    gone = {released.object_key, abandoned.object_key, started.quarantine_key}
    assert not gone & await keys_in(desk.storage)
    assert not (await desk.session.scalars(select(FileDownload))).all()


async def test_a_file_stays_on_record_until_its_bytes_are_gone(
    desk: FileDesk, caplog: pytest.LogCaptureFixture
) -> None:
    file = await desk.stored()
    away = ObjectStorage(
        desk.settings.model_copy(update={"storage_endpoint_url": "http://localhost:9"})
    )
    tomorrow = datetime.now(UTC) + timedelta(hours=25)
    assert await delete_unneeded(desk.jobs(), storage=away, now=tomorrow) == 0
    assert "file cleanup stopped" in caplog.text
    assert await desk.session.scalar(select(StoredFile.id)) == file.id
