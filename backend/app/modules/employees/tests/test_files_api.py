"""Photos and papers (D-101): what a record is given, what it gives up, and who may open it.

The files are rows without bytes: uploads and downloads are the documents module's, with its tests.
"""

import uuid
from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.main import build_registry
from app.modules.documents.tests.support import MODULES
from app.modules.employees.permissions import CONTRACTS_VIEW, DIRECTORY_VIEW, MODULE_ID, VIEW
from app.modules.employees.services.imports.service import IMPORT
from app.modules.employees.tests.api import colleague_with, edit, linked, read, set_status
from app.modules.employees.tests.conftest import ALL_PERMISSIONS
from app.modules.employees.tests.endpoints import (
    DIRECTORY,
    EMPLOYEES,
    ONBOARDINGS,
    PARTS,
    new_hire,
    onboarding,
)
from app.modules.employees.tests.factories import JOINED_ON
from app.modules.employees.tests.profiles import (
    CERTIFICATION,
    QUALIFICATION,
    ProfileRecords,
    terms,
)
from app.shared.models.audit import AuditEvent
from app.shared.models.files import StoredFile
from app.shared.services.files.kinds import CSV, IMAGES, PDF
from app.shared.services.scope import DataScope, Reach
from tests.support.access import Caller, GrantTable, ensure_test_user
from tests.support.api import error_code, field_errors
from tests.support.files import JPEG, stored_file
from tests.support.http import module_client

PAPER, PHOTO = "employees.paper", "employees.photo"
KINDS = ("contract", "qualification", "certification")
each_kind = pytest.mark.parametrize("kind", KINDS)


@pytest.fixture
async def client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable
) -> AsyncIterator[httpx.AsyncClient]:
    """With the module that files are opened through, and those it needs."""
    async with module_client(settings, db_session, grants, *MODULES) as test_client:
        yield test_client


class Files:
    def __init__(
        self, client: httpx.AsyncClient, session: AsyncSession, hr: Caller, records: ProfileRecords
    ) -> None:
        self.client = client
        self.session = session
        self.hr = hr
        self.records = records

    async def upload(self, caller: Caller | None = None, purpose: str = PAPER) -> str:
        """The caller's, by default HR's, inspected and in no record yet."""
        of = caller or self.hr
        if purpose == PHOTO:
            kind = {"file_name": "Synthetic.jpg", "content_type": JPEG}
        else:
            kind = {"file_name": "Synthetic.pdf"}
        file_id = await stored_file(
            self.session, of.organization_id, of.user_id, purpose=purpose, **kind
        )
        await self.session.commit()
        return str(file_id)

    async def state(self, file_id: str) -> tuple[str, str | None, uuid.UUID | None]:
        file = await self.session.get_one(StoredFile, uuid.UUID(file_id), populate_existing=True)
        return file.status, file.entity_type, file.entity_id

    async def opens(self, caller: Caller, file_id: str) -> bool:
        response = await self.client.get(f"/api/v1/files/{file_id}", headers=caller.headers)
        if response.status_code == 200:
            return True
        assert error_code(response) == (404, "not_found")
        return False

    def url(self, kind: str) -> str:
        """Of the employee's, who starts with none."""
        return PARTS[kind].format(parent=self.records.employee_id)

    async def add(self, kind: str, file_ids: list[str]) -> httpx.Response:
        bodies = {
            "contract": terms(self.records),
            "qualification": QUALIFICATION,
            "certification": CERTIFICATION,
        }
        body = bodies[kind] | {"file_ids": file_ids}
        return await self.client.post(self.url(kind), headers=self.hr.headers, json=body)

    async def added(self, kind: str, file_ids: list[str]) -> dict[str, Any]:
        response = await self.add(kind, file_ids)
        assert response.status_code == 201, response.text
        record: dict[str, Any] = response.json()
        return record

    async def edit(self, kind: str, record: dict[str, Any], **changes: Any) -> httpx.Response:
        url = f"{self.url(kind)}/{record['id']}"
        body = changes | {"version": record["version"]}
        return await self.client.patch(url, headers=self.hr.headers, json=body)


@pytest.fixture
async def files(
    client: httpx.AsyncClient, db_session: AsyncSession, hr: Caller, profile_a: ProfileRecords
) -> Files:
    await ensure_test_user(db_session, hr.user_id)
    return Files(client, db_session, hr, profile_a)


def ids(record: dict[str, Any]) -> list[str]:
    return [file["id"] for file in record["files"]]


def test_a_photo_is_an_image_a_paper_a_scan_or_a_pdf_and_an_import_a_csv_file() -> None:
    purposes = build_registry(MODULES).files.purposes
    own = {code: purpose for code, purpose in purposes.items() if code.startswith(f"{MODULE_ID}.")}
    assert {code: set(purpose.kinds) for code, purpose in own.items()} == {
        PHOTO: set(IMAGES),
        PAPER: {*IMAGES, PDF},
        IMPORT.code: {CSV},
    }


class TestPapers:
    @each_kind
    async def test_a_record_keeps_those_it_is_given_and_gives_up_the_others(
        self, files: Files, kind: str
    ) -> None:
        first, second, third = [await files.upload() for _ in range(3)]
        record = await files.added(kind, [second, first])
        assert ids(record) == [first, second]
        file = record["files"][0]
        assert (file["file_name"], file["content_type"]) == ("Synthetic.pdf", "application/pdf")

        changed = (await files.edit(kind, record, file_ids=[second, third])).json()
        assert (ids(changed), changed["version"]) == ([second, third], 2)
        entity = (f"employees.{kind}", uuid.UUID(record["id"]))
        assert await files.state(first) == ("released", None, None)
        assert await files.state(second) == ("available", *entity)

        field = {"contract": "reference", "qualification": "title", "certification": "name"}[kind]
        kept = await files.edit(kind, changed, **{field: "SYN-OTHER"})
        assert ids(kept.json()) == [second, third]
        emptied = await files.edit(kind, kept.json(), file_ids=[])
        assert emptied.json()["files"] == []
        assert await files.state(third) == ("released", None, None)

    @each_kind
    async def test_they_go_with_the_record(self, files: Files, kind: str) -> None:
        paper = await files.upload()
        record = await files.added(kind, [paper])
        url = f"{files.url(kind)}/{record['id']}"
        assert (await files.client.delete(url, headers=files.hr.headers)).status_code == 204
        assert await files.state(paper) == ("released", None, None)

    @each_kind
    async def test_a_change_of_them_is_a_change_of_the_record(
        self, files: Files, kind: str
    ) -> None:
        first, second = [await files.upload() for _ in range(2)]
        record = await files.added(kind, [first])
        await files.edit(kind, record, file_ids=[second])
        stale = await files.edit(kind, record, file_ids=[first])
        assert error_code(stale) == (409, "version_conflict")
        statement = select(AuditEvent.changes).where(
            AuditEvent.entity_id == uuid.UUID(record["id"]),
            AuditEvent.action == f"employees.{kind}.updated",
        )
        [changes] = (await files.session.execute(statement)).scalars()
        assert changes == {"before": {"file_ids": [first]}, "after": {"file_ids": [second]}}

    async def test_only_the_callers_own_uploads_for_papers_are_taken(
        self, files: Files, grants: GrantTable, hr_b: Caller
    ) -> None:
        somebody = await colleague_with(files.session, files.records, grants)
        await ensure_test_user(files.session, hr_b.user_id)
        taken = await files.upload()
        record = await files.added("qualification", [taken])
        mine = await files.upload()
        refused = {
            "another's": await files.upload(somebody),
            "a photo": await files.upload(purpose=PHOTO),
            "another organization's": await files.upload(hr_b),
            "another record's": taken,
            "unknown": str(uuid.uuid7()),
        }
        for why, file_id in refused.items():
            answer = await files.add("certification", [mine, file_id])
            assert error_code(answer) == (422, "validation_error"), why
            assert field_errors(answer) == {("file_ids", "invalid_reference")}, why
        # Nothing of the refused requests stays.
        assert await files.state(mine) == ("available", None, None)
        listed = await files.client.get(files.url("qualification"), headers=files.hr.headers)
        assert [ids(item) for item in listed.json()["items"]] == [ids(record)]

    async def test_up_to_ten_each_once(self, files: Files) -> None:
        papers = [await files.upload() for _ in range(11)]
        refused = await files.add("qualification", papers)
        assert field_errors(refused) == {("file_ids", "too_long")}
        record = await files.added("qualification", [*papers[:10], papers[0]])
        assert ids(record) == papers[:10]

    async def test_null_is_no_list(self, files: Files) -> None:
        record = await files.added("qualification", [])
        refused = await files.edit("qualification", record, file_ids=None)
        assert field_errors(refused) == {("file_ids", "required")}

    async def test_a_new_employee_comes_with_theirs(self, files: Files) -> None:
        """What is wrong is named where it is in the request (D-100)."""
        paper, photo = await files.upload(), await files.upload(purpose=PHOTO)
        body = onboarding(files.records)
        body["employee"]["photo_file_id"] = paper
        refused = await files.client.post(ONBOARDINGS, headers=files.hr.headers, json=body)
        assert field_errors(refused) == {("employee.photo_file_id", "invalid_reference")}
        body["employee"]["photo_file_id"] = photo
        body["contract"]["file_ids"] = [photo]
        refused = await files.client.post(ONBOARDINGS, headers=files.hr.headers, json=body)
        assert field_errors(refused) == {("contract.file_ids", "invalid_reference")}

        body["contract"]["file_ids"] = [paper]
        added = await files.client.post(ONBOARDINGS, headers=files.hr.headers, json=body)
        assert added.status_code == 201, added.text
        employee = added.json()
        assert employee["photo_file_id"] == photo
        url = PARTS["contract"].format(parent=employee["id"])
        listed = await files.client.get(url, headers=files.hr.headers)
        assert [ids(item) for item in listed.json()["items"]] == [[paper]]


class TestWhoOpensAPaper:
    """It is as open as its record."""

    @pytest.mark.parametrize(
        ("kind", "needed", "other"),
        [
            ("contract", CONTRACTS_VIEW, VIEW),
            ("qualification", VIEW, CONTRACTS_VIEW),
            ("certification", VIEW, CONTRACTS_VIEW),
        ],
    )
    async def test_whoever_may_see_the_record(
        self, files: Files, grants: GrantTable, kind: str, needed: str, other: str
    ) -> None:
        paper = await files.upload()
        await files.added(kind, [paper])
        reader = await colleague_with(files.session, files.records, grants, needed)
        assert await files.opens(reader, paper)
        others = [code for code in ALL_PERMISSIONS if code != needed]
        assert other in others
        outsider = await colleague_with(files.session, files.records, grants, *others)
        assert not await files.opens(outsider, paper)

    @each_kind
    async def test_a_manager_within_their_reach(
        self, files: Files, grants: GrantTable, kind: str
    ) -> None:
        paper = await files.upload()
        await files.added(kind, [paper])
        for employee_id in (files.records.employee_id, files.records.colleague_id):
            manager = await colleague_with(
                files.session,
                files.records,
                grants,
                VIEW,
                CONTRACTS_VIEW,
                scope=DataScope.TEAM,
                reach=Reach(employee_ids=frozenset({employee_id})),
            )
            theirs = employee_id == files.records.employee_id
            assert await files.opens(manager, paper) is theirs

    @each_kind
    async def test_everyone_their_own_while_they_work_there(self, files: Files, kind: str) -> None:
        paper = await files.upload()
        await files.added(kind, [paper])
        employee_id = files.records.employee_id
        me = await linked(files.session, employee_id, files.records.organization_id)
        assert await files.opens(me, paper)
        await set_status(files.session, employee_id, "left", left_on=JOINED_ON)
        gone = await files.client.get(f"/api/v1/files/{paper}", headers=me.headers)
        assert error_code(gone) == (403, "permission_denied")  # No member of it any more.

    async def test_nobody_once_it_was_given_up(self, files: Files, grants: GrantTable) -> None:
        paper = await files.upload()
        record = await files.added("qualification", [paper])
        reader = await colleague_with(files.session, files.records, grants, VIEW)
        await files.edit("qualification", record, file_ids=[])
        assert not await files.opens(reader, paper)


class TestThePhoto:
    async def test_it_is_set_replaced_and_taken_away(self, files: Files) -> None:
        first, second = [await files.upload(purpose=PHOTO) for _ in range(2)]
        employee_id = files.records.employee_id
        owner = ("employees.employee", employee_id)

        async def change(photo: str | None) -> dict[str, Any]:
            changed = await edit(files.client, files.hr, employee_id, photo_file_id=photo)
            assert changed.status_code == 200, changed.text
            employee: dict[str, Any] = changed.json()
            assert employee["photo_file_id"] == photo
            entry = await files.client.get(f"{DIRECTORY}/{employee_id}", headers=files.hr.headers)
            assert entry.json()["photo_file_id"] == photo
            return employee

        await change(first)
        assert await files.state(first) == ("available", *owner)
        await change(second)
        assert await files.state(first) == ("released", None, None)
        unrelated = await edit(files.client, files.hr, employee_id, work_phone=None)
        assert unrelated.json()["photo_file_id"] == second
        assert await files.state(second) == ("available", *owner)
        await change(None)
        assert await files.state(second) == ("released", None, None)

    async def test_a_new_employee_may_have_one(self, files: Files) -> None:
        photo = await files.upload(purpose=PHOTO)
        body = new_hire(files.records) | {"photo_file_id": photo}
        added = await files.client.post(EMPLOYEES, headers=files.hr.headers, json=body)
        assert added.json()["photo_file_id"] == photo

    async def test_it_is_the_callers_upload_of_a_photo(
        self, files: Files, grants: GrantTable
    ) -> None:
        somebody = await colleague_with(files.session, files.records, grants)
        employee_id, colleague_id = files.records.employee_id, files.records.colleague_id
        taken = await files.upload(purpose=PHOTO)
        await edit(files.client, files.hr, colleague_id, photo_file_id=taken)
        for file_id in (
            await files.upload(somebody, purpose=PHOTO),
            await files.upload(purpose=PAPER),
            taken,
        ):
            refused = await edit(files.client, files.hr, employee_id, photo_file_id=file_id)
            assert field_errors(refused) == {("photo_file_id", "invalid_reference")}

    async def test_whoever_sees_the_person_sees_it(self, files: Files, grants: GrantTable) -> None:
        """In the directory, which lists active employees only, or their record."""
        photo = await files.upload(purpose=PHOTO)
        employee_id = files.records.employee_id
        await edit(files.client, files.hr, employee_id, photo_file_id=photo)
        me = await linked(files.session, employee_id, files.records.organization_id)
        everyone = await colleague_with(files.session, files.records, grants, DIRECTORY_VIEW)
        keeper = await colleague_with(files.session, files.records, grants, VIEW)
        others = [code for code in ALL_PERMISSIONS if code not in {VIEW, DIRECTORY_VIEW}]
        nobody = await colleague_with(files.session, files.records, grants, *others)

        async def who() -> list[bool]:
            return [await files.opens(each, photo) for each in (me, everyone, keeper, nobody)]

        assert await who() == [True, True, True, False]
        await set_status(files.session, employee_id, "suspended")
        assert await who() == [True, False, True, False]

    async def test_it_goes_with_a_record_entered_by_mistake(self, files: Files) -> None:
        """And so do the papers of what is deleted with it."""
        photo, paper = await files.upload(purpose=PHOTO), await files.upload()
        employee_id = files.records.employee_id
        await edit(files.client, files.hr, employee_id, photo_file_id=photo)
        await files.added("qualification", [paper])
        url = f"{EMPLOYEES}/{employee_id}"
        assert (await files.client.delete(url, headers=files.hr.headers)).status_code == 204
        for file_id in (photo, paper):
            assert await files.state(file_id) == ("released", None, None)

    async def test_a_record_that_stays_keeps_it(self, files: Files) -> None:
        """The colleague's contract is in the way of deleting them."""
        photo = await files.upload(purpose=PHOTO)
        colleague_id = files.records.colleague_id
        await edit(files.client, files.hr, colleague_id, photo_file_id=photo)
        refused = await files.client.delete(f"{EMPLOYEES}/{colleague_id}", headers=files.hr.headers)
        assert error_code(refused) == (409, "record_in_use")
        state = ("available", "employees.employee", colleague_id)
        assert await files.state(photo) == state
        employee = await read(files.client, files.hr, colleague_id)
        assert employee["photo_file_id"] == photo
