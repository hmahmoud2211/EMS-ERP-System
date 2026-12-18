"""The audit trail keeps no cost or margin of a quotation (D-126).

`audit.view` reaches people whom `sales.quotations.cost_view` doesn't, such as `hr_manager`: the
trail shows that a cost changed, never what it is, and the approval keeps its facts out of it.
"""

import json

import httpx
from sqlalchemy import select

from app.modules.sales.tests.support import QUOTATIONS, Quoting, act
from app.shared.models.audit import AuditEvent
from app.shared.models.audited import REDACTED
from tests.support.access import Caller

LINE = {
    "kind": "engineering",
    "description": "Synthetic commissioning",
    "unit": "lot",
    "quantity": "3",
    "unit_price": "1000",
    "unit_cost": "271.83",
}
# The line's costs before and after the change, the revision's, and the margin it is sent with.
COSTS = ("271.83", "815.49", "314.15", "942.45", "1415.49", "1542.45", "2457.55", "61.44")
COSTED = {
    "sales.quotation_line": "unit_cost",
    "sales.quotation_revision": "cost_total",
    "approvals.workflow_instance": "facts",
}


async def test_the_trail_shows_that_costs_changed_never_what_they_are(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    await quoting.approved_by(await quoting.person())
    quotation_id = await quoting.quotation(await quoting.person())
    url = f"{QUOTATIONS}/{quotation_id}"
    revision = (await client.get(url, headers=manager.headers)).json()["revision"]
    body = LINE | {"section_id": revision["sections"][0]["id"]}
    added = await client.post(f"{url}/lines", json=body, headers=manager.headers)
    assert added.status_code == 201, added.text
    [line] = [
        each
        for each in added.json()["revision"]["sections"][0]["lines"]
        if each["description"] == LINE["description"]
    ]
    changed = await client.patch(
        f"{url}/lines/{line['id']}",
        json={"version": line["version"], "unit_cost": "314.15"},
        headers=manager.headers,
    )
    assert changed.status_code == 200, changed.text
    sent = await act(client, quoting, manager, quotation_id, "submit")
    assert sent.status_code == 200, sent.text
    assert sent.json()["revision"]["margin"] == "2457.5500"

    statement = select(AuditEvent).where(
        AuditEvent.organization_id == quoting.organization_id,
        AuditEvent.entity_type.in_(COSTED),
    )
    events = (await quoting.session.execute(statement)).scalars().all()
    recorded = json.dumps([[event.changes, event.details] for event in events], default=str)
    for cost in COSTS:
        assert cost not in recorded
    hidden = {
        (event.entity_type, side)
        for event in events
        for side, values in (event.changes or {}).items()
        if values.get(COSTED[str(event.entity_type)]) == REDACTED
    }
    assert hidden >= {
        ("sales.quotation_line", "after"),
        ("sales.quotation_line", "before"),
        ("sales.quotation_revision", "after"),
        ("approvals.workflow_instance", "after"),
    }
