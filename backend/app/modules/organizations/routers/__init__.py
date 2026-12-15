"""The module's routers, registered separately so the kernel can check each route's access rule."""

from fastapi import APIRouter

from app.modules.organizations.routers import (
    branches,
    cost_centers,
    departments,
    organizations,
    positions,
    teams,
)

ROUTERS: tuple[APIRouter, ...] = (
    organizations.router,
    branches.router,
    departments.router,
    teams.router,
    positions.router,
    cost_centers.router,
)
