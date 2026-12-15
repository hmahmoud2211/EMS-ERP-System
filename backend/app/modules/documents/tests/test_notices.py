"""Whom the module's jobs tell, and what (D-091, D-092)."""

import string
import uuid
from collections.abc import Awaitable, Callable
from datetime import UTC, date, datetime
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.i18n import SUPPORTED_LOCALES, has_message, translate
from app.modules.access.tests.factories import AccessFactories, assign
from app.modules.approvals.tests.support import Person
from app.modules.documents.enums import DocumentStatus, RetentionAction
from app.modules.documents.events import (
    EXPIRING,
    RETENTION_ENDED,
    DocumentExpiring,
    RetentionEnded,
)
from app.modules.documents.permissions import RETENTION_MANAGE
from app.modules.documents.services.expiry import remind_of_expiry
from app.modules.documents.tests.support import Library
from app.modules.notifications.models import Notification
from app.modules.users.interface import User, UserStatus
from app.shared.registries import ModuleRegistry
from app.shared.services.jobs import JobContext
from app.shared.services.notification_types import NotificationMessage, Priority
from app.shared.services.scope import DataScope
from tests.support.events import event_of
from tests.support.jobs import dispatch

TODAY = date(2026, 12, 15)
APPLIED = datetime(2026, 12, 15, 3, tzinfo=UTC)
CODES = {
    RetentionAction.REVIEW: "documents.retention_review",
    RetentionAction.ARCHIVE: "documents.retention_archived",
    RetentionAction.DELETE: "documents.retention_deletion",
}
type Told = Callable[[uuid.UUID], Awaitable[NotificationMessage | None]]


@pytest.fixture
def expiring(library: Library, registry: ModuleRegistry) -> Told:
    """What `documents.expiring` says of a document that expires today."""

    async def described(document_id: uuid.UUID) -> NotificationMessage | None:
        payload = DocumentExpiring(document_id=document_id, expires_on=TODAY)
        event = event_of(EXPIRING, payload, organization_id=library.organization_id)
        return await registry.notifications.types["documents.expiring"].describe(
            library.session, event
        )

    return described


async def retention_manager(library: Library, factories: AccessFactories) -> Person:
    person = await library.person()
    role = await factories.roles.custom(
        library.session, library.organization_id, {RETENTION_MANAGE: DataScope.ORGANIZATION}
    )
    await assign(library.session, person.user_id, role.id, library.organization_id)
    return person


async def test_an_expiring_document_tells_its_owner(library: Library, expiring: Told) -> None:
    owner = await library.person()
    document_id = await library.document(owner, expires_on=TODAY, number="DOC-2026-00042")
    message = await expiring(document_id)
    assert message is not None
    assert message.recipient_user_ids == {owner.user_id}
    assert message.params == {"number": "DOC-2026-00042", "date": "2026-12-15"}
    assert (message.entity_type, message.entity_id) == ("documents.document", document_id)


@pytest.mark.parametrize(
    "change",
    [{"expires_on": date(2027, 12, 15)}, {"expires_on": None}, {"status": DocumentStatus.ARCHIVED}],
    ids=["renewed", "no date", "archived"],
)
async def test_what_is_out_of_date_tells_nobody(
    library: Library, expiring: Told, change: dict[str, Any]
) -> None:
    values = {"expires_on": TODAY} | change
    assert await expiring(await library.document(await library.person(), **values)) is None


async def test_a_deleted_document_tells_nobody(expiring: Told) -> None:
    assert await expiring(uuid.uuid7()) is None


@pytest.mark.parametrize("owner_is", ["suspended", "elsewhere"])
async def test_without_its_owner_the_retention_managers_are_told(
    library: Library,
    elsewhere: Library,
    factories: AccessFactories,
    expiring: Told,
    owner_is: str,
) -> None:
    """The owner's account is closed, or belongs to another company of the group now."""
    manager = await retention_manager(library, factories)
    owner = await (elsewhere if owner_is == "elsewhere" else library).person()
    if owner_is == "suspended":
        (await library.session.get_one(User, owner.user_id)).status = UserStatus.SUSPENDED
    message = await expiring(await library.document(owner, expires_on=TODAY))
    assert message is not None
    assert message.recipient_user_ids == {manager.user_id}


@pytest.mark.parametrize("action", list(RetentionAction))
async def test_the_end_of_a_period_is_told_by_what_was_done(
    library: Library, registry: ModuleRegistry, action: RetentionAction
) -> None:
    owner = await library.person()
    document_id = await library.document(
        owner, number="DOC-2026-00007", retention_applied_at=APPLIED
    )
    payload = RetentionEnded(document_id=document_id, action=action)
    event = event_of(RETENTION_ENDED, payload, organization_id=library.organization_id)
    said = {}
    for code in CODES.values():
        kind = registry.notifications.types[code]
        message = await kind.describe(library.session, event)
        if message is not None:
            said[code] = message
    assert list(said) == [CODES[action]]
    message = said[CODES[action]]
    assert message.recipient_user_ids == {owner.user_id}
    # Thirty days' notice before anything is deleted.
    dated = {"date": "2027-01-14"} if action is RetentionAction.DELETE else {}
    assert message.params == {"number": "DOC-2026-00007"} | dated
    kind = registry.notifications.types[CODES[action]]
    urgent = action is RetentionAction.DELETE
    assert kind.priority is (Priority.HIGH if urgent else Priority.NORMAL)
    assert kind.link_for(message) == f"/documents/{document_id}"


async def test_a_policy_changed_meanwhile_tells_nobody(
    library: Library, registry: ModuleRegistry
) -> None:
    document_id = await library.document(await library.person())
    payload = RetentionEnded(document_id=document_id, action=RetentionAction.DELETE)
    event = event_of(RETENTION_ENDED, payload, organization_id=library.organization_id)
    kind = registry.notifications.types[CODES[RetentionAction.DELETE]]
    assert await kind.describe(library.session, event) is None


async def test_a_reminder_reaches_the_owners_notifications(
    library: Library, registry: ModuleRegistry, jobs: JobContext, db_session: AsyncSession
) -> None:
    """From the job, through the outbox, to the app."""
    owner = await library.person()
    document_id = await library.document(owner, expires_on=TODAY, title="Secret title")
    await remind_of_expiry(jobs, TODAY)
    await dispatch(db_session, registry)
    statement = select(Notification).where(Notification.entity_id == document_id)
    (notification,) = (await db_session.execute(statement)).scalars()
    assert notification.recipient_user_id == owner.user_id
    assert notification.link == f"/documents/{document_id}"
    assert "Secret" not in str(notification.params)


@pytest.mark.parametrize("locale", sorted(SUPPORTED_LOCALES))
def test_every_type_has_its_texts_and_the_preview_names_nothing(
    registry: ModuleRegistry, locale: str
) -> None:
    own = [k for k in registry.notifications.types.values() if k.module_id == "documents"]
    assert {kind.code for kind in own} == {"documents.expiring", *CODES.values()}
    for kind in own:
        for part in ("title", "body", "preview"):
            assert has_message(kind.text_key(part), locale), kind.text_key(part)
        dated = kind.code in {"documents.expiring", CODES[RetentionAction.DELETE]}
        body = translate(kind.text_key("body"), locale)
        assert _placeholders(body) == {"number"} | ({"date"} if dated else set())
        # Email and push carry the preview (requirements §22).
        assert _placeholders(translate(kind.text_key("preview"), locale)) == set()


def _placeholders(text: str) -> set[str]:
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}
