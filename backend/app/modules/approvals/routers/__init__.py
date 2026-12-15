"""The module's routers, in the order they are mounted under /api/v1."""

from app.modules.approvals.routers import (
    delegations,
    forms,
    generic_requests,
    instances,
    request_types,
    tasks,
    versions,
    workflows,
)

ROUTERS = (
    workflows.router,
    versions.router,
    tasks.router,
    instances.router,
    delegations.router,
    forms.router,
    request_types.router,
    generic_requests.router,
)
