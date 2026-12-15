"""The module's routers, registered separately so the kernel can check each route's access rule."""

from fastapi import APIRouter

from app.modules.settings.routers import (
    bootstrap,
    configuration,
    currencies,
    organization,
    reference,
    sequences,
)

ROUTERS: tuple[APIRouter, ...] = (
    configuration.router,
    organization.router,
    bootstrap.router,
    reference.router,
    sequences.router,
    currencies.router,
)
