"""Notification types: their declaration, the registry, and app links (D-091)."""

import uuid
from collections.abc import Sequence
from typing import Any

import pytest
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import build_registry
from app.shared.services.app_links import check_link, link_to
from app.shared.services.notification_types import (
    NotificationMessage,
    NotificationRegistry,
    NotificationRegistryError,
    NotificationType,
)
from app.shared.services.outbox import Event, EventType
from tests.support.events import event_of


class WidgetMade(BaseModel):
    widget_id: uuid.UUID


MADE = EventType("tests.widget.made", WidgetMade)
SCRAPPED = EventType("tests.widget.scrapped", WidgetMade)


async def _nobody(_: AsyncSession, __: Event[WidgetMade]) -> NotificationMessage | None:
    return None


def _type(code: str = "tests.widget_made", event: Any = MADE, **options: Any) -> Any:
    return NotificationType(code, event, _nobody, **options)


@pytest.mark.parametrize("link", ["/requests", "/requests/tasks/{id}", "/a/{id}/history"])
def test_an_app_link_is_a_plain_route(link: str) -> None:
    check_link(link, "Synthetic")
    assert _type(link=link).link == link


@pytest.mark.parametrize(
    "link",
    [
        "requests",
        "https://example.test/x",
        "//example.test",
        "/requests?next=/admin",
        "/requests/{name}",
        "/{id}",
        "/requests/{id}/{id}",
        "/requests/../admin",
        "/requests/",
        "",
    ],
)
def test_anything_else_is_refused(link: str) -> None:
    with pytest.raises(ValueError, match="invalid app link"):
        _type(link=link)


def test_a_link_opens_the_record() -> None:
    record_id = uuid.uuid7()
    assert link_to("/widgets/{id}", record_id) == f"/widgets/{record_id}"
    assert link_to("/widgets", None) == "/widgets"
    assert link_to("/widgets/{id}", None) is None
    assert link_to(None, record_id) is None


def test_the_message_may_name_its_own_link() -> None:
    record_id = uuid.uuid7()
    kind = _type(link="/widgets/{id}")
    plain = NotificationMessage(frozenset(), entity_id=record_id)
    own = NotificationMessage(frozenset(), entity_id=record_id, link="/gadgets/{id}")
    assert kind.link_for(plain) == f"/widgets/{record_id}"
    assert kind.link_for(own) == f"/gadgets/{record_id}"
    assert _type().link_for(plain) is None


@pytest.mark.parametrize("code", ["widget", "tests.widget.made", "Tests.widget", "tests.Made", ""])
def test_a_code_is_module_dot_name(code: str) -> None:
    with pytest.raises(ValueError, match="<module>"):
        _type(code)


def test_a_types_texts_are_in_its_modules_catalog() -> None:
    assert _type().text_key("title") == "notifications.tests.widget_made.title"


def test_a_type_is_declared_once_and_only_by_its_module() -> None:
    registry = NotificationRegistry()
    registry.add_types("tests", _type())
    with pytest.raises(NotificationRegistryError, match="already registered"):
        registry.add_types("tests", _type())
    with pytest.raises(NotificationRegistryError, match="outside module"):
        registry.add_types("other", _type("tests.widget_lost"))


def test_the_registry_names_each_new_event_once() -> None:
    registry = NotificationRegistry()
    first = registry.add_types("tests", _type(), _type("tests.widget_seen"))
    assert first == [MADE]
    later = registry.add_types(
        "tests", _type("tests.widget_counted"), _type("tests.widget_lost", SCRAPPED)
    )
    assert later == [SCRAPPED]
    codes = [kind.code for kind in registry.for_event(MADE.name)]
    assert codes == ["tests.widget_made", "tests.widget_seen", "tests.widget_counted"]


async def test_an_event_reaches_the_sink_once_with_every_type(db_session: AsyncSession) -> None:
    """Several types of one event subscribe to it once, so the sink runs once."""
    registry = build_registry(module_ids=())
    registry.events.add_types("tests", MADE)
    received: list[tuple[str, list[str]]] = []

    async def sink(
        _: AsyncSession, event: Event[Any], types: Sequence[NotificationType[Any]]
    ) -> None:
        received.append((event.type, [kind.code for kind in types]))

    registry.add_notification_types("tests", _type(), _type("tests.widget_seen"))
    registry.add_notification_types("tests", _type("tests.widget_counted"))
    registry.set_notification_sink(sink)
    event = event_of(MADE, WidgetMade(widget_id=uuid.uuid7()), organization_id=uuid.uuid7())
    for handler in registry.events.handlers[MADE.name]:
        await handler(db_session, event)
    codes = ["tests.widget_made", "tests.widget_seen", "tests.widget_counted"]
    assert received == [(MADE.name, codes)]


async def test_without_the_module_nothing_is_recorded(db_session: AsyncSession) -> None:
    registry = build_registry(module_ids=())
    registry.events.add_types("tests", MADE)
    registry.add_notification_types("tests", _type())
    event = event_of(MADE, WidgetMade(widget_id=uuid.uuid7()), organization_id=uuid.uuid7())
    (handler,) = registry.events.handlers[MADE.name]
    await handler(db_session, event)
