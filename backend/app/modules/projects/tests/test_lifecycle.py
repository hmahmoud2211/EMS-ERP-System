"""What becomes of a project (D-135, BUSINESS_WORKFLOWS §9)."""

from datetime import timedelta

import httpx
import pytest

from app.modules.projects.enums import PROJECT, ProjectStatus
from app.modules.projects.tests.support import Delivery, act, today
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

REASON = {"reason": "Synthetic reason"}
ACTIONS = ("start", "hold", "resume", "complete", "close", "cancel")


async def test_runs_from_planning_to_closed(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    project_id = await delivery.project(await delivery.person())
    started_on = (today() - timedelta(days=3)).isoformat()
    steps: tuple[tuple[str, dict[str, str], str], ...] = (
        ("start", {"on": started_on}, "active"),
        ("hold", REASON, "on_hold"),
        ("resume", {}, "active"),
        ("complete", {}, "completed"),
        ("close", {}, "closed"),
    )
    for action, body, status in steps:
        response = await act(client, delivery, manager, project_id, action, **body)
        assert response.status_code == 200, response.text
        read = response.json()
        assert read["status"] == status
        assert read["status_reason"] == (REASON["reason"] if status == "on_hold" else None)
        assert (await delivery.account(project_id))[2] is (status != "closed")
    assert (read["started_on"], read["completed_on"], read["closed_on"]) == (
        started_on,
        today().isoformat(),
        today().isoformat(),
    )
    assert (read["completion_percent"], read["can_update"]) == (100, False)


@pytest.mark.parametrize("status", list(ProjectStatus))
async def test_only_what_follows_is_allowed(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller, status: ProjectStatus
) -> None:
    owner = await delivery.person()
    refused = [each for each in ACTIONS if each not in PROJECT.actions(status)]
    project_id = await delivery.project(owner, status)
    for action in refused:
        body = REASON if action in {"hold", "cancel"} else {}
        response = await act(client, delivery, manager, project_id, action, **body)
        assert error_code(response) == (409, "invalid_state_transition"), action


async def test_cancelling_keeps_why_and_retires_the_account(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    project_id = await delivery.project(await delivery.person(), ProjectStatus.ON_HOLD)
    response = await act(client, delivery, manager, project_id, "cancel", reason="No budget")
    assert response.status_code == 200, response.text
    assert (response.json()["status"], response.json()["status_reason"]) == (
        "cancelled",
        "No budget",
    )
    assert not (await delivery.account(project_id))[2]


async def test_days_are_past_and_in_order(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    owner = await delivery.person()
    planned = await delivery.project(owner)
    active = await delivery.project(owner, ProjectStatus.ACTIVE)
    tomorrow = (today() + timedelta(days=1)).isoformat()
    before_it_started = (today() - timedelta(days=6)).isoformat()
    for project_id, action, day in (
        (planned, "start", tomorrow),
        (active, "complete", before_it_started),
    ):
        response = await act(client, delivery, manager, project_id, action, on=day)
        assert field_errors(response) == {("on", "out_of_range")}
