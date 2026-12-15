"""The module's routers, in the order they are mounted under /api/v1."""

from app.modules.approvals.routers import delegations, instances, tasks, versions, workflows

ROUTERS = (
    workflows.router,
    versions.router,
    tasks.router,
    instances.router,
    delegations.router,
)
