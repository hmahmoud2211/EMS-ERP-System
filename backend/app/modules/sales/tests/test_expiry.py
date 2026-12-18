"""Quotations the customer didn't answer in time expire (D-126)."""

import pytest

from app.modules.sales.services import expiry
from app.modules.sales.services.expiry import expire_quotations
from app.modules.sales.tests.support import Quoting, days
from app.shared.services.jobs import JobContext


async def test_a_sent_revision_expires_the_day_after_its_validity(
    quoting: Quoting, jobs: JobContext
) -> None:
    owner = await quoting.person()
    passed = await quoting.quotation(owner, "sent", valid_until=days(-1))
    today = await quoting.quotation(owner, "sent", valid_until=days(0))
    approved = await quoting.quotation(owner, "approved", valid_until=days(-1))
    version = (await quoting.reload(passed)).version
    assert await expire_quotations(jobs) == 1
    assert [(await quoting.reload(each)).status for each in (passed, today, approved)] == [
        "expired",
        "sent",
        "approved",
    ]
    assert (await quoting.current(passed)).status == "expired"
    # Whoever was changing it reads it again.
    assert (await quoting.reload(passed)).version == version + 1
    assert await expire_quotations(jobs) == 0
    assert await expire_quotations(jobs, days(1)) == 1


async def test_expires_in_batches(
    quoting: Quoting, jobs: JobContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(expiry, "BATCH_SIZE", 2)
    owner = await quoting.person()
    for _ in range(3):
        await quoting.quotation(owner, "sent", valid_until=days(-3))
    assert await expire_quotations(jobs) == 3
