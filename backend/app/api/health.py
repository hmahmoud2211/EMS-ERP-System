"""Health endpoints (API_CONVENTIONS §19). Public, outside /api/v1, and not rate limited."""

from typing import Literal

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.core.health import run_readiness_checks
from app.core.resources import get_resources

type CheckStatus = Literal["ok", "unavailable"]


class HealthStatus(BaseModel):
    status: CheckStatus
    checks: dict[str, CheckStatus] | None = None


router = APIRouter(prefix="/health", tags=["health"])


@router.get(
    "/live",
    name="health_get_live",
    summary="Liveness: the process is up",
    response_model_exclude_none=True,
)
async def get_live() -> HealthStatus:
    return HealthStatus(status="ok")


@router.get(
    "/ready",
    name="health_get_ready",
    summary="Readiness: PostgreSQL, Redis, and object storage are reachable",
    description="Outside production the body lists each check. In production: only the status.",
    response_model=HealthStatus,
    response_model_exclude_none=True,
    responses={503: {"model": HealthStatus, "description": "A dependency is unavailable"}},
)
async def get_ready(request: Request) -> JSONResponse:
    resources = get_resources(request.app)
    results = await run_readiness_checks(
        request.app.state.registry.readiness_checks,
        resources,
        resources.settings.readiness_timeout_seconds,
    )
    healthy = all(results.values())
    report = HealthStatus(status="ok" if healthy else "unavailable")
    if not resources.settings.is_production:
        report.checks = {name: "ok" if ok else "unavailable" for name, ok in results.items()}
    return JSONResponse(report.model_dump(exclude_none=True), status_code=200 if healthy else 503)
