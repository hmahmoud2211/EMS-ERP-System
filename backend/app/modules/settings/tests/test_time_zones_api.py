"""`GET /time-zones`: the choices the app offers for a user's time zone (D-083)."""

import httpx
from pydantic import TypeAdapter

from app.modules.access.tests.factories import AccessRecords
from app.modules.settings.tests.test_bootstrap_api import as_user
from app.shared.schemas.fields import Timezone
from tests.support.api import error_code

TIME_ZONES = "/api/v1/time-zones"


async def test_lists_canonical_zones_that_the_api_accepts(
    client: httpx.AsyncClient, org_a: AccessRecords
) -> None:
    response = await client.get(TIME_ZONES, headers=as_user(org_a.user_id))

    assert response.status_code == 200, response.text
    items = response.json()["items"]
    assert items[0] == "UTC"
    assert items[1:] == sorted(items[1:])
    assert {"Africa/Cairo", "Asia/Riyadh", "Europe/London"} <= set(items)
    # Aliases and legacy names are accepted but not offered.
    assert not {"US/Eastern", "Egypt", "Etc/GMT+2", "EST5EDT"} & set(items)
    accepted = TypeAdapter(Timezone)
    assert all(accepted.validate_python(name) == name for name in items)


async def test_needs_a_signed_in_user(client: httpx.AsyncClient) -> None:
    assert error_code(await client.get(TIME_ZONES)) == (401, "authentication_required")
