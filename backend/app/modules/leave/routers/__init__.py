"""The module's routers, in the order they are mounted under /api/v1."""

from app.modules.leave.routers import (
    leave_balances,
    leave_entries,
    leave_policies,
    leave_requests,
    leave_settings,
    leave_types,
)

ROUTERS = (
    leave_types.router,
    leave_policies.router,
    leave_settings.router,
    leave_balances.router,
    leave_requests.router,
    leave_entries.router,
)
