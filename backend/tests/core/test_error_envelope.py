"""Every failure is returned as the standard error envelope (API_CONVENTIONS §7)."""

import logging
import uuid
from collections.abc import AsyncIterator
from typing import Annotated

import httpx
import pytest
from fastapi import APIRouter, Query
from pydantic import Field
from sqlalchemy.orm.exc import StaleDataError

from app.core.config import Settings
from app.core.exceptions import AppError, ErrorCode
from app.integrations.object_storage import StorageUnavailableError
from app.shared.schemas.base import RequestSchema
from tests.support.http import PUBLIC, app_with_routers, running_client

router = APIRouter(prefix="/probes", tags=["probes"], dependencies=PUBLIC)


class LineIn(RequestSchema):
    quantity: int = Field(gt=0)


class OrderIn(RequestSchema):
    reference: str = Field(max_length=10)
    lines: list[LineIn]


@router.post("/orders", name="probes_create_order")
async def create_order(order: OrderIn) -> dict[str, str]:
    return {"reference": order.reference}


@router.get("/numbers", name="probes_list_numbers")
async def list_numbers(page_size: Annotated[int, Query(le=10)] = 5) -> dict[str, int]:
    return {"page_size": page_size}


@router.get("/records/{record_id}", name="probes_get_record")
async def get_record(record_id: uuid.UUID) -> dict[str, str]:
    raise AppError(ErrorCode.NOT_FOUND)


@router.post("/conflicts", name="probes_create_conflict")
async def create_conflict() -> None:
    raise AppError("probes.limit_reached", status_code=422)


@router.post("/stale", name="probes_update_stale")
async def update_stale() -> None:
    raise StaleDataError("UPDATE statement on table 'secret_table' expected to update 1 row")


@router.post("/files", name="probes_upload_file")
async def upload_file() -> None:
    raise StorageUnavailableError("EndpointConnectionError")


@router.get("/crash", name="probes_get_crash")
async def get_crash() -> None:
    raise RuntimeError("connection to 10.0.0.5 failed: password authentication failed")


@pytest.fixture
async def client(settings: Settings) -> AsyncIterator[httpx.AsyncClient]:
    async with running_client(app_with_routers(settings, router)) as test_client:
        yield test_client


def error_of(response: httpx.Response) -> dict[str, object]:
    body = response.json()
    assert set(body) == {"error"}
    assert body["error"]["request_id"] == response.headers["x-request-id"]
    error: dict[str, object] = body["error"]
    return error


async def test_app_error_renders_code_message_and_request_id(client: httpx.AsyncClient) -> None:
    response = await client.get(f"/api/v1/probes/records/{uuid.uuid7()}")
    assert response.status_code == 404
    error = error_of(response)
    assert error["code"] == "not_found"
    assert error["message"] == "The requested item was not found."
    assert error["details"] == []


async def test_module_error_codes_keep_their_namespace(client: httpx.AsyncClient) -> None:
    response = await client.post("/api/v1/probes/conflicts")
    assert response.status_code == 422
    assert error_of(response)["code"] == "probes.limit_reached"


def test_a_module_error_code_needs_an_explicit_status() -> None:
    with pytest.raises(TypeError):
        AppError("probes.limit_reached")


async def test_a_storage_outage_is_service_unavailable(
    client: httpx.AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    response = await client.post("/api/v1/probes/files")
    assert response.status_code == 503
    assert error_of(response)["code"] == "service_unavailable"
    [record] = [item for item in caplog.records if item.name == "ems.errors"]
    assert record.reason == "EndpointConnectionError"  # type: ignore[attr-defined]


async def test_body_validation_lists_each_field(client: httpx.AsyncClient) -> None:
    payload = {"reference": "R" * 11, "lines": [{"quantity": 0}], "status": "approved"}
    response = await client.post("/api/v1/probes/orders", json=payload)
    assert response.status_code == 422
    error = error_of(response)
    assert error["code"] == "validation_error"
    details = {(d["field"], d["code"]): d["params"] for d in error["details"]}  # type: ignore[attr-defined]
    assert details == {
        ("reference", "too_long"): {"max_length": 10},
        ("lines.0.quantity", "out_of_range"): {"gt": 0},
        ("status", "unknown_field"): {},
    }
    assert "RRRRRRRRRRR" not in response.text  # Rejected input is never echoed back.


async def test_missing_body_fields_are_required(client: httpx.AsyncClient) -> None:
    response = await client.post("/api/v1/probes/orders", json={"reference": "R1"})
    assert [(d["field"], d["code"]) for d in error_of(response)["details"]] == [  # type: ignore[attr-defined]
        ("lines", "required")
    ]


async def test_invalid_json_is_a_malformed_request(client: httpx.AsyncClient) -> None:
    response = await client.post(
        "/api/v1/probes/orders", content=b"{not json", headers={"content-type": "application/json"}
    )
    assert response.status_code == 400
    assert error_of(response)["code"] == "malformed_request"


async def test_query_validation_is_an_invalid_query_parameter(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/probes/numbers", params={"page_size": 50})
    assert response.status_code == 400
    error = error_of(response)
    assert error["code"] == "invalid_query_parameter"
    assert error["details"][0]["field"] == "page_size"  # type: ignore[index]


async def test_a_malformed_path_parameter_is_a_malformed_request(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/probes/records/not-a-uuid")
    assert response.status_code == 400
    assert error_of(response)["code"] == "malformed_request"


async def test_unknown_routes_and_methods_use_the_envelope(client: httpx.AsyncClient) -> None:
    missing = await client.get("/api/v1/no-such-resource")
    assert (missing.status_code, error_of(missing)["code"]) == (404, "not_found")
    wrong_method = await client.delete("/api/v1/probes/orders")
    assert (wrong_method.status_code, error_of(wrong_method)["code"]) == (405, "method_not_allowed")
    assert wrong_method.headers["allow"] == "POST"


async def test_a_stale_write_is_a_version_conflict(client: httpx.AsyncClient) -> None:
    response = await client.post("/api/v1/probes/stale")
    assert response.status_code == 409
    assert error_of(response)["code"] == "version_conflict"
    assert "secret_table" not in response.text


async def test_unexpected_errors_are_logged_but_never_exposed(
    client: httpx.AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.ERROR, logger="ems.errors"):
        response = await client.get("/api/v1/probes/crash")
    assert response.status_code == 500
    error = error_of(response)
    assert error["code"] == "internal_error"
    assert "10.0.0.5" not in response.text
    assert "password" not in response.text
    logged = [record for record in caplog.records if record.name == "ems.errors"]
    assert len(logged) == 1
    assert logged[0].exc_info is not None


async def test_messages_follow_accept_language(client: httpx.AsyncClient) -> None:
    response = await client.get(
        f"/api/v1/probes/records/{uuid.uuid7()}", headers={"accept-language": "ar-EG,ar;q=0.9"}
    )
    assert error_of(response)["message"] == "العنصر المطلوب غير موجود."
    assert response.headers["content-language"] == "ar"
