"""Kernel extension registries (ARCHITECTURE §6.3).

Each module adds its extensions in `register(registry)`, so lower layers never import higher ones.
Registries hold code only. Database configuration may select registered entries but never adds
behaviour. Further registries (permissions, event handlers, placement providers, ...) come with
their consumers.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from fastapi import APIRouter

if TYPE_CHECKING:
    from app.core.resources import AppResources

type ReadinessCheck = Callable[[AppResources], Awaitable[None]]


class RegistryError(Exception):
    """A module registered something twice, or registered it incorrectly."""


@dataclass
class ModuleRegistry:
    routers: list[APIRouter] = field(default_factory=list)
    readiness_checks: dict[str, ReadinessCheck] = field(default_factory=dict)

    def add_router(self, router: APIRouter) -> None:
        if router in self.routers:
            msg = "Router is already registered"
            raise RegistryError(msg)
        self.routers.append(router)

    def add_readiness_check(self, name: str, check: ReadinessCheck) -> None:
        """Adds a dependency probe to /health/ready (API_CONVENTIONS §19)."""
        if name in self.readiness_checks:
            msg = f"Readiness check {name!r} is already registered"
            raise RegistryError(msg)
        self.readiness_checks[name] = check
