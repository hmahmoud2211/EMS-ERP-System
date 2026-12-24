"""The people to talk to at a supplier, and how it did (D-166)."""

from datetime import UTC, datetime, timedelta

import pytest

from app.modules.procurement.services import contacts
from app.modules.procurement.tests.support import SUPPLIERS, Api, PurchasingOffice, made
from tests.support.api import error_code, field_errors

SCORES = {"quality": 5, "delivery": 2, "price": 4, "service": 4}


@pytest.fixture
async def url(office: PurchasingOffice) -> str:
    return f"{SUPPLIERS}/{await office.supplier()}"


async def test_one_contact_is_the_first_to_call(api: Api, url: str) -> None:
    first = made(await api.post(f"{url}/contacts", name="Synthetic B", is_primary=True))
    second = made(await api.post(f"{url}/contacts", name="Synthetic A", is_primary=True))
    assert await api.ids(f"{url}/contacts") == [second["id"], first["id"]]
    assert made(await api.get(url))["primary_contact"]["id"] == second["id"]
    left = made(await api.patch(f"{url}/contacts/{second['id']}", version=1, active=False))
    assert (left["active"], left["is_primary"]) == (False, False)
    assert made(await api.get(url))["primary_contact"] is None
    assert (await api.delete(f"{url}/contacts/{second['id']}")).status_code == 204


async def test_a_contact_is_reached_through_its_supplier(
    api: Api, url: str, office: PurchasingOffice
) -> None:
    contact_id = await office.contact(await office.supplier())
    response = await api.patch(f"{url}/contacts/{contact_id}", version=1, name="Synthetic")
    assert error_code(response) == (404, "not_found")


async def test_a_supplier_has_so_many_contacts(
    api: Api, url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(contacts, "MAX_CONTACTS", 1)
    made(await api.post(f"{url}/contacts", name="Synthetic"))
    full = await api.post(f"{url}/contacts", name="Synthetic")
    assert error_code(full) == (409, "procurement.list_full")


async def test_evaluations_add_up_to_a_performance(api: Api, url: str, manager_id: str) -> None:
    path = f"{url}/evaluations"
    old = made(await api.post(path, evaluated_on="2026-01-01", **SCORES))
    scores = {"quality": 4, "delivery": 3, "price": 4, "service": 4}
    new = made(await api.post(path, evaluated_on="2026-02-01", comment="Synthetic", **scores))
    assert new["created_by"]["id"] == manager_id
    assert await api.ids(path) == [new["id"], old["id"]]
    assert made(await api.get(url))["performance"] == {
        "overall": "3.8",
        "quality": "4.5",
        "delivery": "2.5",
        "price": "4.0",
        "service": "4.0",
        "count": 2,
    }
    assert (await api.delete(f"{path}/{old['id']}")).status_code == 204
    assert made(await api.get(url))["performance"]["count"] == 1


async def test_what_an_evaluation_says(api: Api, url: str) -> None:
    path = f"{url}/evaluations"
    later = (datetime.now(UTC) + timedelta(days=3)).date().isoformat()
    ahead = await api.post(path, evaluated_on=later, **SCORES)
    assert field_errors(ahead) == {("evaluated_on", "out_of_range")}
    wrong = await api.post(path, evaluated_on="2026-01-01", **(SCORES | {"quality": 6}))
    assert field_errors(wrong) == {("quality", "out_of_range")}
