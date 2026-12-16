"""`Idempotency-Key` through the HTTP stack (API_CONVENTIONS §9, D-030, D-087).

The app runs with its real session dependency, so a keyed request commits for real in the
transaction its middleware opened. Each test uses its own callers and record codes, and the fixture
deletes what they created.
"""

import hashlib
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Annotated

import httpx
import pytest
from fastapi import APIRouter, Depends, Request, Response, status
from pydantic import BaseModel
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.core.config import Settings
from app.core.database import DbSession
from app.core.exceptions import AppError, ErrorCode
from app.core.idempotency import idempotency_unsupported, require_idempotency_key
from app.core.permissions import (
    AccessContext,
    PermissionDefinition,
    public_access,
    require_authenticated,
    require_permission,
)
from app.core.security import Principal
from app.main import build_registry, create_app
from app.shared.models.audit import AuditEvent
from app.shared.models.idempotency import IdempotencyKey
from app.shared.services import email as email_service
from app.shared.services import idempotency
from app.shared.services.email import Email, Emails, Mailer
from app.shared.services.encryption import secret_box_for
from tests.support.access import TEST_USER_HEADER, Caller, GrantTable, caller_with
from tests.support.http import running_client
from tests.support.models import AuditedItem, FixtureParent

CREATE = "probes.widgets.create"
CanCreate = Annotated[AccessContext, Depends(require_permission(CREATE))]
router = APIRouter(prefix="/probes")


class WidgetCreate(BaseModel):
    code: str


class WidgetRead(BaseModel):
    id: uuid.UUID
    code: str


async def _add(session: AsyncSession, code: str) -> FixtureParent:
    widget = FixtureParent(code=code)
    session.add(widget)
    await session.commit()
    return widget


@router.post("/widgets", name="probes_create_widget", status_code=status.HTTP_201_CREATED)
async def create_widget(
    payload: WidgetCreate, session: DbSession, _: CanCreate, response: Response
) -> WidgetRead:
    widget = await _add(session, payload.code)
    response.headers["Location"] = f"/api/v1/probes/widgets/{widget.id}"
    return WidgetRead(id=widget.id, code=widget.code)


@router.get("/widgets", name="probes_list_widgets")
async def list_widgets(_: CanCreate) -> dict[str, bool]:
    return {"ok": True}


@router.post("/pings", name="probes_ping", status_code=status.HTTP_204_NO_CONTENT)
async def ping(payload: WidgetCreate, session: DbSession, _: CanCreate) -> None:
    await _add(session, payload.code)


@router.post("/failures", name="probes_fail")
async def fail(payload: WidgetCreate, session: DbSession, _: CanCreate) -> None:
    """Keeps a record, then answers 4xx, like a failed sign-in."""
    await _add(session, f"{payload.code}-{uuid.uuid7().hex[-6:]}")
    raise AppError(ErrorCode.BUSINESS_RULE_VIOLATION)


@router.post(
    "/required",
    name="probes_create_required",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_idempotency_key)],
)
async def create_required(payload: WidgetCreate, session: DbSession, _: CanCreate) -> WidgetRead:
    widget = await _add(session, payload.code)
    return WidgetRead(id=widget.id, code=widget.code)


@router.post(
    "/unsupported",
    name="probes_create_unsupported",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(idempotency_unsupported)],
)
async def create_unsupported(payload: WidgetCreate, session: DbSession, _: CanCreate) -> None:
    await _add(session, f"{payload.code}-{uuid.uuid7().hex[-6:]}")


@router.post(
    "/public",
    name="probes_create_public",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(public_access)],
)
async def create_public(payload: WidgetCreate, session: DbSession) -> None:
    await _add(session, f"{payload.code}-{uuid.uuid7().hex[-6:]}")


@router.post("/mine", name="probes_create_mine", status_code=status.HTTP_201_CREATED)
async def create_mine(
    payload: WidgetCreate,
    session: DbSession,
    _: Annotated[Principal, Depends(require_authenticated)],
) -> WidgetRead:
    widget = await _add(session, payload.code)
    return WidgetRead(id=widget.id, code=widget.code)


@router.post("/audited", name="probes_create_audited", status_code=status.HTTP_201_CREATED)
async def create_audited(
    payload: WidgetCreate, session: DbSession, access: CanCreate
) -> WidgetRead:
    """An audited record, in the organization's own audit chain."""
    item = AuditedItem(
        organization_id=access.organization_id, name=payload.code, amount=Decimal("1.0000")
    )
    session.add(item)
    await session.commit()
    return WidgetRead(id=item.id, code=item.name)


class NotifiedCreate(WidgetCreate):
    fail: bool = False


@router.post("/notified", name="probes_create_notified", status_code=status.HTTP_201_CREATED)
async def create_notified(
    payload: NotifiedCreate, session: DbSession, _: CanCreate, emails: Emails
) -> None:
    """Queues an email, as the account routes do, then adds a widget or fails."""
    emails.queue(Email("probe@ems-demo.example", "en", payload.code, ("Synthetic.",)))
    await _add(session, payload.code)
    if payload.fail:
        raise AppError(ErrorCode.BUSINESS_RULE_VIOLATION)


async def _authenticate(request: Request, _: AsyncSession) -> Principal | None:
    """Like the test header authenticator, but writes nothing: these requests commit for real."""
    value = request.headers.get(TEST_USER_HEADER)
    return (
        Principal(user_id=uuid.UUID(value), authenticated_at=datetime.now(UTC)) if value else None
    )


class Probe:
    """A caller allowed to create widgets, a fresh code prefix, and the rows to delete."""

    def __init__(self, grants: GrantTable) -> None:
        self.grants = grants
        self.organization_id = uuid.uuid7()
        self.prefix = f"I{uuid.uuid7().hex[-8:]}"
        self.callers: list[Caller] = []

    def caller(self) -> Caller:
        caller = caller_with(self.grants, self.organization_id, CREATE)
        self.callers.append(caller)
        return caller

    def code(self, suffix: str) -> str:
        return f"{self.prefix}-{suffix}"


@pytest.fixture
async def probe(db_engine: AsyncEngine) -> AsyncIterator[Probe]:
    probe = Probe(GrantTable())
    yield probe
    async with AsyncSession(db_engine) as session:
        users = [caller.user_id for caller in probe.callers]
        await session.execute(delete(IdempotencyKey).where(IdempotencyKey.user_id.in_(users)))
        await session.execute(
            delete(FixtureParent).where(FixtureParent.code.startswith(probe.prefix))
        )
        # Its audit events stay: the trail is append-only, and the chain is this test's own.
        await session.execute(
            delete(AuditedItem).where(AuditedItem.organization_id == probe.organization_id)
        )
        await session.commit()


@pytest.fixture
async def client(settings: Settings, probe: Probe) -> AsyncIterator[httpx.AsyncClient]:
    registry = build_registry(module_ids=())
    registry.add_permissions("probes", PermissionDefinition(CREATE))
    registry.set_authenticator(_authenticate)
    registry.permission_resolver = probe.grants.resolve
    registry.add_router(router)
    async with running_client(create_app(settings, registry, configure_logging=False)) as client:
        yield client


@pytest.fixture
def sent(monkeypatch: pytest.MonkeyPatch, db_engine: AsyncEngine, probe: Probe) -> list[Sent]:
    """Each email the requests send, with the widgets committed when it went out."""
    sent: list[Sent] = []

    async def record(_: Mailer, email: Email) -> None:
        sent.append((email.subject, await _widgets(db_engine, probe)))

    monkeypatch.setattr(email_service, "_send_quietly", record)
    return sent


# An email's subject, and the widget codes committed when it was sent.
type Sent = tuple[str, list[str]]


def _keyed(caller: Caller, key: uuid.UUID | str) -> dict[str, str]:
    return {**caller.headers, "Idempotency-Key": str(key)}


async def _widgets(engine: AsyncEngine, probe: Probe) -> list[str]:
    async with AsyncSession(engine) as session:
        statement = select(FixtureParent.code).where(FixtureParent.code.startswith(probe.prefix))
        return sorted(await session.scalars(statement))


async def _stored_keys(engine: AsyncEngine, caller: Caller) -> list[IdempotencyKey]:
    async with AsyncSession(engine) as session:
        statement = select(IdempotencyKey).where(IdempotencyKey.user_id == caller.user_id)
        return list(await session.scalars(statement))


def _error(response: httpx.Response) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]


async def test_a_repeated_create_runs_once_and_is_replayed(
    client: httpx.AsyncClient, probe: Probe, db_engine: AsyncEngine
) -> None:
    caller, key = probe.caller(), uuid.uuid4()
    body = {"code": probe.code("A")}

    first = await client.post("/api/v1/probes/widgets", json=body, headers=_keyed(caller, key))
    again = await client.post("/api/v1/probes/widgets", json=body, headers=_keyed(caller, key))

    assert (first.status_code, again.status_code) == (201, 201)
    assert again.json() == first.json()
    assert again.headers["location"] == first.headers["location"]
    assert "idempotent-replayed" not in first.headers
    assert again.headers["idempotent-replayed"] == "true"
    assert await _widgets(db_engine, probe) == [probe.code("A")]
    [stored] = await _stored_keys(db_engine, caller)
    assert (stored.endpoint, stored.key, stored.response_status) == (
        "POST /api/v1/probes/widgets",
        key,
        201,
    )
    assert stored.response_headers == {"location": first.headers["location"]}
    lifetime = stored.expires_at - stored.created_at
    assert lifetime == timedelta(hours=24)


async def test_what_is_kept_of_the_request_cant_be_guessed_without_a_key(
    client: httpx.AsyncClient, probe: Probe, db_engine: AsyncEngine, settings: Settings
) -> None:
    """A body may hold a national ID (D-100): whoever reads the table can't try numbers on it."""
    caller, url = probe.caller(), "/api/v1/probes/widgets"
    body = f'{{"code": "{probe.code("H")}"}}'.encode()
    headers = _keyed(caller, uuid.uuid4()) | {"Content-Type": "application/json"}
    assert (await client.post(url, content=body, headers=headers)).status_code == 201

    [stored] = await _stored_keys(db_engine, caller)
    identity = idempotency.request_identity("POST", url, "", str(caller.organization_id), body)
    assert secret_box_for(settings).is_hash_of(stored.request_hash, identity)
    assert stored.request_hash != hashlib.sha256(identity).digest()


async def test_the_same_key_with_another_body_is_a_conflict(
    client: httpx.AsyncClient, probe: Probe, db_engine: AsyncEngine
) -> None:
    caller, key = probe.caller(), uuid.uuid4()
    url = "/api/v1/probes/widgets"
    await client.post(url, json={"code": probe.code("B")}, headers=_keyed(caller, key))

    other = await client.post(url, json={"code": probe.code("C")}, headers=_keyed(caller, key))

    assert _error(other) == (409, "idempotency_conflict")
    assert await _widgets(db_engine, probe) == [probe.code("B")]


async def test_a_key_belongs_to_one_user_and_one_route(
    client: httpx.AsyncClient, probe: Probe, db_engine: AsyncEngine
) -> None:
    first, second, key = probe.caller(), probe.caller(), uuid.uuid4()
    await client.post(
        "/api/v1/probes/widgets", json={"code": probe.code("D")}, headers=_keyed(first, key)
    )

    by_another_user = await client.post(
        "/api/v1/probes/widgets", json={"code": probe.code("E")}, headers=_keyed(second, key)
    )
    on_another_route = await client.post(
        "/api/v1/probes/mine", json={"code": probe.code("F")}, headers=_keyed(first, key)
    )

    assert (by_another_user.status_code, on_another_route.status_code) == (201, 201)
    assert "idempotent-replayed" not in on_another_route.headers
    assert await _widgets(db_engine, probe) == [probe.code(s) for s in "DEF"]
    endpoints = {stored.endpoint for stored in await _stored_keys(db_engine, first)}
    assert endpoints == {"POST /api/v1/probes/widgets", "POST /api/v1/probes/mine"}


async def test_a_self_service_route_replays_too(
    client: httpx.AsyncClient, probe: Probe, db_engine: AsyncEngine
) -> None:
    caller, key = probe.caller(), uuid.uuid4()
    body = {"code": probe.code("G")}
    first = await client.post("/api/v1/probes/mine", json=body, headers=_keyed(caller, key))
    again = await client.post("/api/v1/probes/mine", json=body, headers=_keyed(caller, key))

    assert again.json() == first.json()
    assert again.headers["idempotent-replayed"] == "true"
    assert await _widgets(db_engine, probe) == [probe.code("G")]


async def test_a_204_is_replayed_without_a_body(
    client: httpx.AsyncClient, probe: Probe, db_engine: AsyncEngine
) -> None:
    caller, key = probe.caller(), uuid.uuid4()
    body = {"code": probe.code("H")}
    first = await client.post("/api/v1/probes/pings", json=body, headers=_keyed(caller, key))
    again = await client.post("/api/v1/probes/pings", json=body, headers=_keyed(caller, key))

    assert (first.status_code, again.status_code) == (204, 204)
    assert again.content == b""
    assert again.headers["idempotent-replayed"] == "true"
    [stored] = await _stored_keys(db_engine, caller)
    assert stored.response_body is None


async def test_without_a_key_every_request_runs(
    client: httpx.AsyncClient, probe: Probe, db_engine: AsyncEngine
) -> None:
    caller = probe.caller()
    for suffix in ("I", "J"):
        response = await client.post(
            "/api/v1/probes/widgets", json={"code": probe.code(suffix)}, headers=caller.headers
        )
        assert response.status_code == 201
        assert "idempotent-replayed" not in response.headers
    assert await _stored_keys(db_engine, caller) == []


@pytest.mark.parametrize(
    "path", ["/api/v1/probes/widgets", "/api/v1/probes/unsupported", "/api/v1/probes/public"]
)
async def test_a_malformed_key_is_refused_before_anything_runs(
    client: httpx.AsyncClient, probe: Probe, db_engine: AsyncEngine, path: str
) -> None:
    caller = probe.caller()
    response = await client.post(
        path,
        json={"code": probe.code("K")},
        headers=_keyed(caller, "not-a-uuid"),
    )

    assert _error(response) == (400, "malformed_request")
    [detail] = response.json()["error"]["details"]
    assert (detail["field"], detail["code"]) == ("Idempotency-Key", "invalid_format")
    assert await _widgets(db_engine, probe) == []


async def test_a_failed_request_is_not_kept_but_its_own_records_are(
    client: httpx.AsyncClient, probe: Probe, db_engine: AsyncEngine
) -> None:
    caller, key = probe.caller(), uuid.uuid4()
    body = {"code": probe.code("L")}
    for _ in range(2):
        response = await client.post(
            "/api/v1/probes/failures", json=body, headers=_keyed(caller, key)
        )
        assert _error(response) == (422, "business_rule_violation")
        assert "idempotent-replayed" not in response.headers

    # Both runs kept what the route committed before failing, as without a key.
    assert len(await _widgets(db_engine, probe)) == 2
    assert await _stored_keys(db_engine, caller) == []


async def test_a_request_still_running_gets_request_in_progress(
    client: httpx.AsyncClient, probe: Probe, db_engine: AsyncEngine
) -> None:
    caller, key = probe.caller(), uuid.uuid4()
    body = {"code": probe.code("M")}
    async with db_engine.connect() as first_request, first_request.begin():
        assert await idempotency.try_lock(first_request, key)
        running = await client.post(
            "/api/v1/probes/widgets", json=body, headers=_keyed(caller, key)
        )

    assert _error(running) == (409, "request_in_progress")
    assert running.headers["retry-after"] == "1"
    assert await _widgets(db_engine, probe) == []
    retried = await client.post("/api/v1/probes/widgets", json=body, headers=_keyed(caller, key))
    assert retried.status_code == 201


async def test_the_change_and_its_stored_response_commit_together(
    client: httpx.AsyncClient,
    probe: Probe,
    db_engine: AsyncEngine,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    caller, key = probe.caller(), uuid.uuid4()
    body = {"code": probe.code("N")}

    async def broken(*_: object) -> None:
        msg = "synthetic failure while storing the response"
        raise RuntimeError(msg)

    with monkeypatch.context() as patch:
        patch.setattr(idempotency, "store_response", broken)
        failed = await client.post("/api/v1/probes/widgets", json=body, headers=_keyed(caller, key))

    assert _error(failed) == (500, "internal_error")
    # The route had committed its savepoint, yet nothing was kept.
    assert await _widgets(db_engine, probe) == []
    retried = await client.post("/api/v1/probes/widgets", json=body, headers=_keyed(caller, key))
    assert retried.status_code == 201
    assert await _widgets(db_engine, probe) == [probe.code("N")]


async def test_a_route_that_requires_a_key_refuses_a_request_without_one(
    client: httpx.AsyncClient, probe: Probe
) -> None:
    caller = probe.caller()
    body = {"code": probe.code("O")}
    refused = await client.post("/api/v1/probes/required", json=body, headers=caller.headers)
    assert _error(refused) == (400, "malformed_request")
    [detail] = refused.json()["error"]["details"]
    assert (detail["field"], detail["code"]) == ("Idempotency-Key", "required")

    keyed = _keyed(caller, uuid.uuid4())
    assert (
        await client.post("/api/v1/probes/required", json=body, headers=keyed)
    ).status_code == 201


@pytest.mark.parametrize("path", ["/api/v1/probes/unsupported", "/api/v1/probes/public"])
async def test_unsupported_and_public_routes_ignore_the_key(
    client: httpx.AsyncClient, probe: Probe, db_engine: AsyncEngine, path: str
) -> None:
    caller, key = probe.caller(), uuid.uuid4()
    for _ in range(2):
        response = await client.post(
            path, json={"code": probe.code("P")}, headers=_keyed(caller, key)
        )
        assert response.status_code == 201
        assert "idempotent-replayed" not in response.headers
    assert len(await _widgets(db_engine, probe)) == 2
    assert await _stored_keys(db_engine, caller) == []


async def test_a_replay_needs_the_permission_still(client: httpx.AsyncClient, probe: Probe) -> None:
    caller, key = probe.caller(), uuid.uuid4()
    body = {"code": probe.code("Q")}
    await client.post("/api/v1/probes/widgets", json=body, headers=_keyed(caller, key))
    probe.grants.grants.clear()

    again = await client.post("/api/v1/probes/widgets", json=body, headers=_keyed(caller, key))

    assert _error(again) == (403, "permission_denied")


async def test_an_expired_key_runs_again_and_is_replaced(
    client: httpx.AsyncClient, probe: Probe, db_engine: AsyncEngine
) -> None:
    caller, key = probe.caller(), uuid.uuid4()
    long_ago = datetime.now(UTC) - timedelta(days=3)
    async with AsyncSession(db_engine) as session:
        session.add(
            IdempotencyKey(
                user_id=caller.user_id,
                endpoint="POST /api/v1/probes/widgets",
                key=key,
                request_hash=bytes(32),
                response_status=201,
                response_body={"stale": True},
                created_at=long_ago,
                expires_at=long_ago + timedelta(hours=24),
            )
        )
        await session.commit()

    response = await client.post(
        "/api/v1/probes/widgets", json={"code": probe.code("R")}, headers=_keyed(caller, key)
    )

    assert response.status_code == 201
    assert "idempotent-replayed" not in response.headers
    [stored] = await _stored_keys(db_engine, caller)
    assert stored.response_body == response.json()
    async with AsyncSession(db_engine) as session:
        now = await session.scalar(select(func.now()))
    assert now is not None
    assert stored.expires_at > now


async def test_a_get_ignores_the_key(client: httpx.AsyncClient, probe: Probe) -> None:
    caller = probe.caller()
    response = await client.get("/api/v1/probes/widgets", headers=_keyed(caller, "not-a-uuid"))
    assert response.status_code == 200


async def test_a_replay_writes_no_second_audit_event(
    client: httpx.AsyncClient, probe: Probe, db_engine: AsyncEngine
) -> None:
    caller, key = probe.caller(), uuid.uuid4()
    body = {"code": probe.code("S")}
    first = await client.post("/api/v1/probes/audited", json=body, headers=_keyed(caller, key))
    again = await client.post("/api/v1/probes/audited", json=body, headers=_keyed(caller, key))

    assert again.headers["idempotent-replayed"] == "true"
    async with AsyncSession(db_engine) as session:
        statement = select(AuditEvent).where(AuditEvent.chain_id == probe.organization_id)
        [event] = await session.scalars(statement)
    # Written in the request's transaction and committed with the record, by the first request.
    assert (event.action, event.entity_id) == (
        "fixtures.audited_item.created",
        uuid.UUID(first.json()["id"]),
    )
    assert (event.actor_user_id, event.request_id) == (
        caller.user_id,
        first.headers["x-request-id"],
    )


@pytest.mark.parametrize("keyed", [True, False])
async def test_emails_go_out_once_the_change_is_committed(
    client: httpx.AsyncClient, probe: Probe, sent: list[Sent], keyed: bool
) -> None:
    caller, code = probe.caller(), probe.code("E")
    headers = _keyed(caller, uuid.uuid4()) if keyed else caller.headers

    response = await client.post("/api/v1/probes/notified", json={"code": code}, headers=headers)

    assert response.status_code == 201
    assert sent == [(code, [code])]


@pytest.mark.parametrize("keyed", [True, False])
async def test_a_failed_request_sends_no_email(
    client: httpx.AsyncClient, probe: Probe, sent: list[Sent], keyed: bool
) -> None:
    caller, body = probe.caller(), {"code": probe.code("F"), "fail": True}
    headers = _keyed(caller, uuid.uuid4()) if keyed else caller.headers

    response = await client.post("/api/v1/probes/notified", json=body, headers=headers)

    assert _error(response) == (422, "business_rule_violation")
    assert sent == []


async def test_a_replay_sends_no_second_email(
    client: httpx.AsyncClient, probe: Probe, sent: list[Sent]
) -> None:
    caller, key, code = probe.caller(), uuid.uuid4(), probe.code("R")
    for _ in range(2):
        response = await client.post(
            "/api/v1/probes/notified", json={"code": code}, headers=_keyed(caller, key)
        )
        assert response.status_code == 201

    assert response.headers["idempotent-replayed"] == "true"
    assert sent == [(code, [code])]
