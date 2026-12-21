"""Whom the module tells (D-130): whoever is put in charge of a contract by somebody else, and the
owner before a guarantee expires or a warranty ends, once for each day."""

import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Any

import httpx

from app.modules.contracts.enums import ContractStatus
from app.modules.contracts.services.reminders import remind
from app.modules.contracts.tests.support import CONTRACTS, Contracting
from app.modules.notifications.tests.support import told_about
from app.shared.registries import ModuleRegistry
from app.shared.services.jobs import JobContext
from tests.support.access import Caller
from tests.support.jobs import dispatch

DAY = date(2030, 3, 6)


def on(day: date) -> datetime:
    return datetime(day.year, day.month, day.day, 9, tzinfo=UTC)


async def test_tells_whoever_is_put_in_charge_by_somebody_else(
    client: httpx.AsyncClient,
    contracting: Contracting,
    manager: Caller,
    registry: ModuleRegistry,
) -> None:
    first = await contracting.person()
    quotation_id = await contracting.quoting.quotation(first, "accepted")
    created = await client.post(
        CONTRACTS, json={"quotation_id": str(quotation_id)}, headers=manager.headers
    )
    assert created.status_code == 201, created.text
    contract_id = uuid.UUID(created.json()["id"])
    await dispatch(contracting.session, registry)
    told = await told_about(contracting.session, contract_id)
    assert [(each.recipient_user_id, each.link) for each in told] == [
        (first.user_id, f"/contracts/{contract_id}")
    ]


async def test_reminds_of_a_guarantee_once_for_each_day_it_expires(
    contracting: Contracting, jobs: JobContext, registry: ModuleRegistry
) -> None:
    owner = await contracting.person()
    contract_id = await contracting.contract(owner, ContractStatus.ACTIVE)
    guarantee_id = await contracting.guarantee(contract_id, expires_on=DAY, remind_days_before=10)
    released = await contracting.guarantee(contract_id, expires_on=DAY, remind_days_before=10)
    await contracting.release(released)
    assert await remind(jobs, on(DAY - timedelta(days=11))) == 0
    assert await remind(jobs, on(DAY - timedelta(days=10))) == 1
    assert await remind(jobs, on(DAY - timedelta(days=9))) == 0
    assert await remind(jobs, on(DAY + timedelta(days=1))) == 0
    await dispatch(contracting.session, registry)
    told = await told_about(contracting.session, contract_id)
    assert [(each.recipient_user_id, each.link) for each in told] == [
        (owner.user_id, f"/contracts/{contract_id}")
    ]
    assert guarantee_id != released


async def test_reminds_of_the_end_of_a_completed_contracts_warranty(
    contracting: Contracting, jobs: JobContext, registry: ModuleRegistry
) -> None:
    owner = await contracting.person()
    values: dict[str, Any] = {"warranty_ends_on": DAY, "warranty_remind_days_before": 30}
    completed = await contracting.contract(owner, ContractStatus.COMPLETED, **values)
    await contracting.contract(owner, ContractStatus.TERMINATED, **values)
    assert await remind(jobs, on(DAY - timedelta(days=30))) == 1
    assert await remind(jobs, on(DAY)) == 0
    await dispatch(contracting.session, registry)
    told = await told_about(contracting.session, completed)
    assert [each.recipient_user_id for each in told] == [owner.user_id]
