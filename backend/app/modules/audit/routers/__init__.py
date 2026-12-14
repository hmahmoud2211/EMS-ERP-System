"""The module's routers, registered separately so the kernel can check each route's access rule."""

from fastapi import APIRouter

from app.modules.audit.routers import events, logins, security

ROUTERS: tuple[APIRouter, ...] = (events.router, security.router, logins.router)
