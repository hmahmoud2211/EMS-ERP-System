"""Which record a file belongs to: at most one, and only its uploader can give it (D-092)."""

import uuid

from app.shared.models.files import FileStatus
from app.shared.services.files.attachments import (
    FileOwner,
    attach,
    files_by_id,
    files_of,
    files_of_each,
    release,
)
from tests.shared.files.conftest import OTHER_PURPOSE, PURPOSE, FileDesk


async def test_the_uploader_gives_a_file_to_one_record(desk: FileDesk) -> None:
    first, second = await desk.stored(), await desk.stored(scan=True)
    owner, ids = desk.owner(), {first.id, second.id}
    for _ in range(2):  # Saving the record again changes nothing.
        given = await attach(desk.session, owner, ids, uploaded_by=desk.user_id, purpose=PURPOSE)
        assert given == ids
    await desk.session.commit()
    assert {file.id for file in await files_of(desk.session, owner)} == ids
    taken = await attach(desk.session, desk.owner(), ids, uploaded_by=desk.user_id, purpose=PURPOSE)
    assert taken == frozenset()


async def test_the_files_of_several_records_at_once(desk: FileDesk) -> None:
    first, second, other = [await desk.stored() for _ in range(3)]
    one, none = desk.owner(), desk.owner()
    namesake = FileOwner(desk.organization_id, "probes.other", one.entity_id)
    for owner, ids in ((one, [first.id, second.id]), (namesake, [other.id])):
        await attach(desk.session, owner, ids, uploaded_by=desk.user_id, purpose=PURPOSE)
    await desk.session.commit()
    found = await files_of_each(desk.session, [one, none])
    assert {key: [file.id for file in files] for key, files in found.items()} == {
        one.entity_id: [first.id, second.id]
    }
    assert found[none.entity_id] == []
    assert await files_of_each(desk.session, []) == {}


async def test_another_editor_keeps_what_the_record_has(desk: FileDesk) -> None:
    mine, theirs = await desk.stored(), await desk.stored()
    owner = desk.owner()
    await attach(desk.session, owner, [mine.id], uploaded_by=desk.user_id, purpose=PURPOSE)
    kept = await attach(
        desk.session, owner, [mine.id, theirs.id], uploaded_by=desk.other_id, purpose=PURPOSE
    )
    assert kept == {mine.id}


async def test_only_a_usable_file_of_the_purpose_and_organization(desk: FileDesk) -> None:
    ready, waiting = await desk.stored(), (await desk.started()).file
    owner = desk.owner()

    async def given(purpose: str = PURPOSE, **elsewhere: uuid.UUID) -> frozenset[uuid.UUID]:
        target = type(owner)(
            elsewhere.get("organization_id", owner.organization_id),
            owner.entity_type,
            owner.entity_id,
        )
        ids = [ready.id, waiting.id, uuid.uuid7()]
        return await attach(desk.session, target, ids, uploaded_by=desk.user_id, purpose=purpose)

    assert await given(OTHER_PURPOSE) == frozenset()
    assert await given(organization_id=uuid.uuid7()) == frozenset()
    assert await given() == {ready.id}
    assert (
        await attach(desk.session, owner, [], uploaded_by=desk.user_id, purpose=PURPOSE)
        == frozenset()
    )


async def test_a_record_gives_up_what_it_does_not_keep(desk: FileDesk) -> None:
    kept, dropped, elsewhere = [await desk.stored() for _ in range(3)]
    owner, other = desk.owner(), desk.owner()
    for target, ids in ((owner, [kept.id, dropped.id]), (other, [elsewhere.id])):
        await attach(desk.session, target, ids, uploaded_by=desk.user_id, purpose=PURPOSE)
    await release(desk.session, owner, keep=[kept.id])
    await desk.session.commit()
    for file in (kept, dropped, elsewhere):
        await desk.session.refresh(file)
    assert (dropped.status, dropped.entity_type, dropped.entity_id) == (
        FileStatus.RELEASED,
        None,
        None,
    )
    assert [kept.entity_id, elsewhere.entity_id] == [owner.entity_id, other.entity_id]
    again = await attach(
        desk.session, owner, [dropped.id], uploaded_by=desk.user_id, purpose=PURPOSE
    )
    assert again == frozenset()
    await release(desk.session, owner)
    assert await files_of(desk.session, owner) == []


async def test_finds_files_by_id_in_the_organization_only(desk: FileDesk) -> None:
    file = await desk.stored()
    assert await files_by_id(desk.session, desk.organization_id, []) == {}
    found = await files_by_id(desk.session, desk.organization_id, [file.id, uuid.uuid7()])
    assert set(found) == {file.id}
    assert await files_by_id(desk.session, uuid.uuid7(), [file.id]) == {}
