"""A user's email and push choices: `/me/notification-preferences` (D-091)."""

from typing import Any

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.notifications.tests.support import (
    MANDATORY,
    PLAIN,
    QUIET,
    Members,
    Switches,
    configure,
)
from tests.support.access import Caller
from tests.support.api import field_errors

PREFERENCES = "/api/v1/me/notification-preferences"
type Channels = dict[str, dict[str, Any]]


def _by_type(body: list[dict[str, Any]]) -> dict[str, Channels]:
    return {
        item["type_code"]: {channel["channel"]: channel for channel in item["channels"]}
        for item in body
    }


async def _preferences(client: httpx.AsyncClient, caller: Caller) -> dict[str, Channels]:
    response = await client.get(PREFERENCES, headers=caller.headers)
    assert response.status_code == 200, response.text
    return _by_type(response.json())


def _change(kind: Any, channel: str, enabled: bool) -> dict[str, Any]:
    return {"type_code": kind.code, "channel": channel, "enabled": enabled}


async def test_lists_every_type_with_what_is_available_and_chosen(
    client: httpx.AsyncClient, db_session: AsyncSession, members: Members
) -> None:
    """By default everything is on. Push is unavailable while its flag is off (Q-018)."""
    caller = await members.caller()
    response = await client.get(PREFERENCES, headers=caller.headers)
    codes = [item["type_code"] for item in response.json()]
    assert codes == sorted(codes)
    assert "approvals.task_assigned" in codes
    titles = {item["type_code"]: item["title"] for item in response.json()}
    assert titles["approvals.task_assigned"] == "A request is waiting for your approval"
    listed = _by_type(response.json())
    assert listed[PLAIN.code] == {
        "email": {"channel": "email", "enabled": True, "available": True, "locked": False},
        "push": {"channel": "push", "enabled": True, "available": False, "locked": False},
    }
    assert listed[MANDATORY.code]["email"]["locked"]
    assert not listed[QUIET.code]["email"]["available"]
    await configure(db_session, members.organization_id, PLAIN, email=False)
    await db_session.commit()
    assert not (await _preferences(client, caller))[PLAIN.code]["email"]["available"]


async def test_saves_changes_and_keeps_the_rest(
    client: httpx.AsyncClient, members: Members, switches: Switches
) -> None:
    switches.flags["notifications.push"] = True
    caller, colleague = await members.caller(), await members.caller()
    changes = [_change(PLAIN, "email", False), _change(QUIET, "push", False)]
    response = await client.put(PREFERENCES, headers=caller.headers, json={"changes": changes})
    assert response.status_code == 200, response.text
    saved = _by_type(response.json())
    assert not saved[PLAIN.code]["email"]["enabled"]
    assert saved[PLAIN.code]["push"]["enabled"]
    assert not saved[QUIET.code]["push"]["enabled"]
    assert await _preferences(client, caller) == saved
    # Choices are each account's own.
    assert (await _preferences(client, colleague))[PLAIN.code]["email"]["enabled"]
    back = {"changes": [_change(PLAIN, "email", True)]}
    again = _by_type((await client.put(PREFERENCES, headers=caller.headers, json=back)).json())
    assert again[PLAIN.code]["email"]["enabled"]
    assert not again[QUIET.code]["push"]["enabled"]


async def test_the_last_of_repeated_changes_wins(
    client: httpx.AsyncClient, members: Members
) -> None:
    caller = await members.caller()
    changes = [_change(PLAIN, "email", False), _change(PLAIN, "email", True)]
    response = await client.put(PREFERENCES, headers=caller.headers, json={"changes": changes})
    assert _by_type(response.json())[PLAIN.code]["email"]["enabled"]


async def test_refuses_unknown_types_and_turning_off_a_mandatory_one(
    client: httpx.AsyncClient, members: Members
) -> None:
    caller = await members.caller()
    changes = [
        _change(PLAIN, "email", False),
        {"type_code": "tests.unknown", "channel": "email", "enabled": True},
        _change(MANDATORY, "push", False),
        _change(MANDATORY, "email", True),
    ]
    response = await client.put(PREFERENCES, headers=caller.headers, json={"changes": changes})
    assert response.status_code == 422
    assert field_errors(response) == {
        ("changes.1.type_code", "invalid_choice"),
        ("changes.2.enabled", "invalid_choice"),
    }
    # Nothing is saved when anything is refused.
    assert (await _preferences(client, caller))[PLAIN.code]["email"]["enabled"]
    malformed: list[list[dict[str, Any]]] = [[], [_change(PLAIN, "sms", False)]]
    for changes in malformed:
        refused = await client.put(PREFERENCES, headers=caller.headers, json={"changes": changes})
        assert refused.status_code == 422
