"""The module's routers, registered separately so the kernel can check each route's access rule."""

from fastapi import APIRouter

from app.modules.auth.routers import auth, recovery, sessions, step_up

ROUTERS: tuple[APIRouter, ...] = (auth.router, step_up.router, recovery.router, sessions.router)
