"""Personal details (D-100): what is restricted stays so in responses, the database, the audit
trail, and the logs, and the national ID is only ever given out by its own, recorded request."""

import json
import logging
import uuid
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.employees.models import EmergencyContact, PersonalDetails
from app.modules.employees.models.personal import PERSONAL_FIELDS
from app.modules.employees.services.sealed import NATIONAL_ID as SEALED_ID
from app.modules.employees.tests.endpoints import EMPLOYEES
from app.modules.employees.tests.profiles import NATIONAL_ID, PERSONAL, ProfileRecords
from app.shared.models.audit import AuditEvent
from app.shared.services.encryption import secret_box_for
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.audit import audited_actions

ENTITY = "employees.personal_details"
VIEWED = f"{ENTITY}.national_id_viewed"
RESTRICTED = {*PERSONAL_FIELDS, "national_id_sealed"}


class Profile:
    """The employee's personal details, through the API."""

    def __init__(self, client: httpx.AsyncClient, caller: Caller, employee_id: uuid.UUID) -> None:
        self.client = client
        self.headers = caller.headers
        self.employee_id = employee_id
        self.url = f"{EMPLOYEES}/{employee_id}/personal-details"

    async def read(self) -> dict[str, Any]:
        response = await self.client.get(self.url, headers=self.headers)
        assert response.status_code == 200, response.text
        record: dict[str, Any] = response.json()
        return record

    async def edit(self, *, version: int, **changes: Any) -> httpx.Response:
        body = changes | {"version": version}
        return await self.client.patch(self.url, headers=self.headers, json=body)

    async def number(self) -> httpx.Response:
        url = f"{EMPLOYEES}/{self.employee_id}/national-id"
        return await self.client.get(url, headers=self.headers)


@pytest.fixture
def profile(client: httpx.AsyncClient, hr: Caller, profile_a: ProfileRecords) -> Profile:
    return Profile(client, hr, profile_a.employee_id)


async def _stored(session: AsyncSession, employee_id: uuid.UUID) -> PersonalDetails | None:
    statement = select(PersonalDetails).where(PersonalDetails.employee_id == employee_id)
    return (
        await session.execute(statement.execution_options(populate_existing=True))
    ).scalar_one_or_none()


async def test_an_employee_starts_without_any(profile: Profile) -> None:
    empty = await profile.read()
    assert (empty.pop("has_national_id"), empty.pop("version")) == (False, 0)
    assert set(empty.values()) == {None}
    assert (await profile.number()).json() == {"national_id": None}


async def test_records_them_and_reads_them_back(profile: Profile) -> None:
    recorded = await profile.edit(version=0, **PERSONAL)
    assert recorded.status_code == 200, recorded.text
    details = recorded.json()
    given = PERSONAL | {"has_national_id": True, "version": 1}
    del given["national_id"]
    assert {name: details[name] for name in given} == given
    assert await profile.read() == details
    assert (await profile.number()).json() == {"national_id": NATIONAL_ID}


async def test_the_first_write_needs_version_zero_and_only_one_succeeds(profile: Profile) -> None:
    conflict = (409, "version_conflict")
    assert error_code(await profile.edit(version=1, gender="female")) == conflict
    assert (await profile.edit(version=0, gender="female")).status_code == 200
    assert error_code(await profile.edit(version=0, gender="male")) == conflict
    assert (await profile.read())["gender"] == "female"


async def test_a_change_touches_only_what_it_names_and_null_clears(profile: Profile) -> None:
    await profile.edit(version=0, **PERSONAL)
    moved = (await profile.edit(version=1, home_address="2 Synthetic Street")).json()
    assert (moved["home_address"], moved["has_national_id"]) == ("2 Synthetic Street", True)
    assert moved["date_of_birth"] == PERSONAL["date_of_birth"]
    assert (await profile.number()).json() == {"national_id": NATIONAL_ID}

    cleared = (await profile.edit(version=2, national_id=None, date_of_birth=None)).json()
    assert (cleared["has_national_id"], cleared["date_of_birth"]) == (False, None)
    assert (await profile.number()).json() == {"national_id": None}


class TestTheNationalId:
    @pytest.mark.parametrize(
        ("typed", "kept"),
        [
            ("syn-000 1234", NATIONAL_ID),
            ("٠١٢٣٤٥٦٧٨٩", "0123456789"),
            ("۰۱۲۳۴-۵۶۷۸۹", "0123456789"),
            ("A" * 30, "A" * 30),
        ],
    )
    async def test_it_is_kept_without_spaces_and_in_plain_digits(
        self, profile: Profile, typed: str, kept: str
    ) -> None:
        recorded = await profile.edit(version=0, national_id=typed)
        assert recorded.status_code == 200, recorded.text
        assert (await profile.number()).json() == {"national_id": kept}

    @pytest.mark.parametrize("typed", ["1234", "A" * 31, "١٢٣٤٥/٨", "رقم١٢٣٤٥", "   ", 12345678])
    async def test_anything_else_is_refused_without_repeating_it(
        self, profile: Profile, typed: object, caplog: pytest.LogCaptureFixture
    ) -> None:
        with caplog.at_level(logging.DEBUG):
            refused = await profile.edit(version=0, national_id=typed)
        ((field, _),) = field_errors(refused)
        assert (refused.status_code, field) == (422, "national_id")
        if str(typed).strip():
            assert str(typed) not in refused.text
            assert str(typed) not in "".join(map(str, (vars(r) for r in caplog.records)))

    async def test_the_database_has_it_sealed_for_this_employee_alone(
        self,
        profile: Profile,
        db_session: AsyncSession,
        settings: Settings,
        profile_a: ProfileRecords,
    ) -> None:
        await profile.edit(version=0, national_id=NATIONAL_ID)
        stored = await _stored(db_session, profile.employee_id)
        assert stored is not None
        assert stored.national_id_sealed is not None
        assert NATIONAL_ID.encode() not in stored.national_id_sealed

        elsewhere = SEALED_ID.seal(secret_box_for(settings), profile_a.colleague_id, NATIONAL_ID)
        await db_session.execute(update(PersonalDetails).values(national_id_sealed=elsewhere))
        await db_session.commit()
        refused = await profile.number()
        assert error_code(refused) == (409, "employees.national_id_unreadable")

    async def test_an_unreadable_one_can_be_entered_again(
        self, profile: Profile, db_session: AsyncSession, caplog: pytest.LogCaptureFixture
    ) -> None:
        """The other details stay usable, and giving it out was not recorded: it wasn't."""
        await profile.edit(version=0, **PERSONAL)
        damaged = update(PersonalDetails).values(national_id_sealed=b"damaged")
        await db_session.execute(damaged)
        await db_session.commit()
        with caplog.at_level(logging.ERROR, logger="ems.employees"):
            assert (await profile.number()).status_code == 409
        assert "can't be opened" in caplog.text
        assert (await profile.read())["has_national_id"] is True
        assert VIEWED not in await audited_actions(db_session, ENTITY, profile.employee_id)

        entered = await profile.edit(version=1, national_id="SYN0009999")
        assert entered.status_code == 200, entered.text
        assert (await profile.number()).json() == {"national_id": "SYN0009999"}

    async def test_every_time_it_is_given_out_is_recorded(
        self, profile: Profile, db_session: AsyncSession, hr: Caller
    ) -> None:
        await profile.number()  # There is nothing to give out yet.
        await profile.edit(version=0, national_id=NATIONAL_ID)
        await profile.read()
        for _ in range(2):
            await profile.number()
        actions = await audited_actions(db_session, ENTITY, profile.employee_id)
        assert actions == [f"{ENTITY}.created", VIEWED, VIEWED]
        viewers = select(AuditEvent.actor_user_id).where(AuditEvent.action == VIEWED)
        assert set((await db_session.execute(viewers)).scalars()) == {hr.user_id}


async def test_the_audit_trail_has_no_values(profile: Profile, db_session: AsyncSession) -> None:
    await profile.edit(version=0, **PERSONAL)
    await profile.edit(version=1, home_address="2 Synthetic Street", gender=None)
    await profile.number()
    statement = select(AuditEvent).where(AuditEvent.entity_id == profile.employee_id)
    events = (await db_session.execute(statement)).scalars().all()
    recorded = json.dumps([event.changes for event in events], default=str, ensure_ascii=False)
    for name, value in PERSONAL.items():
        if name not in {"gender", "marital_status"}:  # Words that a field name could contain.
            assert value not in recorded
    assert "2 Synthetic Street" not in recorded
    assert "female" not in recorded
    assert "single" not in recorded
    for event in events:
        for values in (event.changes or {}).values():  # Before and after.
            shown = {values[name] for name in RESTRICTED & set(values)}
            assert shown <= {"[REDACTED]", None}, event.action


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({"date_of_birth": "1899-12-31"}, "out_of_range"),
        ({"date_of_birth": datetime.now(UTC).date().isoformat()}, "out_of_range"),
        ({"nationality_code": "ZZ"}, "invalid_reference"),
        ({"gender": "unknown"}, "invalid_choice"),
        ({"personal_email": "not an address"}, "invalid_format"),
        ({"home_address": "x" * 301}, "too_long"),
    ],
)
async def test_refuses_what_cant_be_right(
    profile: Profile, db_session: AsyncSession, changes: dict[str, Any], code: str
) -> None:
    refused = await profile.edit(version=0, **changes)
    assert error_code(refused) == (422, "validation_error")
    assert field_errors(refused) == {(next(iter(changes)), code)}
    assert await _stored(db_session, profile.employee_id) is None


async def test_they_go_with_a_record_entered_by_mistake(
    profile: Profile, hr: Caller, db_session: AsyncSession, profile_a: ProfileRecords
) -> None:
    """Nobody else's do."""
    colleague = Profile(profile.client, hr, profile_a.colleague_id)
    await colleague.edit(version=0, **PERSONAL)
    contacts = f"{EMPLOYEES}/{profile_a.employee_id}/emergency-contacts"
    contact = {"name": "Synthetic Friend", "relationship": "friend", "phone": "+20 100 000 0005"}
    added = await profile.client.post(contacts, headers=profile.headers, json=contact)
    assert added.status_code == 201, added.text
    assert (await profile.edit(version=0, **PERSONAL)).status_code == 200

    url = f"{EMPLOYEES}/{profile.employee_id}"
    assert (await profile.client.delete(url, headers=profile.headers)).status_code == 204
    assert await _stored(db_session, profile.employee_id) is None
    assert await _stored(db_session, profile_a.colleague_id) is not None
    left = await db_session.execute(select(EmergencyContact.id))
    assert profile_a.contact_id in left.scalars().all()
