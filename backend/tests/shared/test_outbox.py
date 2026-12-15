"""Declaring event types and handlers, and emitting events into the outbox (D-087)."""

import uuid

import pytest
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.request_context import request_id_var
from app.shared.models.outbox import OutboxEvent, OutboxStatus
from app.shared.services.outbox import (
    Event,
    EventRegistry,
    EventRegistryError,
    EventType,
    emit,
)


class WidgetCreated(BaseModel):
    code: str


class WidgetArchived(BaseModel):
    code: str


CREATED = EventType("tests.widget.created", WidgetCreated)
ARCHIVED = EventType("tests.widget.archived", WidgetArchived)


async def on_created(_: AsyncSession, __: Event[WidgetCreated]) -> None:
    return None


@pytest.mark.parametrize(
    "name", ["tests.widget", "tests.widget.created.again", "Tests.widget.created", "tests..created"]
)
def test_an_event_name_is_module_aggregate_verb(name: str) -> None:
    with pytest.raises(ValueError, match=r"<module>\.<aggregate>\.<verb>"):
        EventType(name, WidgetCreated)


def test_an_event_type_names_its_module_and_aggregate() -> None:
    assert CREATED.module_id == "tests"
    assert CREATED.aggregate_type == "tests.widget"


def test_a_module_declares_only_its_own_event_types() -> None:
    events = EventRegistry()
    with pytest.raises(EventRegistryError, match="outside module"):
        events.add_types("employees", CREATED)


def test_an_event_type_is_declared_once() -> None:
    events = EventRegistry()
    events.add_types("tests", CREATED)
    with pytest.raises(EventRegistryError, match="already registered"):
        events.add_types("tests", EventType("tests.widget.created", WidgetCreated))


def test_a_handler_needs_a_declared_event_type() -> None:
    events = EventRegistry()
    with pytest.raises(EventRegistryError, match="not registered"):
        events.add_handler(CREATED, on_created)
    events.add_types("tests", EventType("tests.widget.created", WidgetCreated))
    # The same name declared by another object is not the declared type.
    with pytest.raises(EventRegistryError, match="not registered"):
        events.add_handler(CREATED, on_created)


def test_a_handler_is_registered_once_per_event_type() -> None:
    events = EventRegistry()
    events.add_types("tests", CREATED)
    events.add_handler(CREATED, on_created)
    with pytest.raises(EventRegistryError, match="already registered"):
        events.add_handler(CREATED, on_created)
    assert events.handlers == {"tests.widget.created": [on_created]}


async def _stored(session: AsyncSession) -> list[OutboxEvent]:
    return list(await session.scalars(select(OutboxEvent).order_by(OutboxEvent.id)))


async def test_emit_stores_the_event_when_the_caller_commits(db_session: AsyncSession) -> None:
    aggregate_id, organization_id = uuid.uuid7(), uuid.uuid7()
    token = request_id_var.set("0193a1b2-0000-7000-8000-000000000001")
    try:
        event_id = await emit(
            db_session,
            CREATED,
            WidgetCreated(code="W-1"),
            aggregate_id=aggregate_id,
            organization_id=organization_id,
        )
    finally:
        request_id_var.reset(token)
    await db_session.commit()

    [event] = await _stored(db_session)
    assert event.id == event_id
    assert (event.event_type, event.aggregate_type) == ("tests.widget.created", "tests.widget")
    assert (event.aggregate_id, event.organization_id) == (aggregate_id, organization_id)
    assert event.payload == {"code": "W-1"}
    assert event.request_id == "0193a1b2-0000-7000-8000-000000000001"
    assert (event.status, event.attempts, event.dispatched_at) == (OutboxStatus.PENDING, 0, None)
    assert event.available_at == event.occurred_at


async def test_an_event_is_undone_with_the_change_it_describes(db_session: AsyncSession) -> None:
    await emit(
        db_session,
        CREATED,
        WidgetCreated(code="W-2"),
        aggregate_id=uuid.uuid7(),
        organization_id=None,
    )
    await db_session.rollback()
    assert await _stored(db_session) == []


async def test_emit_refuses_another_payload_model(db_session: AsyncSession) -> None:
    with pytest.raises(TypeError, match="needs a WidgetCreated payload"):
        await emit(
            db_session,
            CREATED,
            WidgetArchived(code="W-3"),
            aggregate_id=uuid.uuid7(),
            organization_id=None,
        )
