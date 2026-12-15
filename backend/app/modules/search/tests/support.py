"""Test support for global search: the modules it needs, their switches, and the call itself."""

import uuid
from dataclasses import dataclass, field
from typing import Any, Final

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.resources import AppResources
from app.modules.documents.tests.support import MODULES as DOCUMENT_MODULES
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import Configuration
from tests.support.access import Caller

MODULES: Final = (*DOCUMENT_MODULES, "calendar", "search")
SEARCH: Final = "/api/v1/search"
EMPLOYEE: Final = "employees.employee"
DOCUMENT: Final = "documents.document"
REQUEST: Final = "approvals.generic_request"
EVENT: Final = "calendar.event"

# What opens each source. Other modules' permissions are known here only by their codes.
DIRECTORY_VIEW: Final = "employees.directory.view"
DOCUMENTS_VIEW: Final = "documents.view"
REQUESTS_CREATE: Final = "approvals.requests.create"
CALENDAR_VIEW: Final = "calendar.view"


@dataclass
class Switches:
    """The modules an organization switched off. The flags of all of them are on."""

    off: dict[uuid.UUID, set[str]] = field(default_factory=dict)

    async def read(
        self, _: AsyncSession, __: AppResources | None, organization_id: uuid.UUID | None
    ) -> Configuration:
        flags = {f"module.{module_id}": True for module_id in MODULES}
        off = self.off.get(organization_id, set()) if organization_id else set()
        return Configuration(flags, frozenset(off))

    def install(self, registry: ModuleRegistry) -> None:
        registry.configuration_reader = self.read


async def search(
    client: httpx.AsyncClient, caller: Caller, term: str, **params: Any
) -> dict[str, Any]:
    headers = caller.headers | {"Accept-Language": params.pop("language", "en")}
    response = await client.get(SEARCH, params={"q": term, **params}, headers=headers)
    assert response.status_code == 200, response.text
    body: dict[str, Any] = response.json()
    return body


async def found(
    client: httpx.AsyncClient, caller: Caller, term: str, **params: Any
) -> list[uuid.UUID]:
    """The ids of what was found, in order."""
    body = await search(client, caller, term, **params)
    return [uuid.UUID(item["entity_id"]) for item in body["items"]]
