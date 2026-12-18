"""Whom the module tells: whoever is put in charge of a quotation by somebody else (D-126)."""

import uuid

import httpx

from app.modules.notifications.tests.support import told_about
from app.modules.sales.tests.support import QUOTATIONS, Quoting
from app.shared.registries import ModuleRegistry
from tests.support.access import Caller
from tests.support.jobs import dispatch


async def test_tells_whoever_is_put_in_charge_by_somebody_else(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller, registry: ModuleRegistry
) -> None:
    first, second = await quoting.person(), await quoting.person()
    customer_id = str(await quoting.office.customer(first))
    body = {"customer_id": customer_id, "title": "Synthetic chillers", "currency_code": "EGP"}
    mine = await client.post(QUOTATIONS, json=body, headers=manager.headers)
    theirs = await client.post(
        QUOTATIONS, json=body | {"owner_user_id": str(first.user_id)}, headers=manager.headers
    )
    assert (mine.status_code, theirs.status_code) == (201, 201), theirs.text
    quotation_id = uuid.UUID(theirs.json()["id"])
    await dispatch(quoting.session, registry)
    handed_on = {"version": theirs.json()["version"], "owner_user_id": str(second.user_id)}
    changed = await client.patch(
        f"{QUOTATIONS}/{quotation_id}", json=handed_on, headers=manager.headers
    )
    assert changed.status_code == 200, changed.text
    await dispatch(quoting.session, registry)
    # Nobody is told what they did themselves.
    assert await told_about(quoting.session, uuid.UUID(mine.json()["id"])) == []
    told = await told_about(quoting.session, quotation_id)
    assert [each.recipient_user_id for each in told] == [first.user_id, second.user_id]
    number = theirs.json()["number"]
    assert {(each.link, each.params["name"]) for each in told} == {
        (f"/sales/quotations/{quotation_id}", f"{number} · Synthetic chillers")
    }
