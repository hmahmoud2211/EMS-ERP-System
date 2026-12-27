"""Routers of the projects module, mounted under /api/v1."""

from app.modules.projects.routers import actions, categories, members, projects

ROUTERS = (categories.router, projects.router, actions.router, members.router)
