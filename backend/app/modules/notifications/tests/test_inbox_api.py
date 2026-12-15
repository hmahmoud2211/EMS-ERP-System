"""A user's own notifications: `/notifications` (API_CONVENTIONS §4, D-091)."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.notifications.models import Notification
from app.modules.notifications.tests.support import (
    REFERENCE,
    Members,
    Switches,
    notification,
)
from app.shared.services.notification_types import Priority
from tests.support.access import Caller
from tests.support.api import error_code

NOTIFICATIONS = "/api/v1/notifications"
UNREAD = f"{NOTIFICATIONS}/unread-count"
READ_ALL = f"{NOTIFICATIONS}/actions/read-all"
APPROVED = "approvals.request_approved"
NOW = datetime.now(UTC)


def _read(notification_id: uuid.UUID) -> str:
    return f"{NOTIFICATIONS}/{notification_id}/actions/read"


async def _list(client: httpx.AsyncClient, caller: Caller, **params: Any) -> list[dict[str, Any]]:
    response = await client.get(NOTIFICATIONS, headers=caller.headers, params=params)
    assert response.status_code == 200, response.text
    items: list[dict[str, Any]] = response.json()["items"]
    return items


async def _unread(client: httpx.AsyncClient, caller: Caller) -> int:
    count: int = (await client.get(UNREAD, headers=caller.headers)).json()["unread"]
    return count


async def test_lists_the_callers_own_in_the_active_organization_newest_first(
    client: httpx.AsyncClient, db_session: AsyncSession, members: Members, others: Members
) -> None:
    caller, colleague = await members.caller(), await members.caller()
    here, there = members.organization_id, others.organization_id
    await others.factories.employees.placed_in(db_session, others.records, user_id=caller.user_id)
    older = await notification(
        db_session, here, caller.user_id, created_at=NOW - timedelta(hours=1)
    )
    newer = await notification(db_session, here, caller.user_id, created_at=NOW)
    elsewhere = await notification(db_session, there, caller.user_id)
    await notification(db_session, here, colleague.user_id)
    ids = [uuid.UUID(item["id"]) for item in await _list(client, caller)]
    assert ids == [newer.id, older.id]
    there_ids = [item["id"] for item in await _list(client, Caller(caller.user_id, there))]
    assert there_ids == [str(elsewhere.id)]
    assert await _unread(client, caller) == 2


async def test_shows_the_text_in_the_readers_language(
    client: httpx.AsyncClient, db_session: AsyncSession, members: Members
) -> None:
    caller, request_id = await members.caller(), uuid.uuid7()
    row = await notification(
        db_session,
        members.organization_id,
        caller.user_id,
        type_code=APPROVED,
        entity_type="approvals.generic_request",
        entity_id=request_id,
        link=f"/requests/{request_id}",
        priority=Priority.HIGH,
    )
    (item,) = await _list(client, caller)
    created_at = item.pop("created_at")
    assert datetime.fromisoformat(created_at) == row.created_at
    # The stored values reach the client only inside the text.
    assert item == {
        "id": str(row.id),
        "type_code": APPROVED,
        "title": "Request approved",
        "body": f"{REFERENCE} was approved.",
        "entity_type": "approvals.generic_request",
        "entity_id": str(request_id),
        "link": f"/requests/{request_id}",
        "priority": "high",
        "read_at": None,
    }
    arabic = await client.get(NOTIFICATIONS, headers=caller.headers | {"Accept-Language": "ar"})
    (item,) = arabic.json()["items"]
    assert (item["title"], item["body"]) == (
        "تم اعتماد الطلب",
        f"تم اعتماد الطلب {REFERENCE}.",
    )


async def test_a_type_no_longer_installed_reads_as_a_plain_notification(
    client: httpx.AsyncClient, db_session: AsyncSession, members: Members
) -> None:
    caller = await members.caller()
    await notification(
        db_session, members.organization_id, caller.user_id, type_code="retired.old_type"
    )
    (item,) = await _list(client, caller)
    assert (item["title"], item["body"]) == ("Notification", "Open the app to see it.")


async def test_filters_unread_and_what_came_after(
    client: httpx.AsyncClient, db_session: AsyncSession, members: Members
) -> None:
    caller, organization_id = await members.caller(), members.organization_id
    seen = await notification(
        db_session,
        organization_id,
        caller.user_id,
        created_at=NOW - timedelta(hours=2),
        read_at=NOW,
    )
    missed = await notification(
        db_session, organization_id, caller.user_id, created_at=NOW, type_code=APPROVED
    )

    def ids(items: list[dict[str, Any]]) -> list[str]:
        return [item["id"] for item in items]

    assert ids(await _list(client, caller, read_at__isnull="true")) == [str(missed.id)]
    assert ids(await _list(client, caller, read_at__isnull="false")) == [str(seen.id)]
    # What the app asks after its live socket reconnects (API_CONVENTIONS §14).
    since = (NOW - timedelta(hours=1)).isoformat()
    assert ids(await _list(client, caller, created_at__gt=since)) == [str(missed.id)]
    assert ids(await _list(client, caller, type_code=APPROVED)) == [str(missed.id)]
    refused = await client.get(NOTIFICATIONS, headers=caller.headers, params={"params": "x"})
    assert refused.status_code == 400


async def test_reading_one_is_remembered_once(
    client: httpx.AsyncClient, db_session: AsyncSession, members: Members
) -> None:
    caller = await members.caller()
    row = await notification(db_session, members.organization_id, caller.user_id)
    await notification(db_session, members.organization_id, caller.user_id)
    first = await client.post(_read(row.id), headers=caller.headers)
    assert first.status_code == 200
    assert first.json()["read_at"] is not None
    again = await client.post(_read(row.id), headers=caller.headers)
    assert again.json()["read_at"] == first.json()["read_at"]
    assert await _unread(client, caller) == 1


async def test_someone_elses_notification_looks_missing(
    client: httpx.AsyncClient, db_session: AsyncSession, members: Members, others: Members
) -> None:
    caller, colleague = await members.caller(), await members.caller()
    theirs = await notification(db_session, members.organization_id, colleague.user_id)
    elsewhere = await notification(db_session, others.organization_id, caller.user_id)
    for row in (theirs, elsewhere):
        response = await client.post(_read(row.id), headers=caller.headers)
        assert error_code(response) == (404, "not_found")
    for row_id in (theirs.id, elsewhere.id):
        unread = await db_session.get_one(Notification, row_id, populate_existing=True)
        assert unread.read_at is None


async def test_reading_all_marks_only_the_callers_here(
    client: httpx.AsyncClient, db_session: AsyncSession, members: Members, others: Members
) -> None:
    caller, colleague = await members.caller(), await members.caller()
    here = members.organization_id
    for _ in range(2):
        await notification(db_session, here, caller.user_id)
    read = await notification(db_session, here, caller.user_id, read_at=NOW - timedelta(days=1))
    untouched = [
        await notification(db_session, here, colleague.user_id),
        await notification(db_session, others.organization_id, caller.user_id),
    ]
    response = await client.post(READ_ALL, headers=caller.headers)
    assert response.json() == {"marked": 2}
    assert await _unread(client, caller) == 0
    again = await client.post(READ_ALL, headers=caller.headers)
    assert again.json() == {"marked": 0}
    kept = await db_session.get_one(Notification, read.id, populate_existing=True)
    assert kept.read_at == NOW - timedelta(days=1)
    for made in untouched:
        unread = await db_session.get_one(Notification, made.id, populate_existing=True)
        assert unread.read_at is None


async def test_a_switched_off_module_hides_the_notifications(
    client: httpx.AsyncClient, members: Members, switches: Switches
) -> None:
    caller = await members.caller()
    switches.off.add(members.organization_id)
    response = await client.get(NOTIFICATIONS, headers=caller.headers)
    assert error_code(response) == (403, "module_disabled")
