"""The module's routers, registered separately so the kernel can check each route's access rule."""

from fastapi import APIRouter

from app.modules.employees.routers import directory, employees, employment

ROUTERS: tuple[APIRouter, ...] = (employees.router, employment.router, directory.router)
