"""The module's routers, in the order they are mounted under /api/v1."""

from app.modules.employee_services.routers import catalogue, own, service_orders

ROUTERS = (own.router, catalogue.router, service_orders.router)
