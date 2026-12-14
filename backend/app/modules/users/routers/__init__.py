"""The module's routers, registered separately so the kernel can check each route's access rule."""

from fastapi import APIRouter

from app.modules.users.routers import actions, me, mfa, users

ROUTERS: tuple[APIRouter, ...] = (users.router, actions.router, me.router, mfa.router)
