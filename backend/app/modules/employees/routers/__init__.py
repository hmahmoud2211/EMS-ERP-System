"""The module's routers, registered separately so the kernel can check each route's access rule."""

from fastapi import APIRouter

from app.modules.employees.routers import (
    contracts,
    directory,
    emergency_contacts,
    employees,
    employment,
    employment_types,
    onboarding,
    personal_details,
)

ROUTERS: tuple[APIRouter, ...] = (
    employees.router,
    employment.router,
    directory.router,
    onboarding.router,
    employment_types.router,
    contracts.router,
    personal_details.router,
    emergency_contacts.router,
)
