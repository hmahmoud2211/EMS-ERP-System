"""Runs the registered readiness checks concurrently, each with a timeout."""

import asyncio
import logging
from collections.abc import Mapping

from app.core.resources import AppResources
from app.shared.registries import ReadinessCheck

logger = logging.getLogger("ems.health")


async def _run_check(
    name: str, check: ReadinessCheck, resources: AppResources, per_check_timeout: float
) -> tuple[str, bool]:
    try:
        async with asyncio.timeout(per_check_timeout):
            await check(resources)
    except Exception as exc:  # A failing dependency is reported as unavailable, and logged.
        logger.warning(
            "Readiness check failed", extra={"check": name, "error_type": type(exc).__name__}
        )
        return name, False
    return name, True


async def run_readiness_checks(
    checks: Mapping[str, ReadinessCheck], resources: AppResources, per_check_timeout: float
) -> dict[str, bool]:
    results = await asyncio.gather(
        *(_run_check(name, check, resources, per_check_timeout) for name, check in checks.items())
    )
    return dict(results)
