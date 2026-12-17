"""Test support for announcements: writing, publishing, and reading them over the API (D-111).

`Board.now` is what the module takes for the time: a Thursday in March 2027, 17:00 in Cairo, unless
a test moves it. Everybody joined on 2026-01-04. Everything is synthetic.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Final

import httpx

from app.modules.approvals.tests.support import Person
from app.modules.attendance.tests.support import at
from app.modules.calendar.tests import support as calendar
from app.modules.calendar.tests.support import Agenda
from app.modules.communication.permissions import PERMISSIONS, PUBLISH, VIEW
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import FeatureFlagDefinition
from app.shared.services.scope import DataScope
from tests.support.access import Caller
from tests.support.files import stored_file

MODULES: Final = (*calendar.MODULES, "documents", "communication")
ALL_PERMISSIONS: Final = tuple(definition.code for definition in PERMISSIONS)
ANNOUNCEMENTS: Final = "/api/v1/announcements"
MANAGED: Final = f"{ANNOUNCEMENTS}/managed"
ENGLISH: Final = {"title_en": "Synthetic news", "body_en": "It is only a test."}
ARABIC: Final = {"title_ar": "خبر تجريبي", "body_ar": "هذا اختبار فقط."}


def switched_on(registry: ModuleRegistry) -> None:
    """The module's flag starts off until Phase 3 passes its gate."""
    flag = FeatureFlagDefinition("module.communication", default=True)
    registry.feature_flags[flag.key] = flag


@dataclass
class Board:
    client: httpx.AsyncClient
    agenda: Agenda
    registry: ModuleRegistry
    now: datetime = field(default_factory=lambda: at("4 17:00"))

    @property
    def organization_id(self) -> uuid.UUID:
        return self.agenda.organization_id

    @property
    def department_id(self) -> uuid.UUID:
        """Where everybody works unless a test says otherwise."""
        return self.agenda.records.department_id

    async def reader(self, department_id: uuid.UUID | None = None) -> Caller:
        """Somebody of the department who only reads what is for them, as every employee does."""
        person = await self.agenda.person(department_id=department_id or self.department_id)
        return self.agenda.caller(person, VIEW)

    async def head(self, department_id: uuid.UUID | None = None) -> Caller:
        """Somebody who tells their own department, and those under it."""
        of = department_id or self.department_id
        person = await self.agenda.person(department_id=of)
        self.agenda.caller(person, VIEW)
        reach = await self.agenda.department_reach(of)
        return self.agenda.caller(person, PUBLISH, scope=DataScope.DEPARTMENT, reach=reach)

    async def get(self, url: str, caller: Caller, **params: Any) -> Any:
        response = await self.client.get(url, headers=caller.headers, params=params)
        assert response.status_code == 200, response.text
        return response.json()

    async def post(self, url: str, caller: Caller, body: dict[str, Any]) -> httpx.Response:
        return await self.client.post(url, headers=caller.headers, json=body)

    async def drafted(self, by: Caller, **values: Any) -> dict[str, Any]:
        """For the whole organization, unless `values` names a department."""
        if "department_id" in values:
            values["department_id"] = str(values["department_id"])
        response = await self.post(ANNOUNCEMENTS, by, ENGLISH | values)
        assert response.status_code == 201, response.text
        draft: dict[str, Any] = response.json()
        return draft

    async def changed(
        self, by: Caller, announcement: dict[str, Any], **values: Any
    ) -> httpx.Response:
        url = f"{ANNOUNCEMENTS}/{announcement['id']}"
        body = {"version": announcement["version"]} | values
        return await self.client.patch(url, headers=by.headers, json=body)

    async def act(self, by: Caller, announcement: dict[str, Any], action: str) -> httpx.Response:
        url = f"{ANNOUNCEMENTS}/{announcement['id']}/actions/{action}"
        return await self.post(url, by, {"version": announcement["version"]})

    async def done(self, by: Caller, announcement: dict[str, Any], action: str) -> dict[str, Any]:
        """The announcement after it."""
        response = await self.act(by, announcement, action)
        assert response.status_code == 200, response.text
        after: dict[str, Any] = response.json()
        return after

    async def published(self, by: Caller, **values: Any) -> dict[str, Any]:
        return await self.done(by, await self.drafted(by, **values), "publish")

    async def sees(self, reader: Caller, announcement: dict[str, Any]) -> bool:
        """The page of one that people are told of, and its place in their list, always agree."""
        page = await self.client.get(
            f"{ANNOUNCEMENTS}/{announcement['id']}", headers=reader.headers
        )
        assert page.status_code in {200, 404}, page.text
        listed = {each["id"] for each in (await self.get(ANNOUNCEMENTS, reader))["items"]}
        seen = page.status_code == 200
        if not seen or not page.json()["can_manage"]:
            assert (announcement["id"] in listed) is seen
        return seen

    async def upload(self, by: Caller, purpose: str = "communication.attachment") -> str:
        session = self.agenda.session
        file_id = await stored_file(session, self.organization_id, by.user_id, purpose=purpose)
        await session.commit()
        return str(file_id)

    async def opens(self, reader: Caller | Person, file_id: str) -> bool:
        headers = Caller(reader.user_id, self.organization_id).headers
        response = await self.client.get(f"/api/v1/files/{file_id}", headers=headers)
        assert response.status_code in {200, 404}, response.text
        return response.status_code == 200
