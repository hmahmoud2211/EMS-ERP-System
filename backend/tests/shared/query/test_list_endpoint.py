"""A list endpoint built from the shared helpers, end to end over HTTP (API_CONVENTIONS §4-6)."""

import uuid
from collections.abc import AsyncIterator
from datetime import date
from decimal import Decimal
from typing import Annotated, Any

import httpx
import pytest
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.database import DbSession, get_db_session
from app.shared.schemas.base import ResponseSchema
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency, paginate
from tests.shared.query.item_spec import ITEM_SPEC
from tests.support.factories import QueryItemFactory
from tests.support.http import PUBLIC, app_with_routers, running_client
from tests.support.models import QueryItem

item_list_query = ListQueryDependency(ITEM_SPEC)
router = APIRouter(prefix="/fixture-items", tags=["fixtures"], dependencies=PUBLIC)


class ItemListItem(ResponseSchema):
    id: uuid.UUID
    name: str
    amount: Decimal
    due_on: date | None
    version: int


@router.get("", name="fixtures_list_items", openapi_extra=item_list_query.openapi_extra)
async def list_items(
    session: DbSession, query: Annotated[ListQuery, Depends(item_list_query)]
) -> ListResponse[ItemListItem]:
    page = await paginate(session, select(QueryItem), query)
    return ListResponse[ItemListItem].from_page(page, ItemListItem)


@pytest.fixture
async def client(settings: Settings, db_session: AsyncSession) -> AsyncIterator[httpx.AsyncClient]:
    app = app_with_routers(settings, router)

    async def use_test_session() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_db_session] = use_test_session
    async with running_client(app) as test_client:
        yield test_client


async def test_lists_with_cursor_pagination(
    client: httpx.AsyncClient, db_session: AsyncSession, query_items: QueryItemFactory
) -> None:
    await query_items.create_batch(db_session, 5)
    first = await client.get("/api/v1/fixture-items", params={"limit": 3, "sort": "name"})
    assert first.status_code == 200
    body = first.json()
    assert body["page"] == {
        "limit": 3,
        "next_cursor": body["page"]["next_cursor"],
        "has_more": True,
    }
    assert body["items"][0]["amount"] == "10.5000"  # Decimals travel as strings (D-004).

    params = {"limit": 3, "sort": "name", "cursor": body["page"]["next_cursor"]}
    second = (await client.get("/api/v1/fixture-items", params=params)).json()
    assert second["page"] == {"limit": 3, "next_cursor": None, "has_more": False}
    names = [item["name"] for item in body["items"] + second["items"]]
    assert names == sorted(names)
    assert len(set(names)) == 5


async def test_total_appears_only_when_requested(
    client: httpx.AsyncClient, db_session: AsyncSession, query_items: QueryItemFactory
) -> None:
    await query_items.create_batch(db_session, 2)
    response = await client.get("/api/v1/fixture-items", params={"include_total": "true"})
    assert response.json()["page"]["total"] == 2
    without = await client.get("/api/v1/fixture-items")
    assert "total" not in without.json()["page"]


async def test_invalid_parameters_and_cursors_return_the_envelope(
    client: httpx.AsyncClient,
) -> None:
    bad_filter = await client.get("/api/v1/fixture-items", params={"colour": "red", "limit": 500})
    assert bad_filter.status_code == 400
    error: dict[str, Any] = bad_filter.json()["error"]
    assert error["code"] == "invalid_query_parameter"
    assert {(d["field"], d["code"]) for d in error["details"]} == {
        ("colour", "unknown_field"),
        ("limit", "out_of_range"),
    }
    bad_cursor = await client.get("/api/v1/fixture-items", params={"cursor": "tampered"})
    assert (bad_cursor.status_code, bad_cursor.json()["error"]["code"]) == (400, "invalid_cursor")


async def test_openapi_documents_the_allowlists(client: httpx.AsyncClient) -> None:
    schema = (await client.get("/api/v1/openapi.json")).json()
    operation = schema["paths"]["/api/v1/fixture-items"]["get"]
    names = {parameter["name"] for parameter in operation["parameters"]}
    assert {"limit", "cursor", "sort", "q", "include_total"} <= names
    assert {"category", "category__ne", "priority__gte", "due_on__isnull"} <= names
    assert "priority__isnull" not in names  # Only nullable fields accept isnull.
    # A list has no order, and "not in it" has no use yet.
    assert {name for name in names if name.startswith("tag")} == {"tag"}
    error_ref = operation["responses"]["400"]["content"]["application/json"]["schema"]["$ref"]
    assert error_ref.endswith("/ErrorResponse")
