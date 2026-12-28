"""Routers of the projects module, mounted under /api/v1."""

from app.modules.projects.routers import (
    actions,
    budgets,
    categories,
    members,
    milestones,
    projects,
    task_actions,
    tasks,
    wbs,
)

ROUTERS = (
    categories.router,
    projects.router,
    actions.router,
    members.router,
    wbs.router,
    tasks.router,
    task_actions.router,
    milestones.router,
    budgets.router,
)
