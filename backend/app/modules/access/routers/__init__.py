"""The module's routers, registered separately so the kernel can check each route's access rule."""

from fastapi import APIRouter

from app.modules.access.routers import assignments, permissions, roles

ROUTERS: tuple[APIRouter, ...] = (permissions.router, roles.router, assignments.router)
