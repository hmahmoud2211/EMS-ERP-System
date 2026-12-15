"""Step-up re-authentication in the kernel (SECURITY §3.7)."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest

from app.core.config import Settings
from app.core.exceptions import AppError
from app.core.permissions import require_recent_authentication
from app.core.resources import open_resources
from app.core.security import Principal
from app.main import create_app


@pytest.mark.parametrize(
    ("ago", "allowed"),
    [(None, False), (timedelta(minutes=6), False), (timedelta(minutes=4, seconds=50), True)],
    ids=["never", "too-long-ago", "recent"],
)
async def test_needs_a_recent_authentication(
    settings: Settings, ago: timedelta | None, allowed: bool
) -> None:
    resources = open_resources(settings)
    at = datetime.now(UTC) - ago if ago is not None else None
    principal = Principal(uuid.uuid7(), uuid.uuid7(), authenticated_at=at)
    try:
        if allowed:
            await require_recent_authentication(principal, resources)
        else:
            with pytest.raises(AppError) as raised:
                await require_recent_authentication(principal, resources)
            assert (raised.value.code, raised.value.status_code) == (
                "reauthentication_required",
                403,
            )
    finally:
        await resources.close()


def test_step_up_routes_are_marked_in_openapi(settings: Settings) -> None:
    schema = create_app(settings, configure_logging=False).openapi()
    marked = {
        operation["operationId"]
        for path in schema["paths"].values()
        for operation in path.values()
        if operation.get("x-step-up")
    }
    assert marked == {
        "users_reset_mfa",
        "users_disable_mfa",
        "users_replace_recovery_codes",
        "auth_end_other_sessions",
        "access_create_role_assignment",
        "access_revoke_role_assignment",
        "settings_update_password_policy",
        "finance_lock_accounting_period",
        "finance_unlock_accounting_period",
        "finance_update_finance_settings",
    }
