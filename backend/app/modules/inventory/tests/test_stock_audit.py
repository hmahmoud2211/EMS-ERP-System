"""The audit trail shows that stock moved, and never what it cost (D-162): `audit.view` reaches
people whom `inventory.valuation.view` doesn't."""

import json

from sqlalchemy import select

from app.modules.inventory.tests.floor import Floor, done
from app.shared.models.audit import AuditEvent
from app.shared.models.audited import REDACTED


async def test_the_trail_keeps_no_cost(floor: Floor) -> None:
    product_id = await floor.stockroom.product()
    done(await floor.receive(product_id, "3", unit_cost="417.13"))
    statement = select(AuditEvent).where(
        AuditEvent.organization_id == floor.stockroom.organization_id
    )
    events = (await floor.stockroom.session.execute(statement)).scalars().all()
    [moved] = [event for event in events if event.entity_type == "inventory.stock_move"]
    after = (moved.changes or {})["after"]
    assert (after["unit_cost"], after["value"]) == (REDACTED, REDACTED)
    recorded = json.dumps([[event.changes, event.details] for event in events], default=str)
    assert "417.13" not in recorded
    assert "1251.39" not in recorded
