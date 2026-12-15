"""`sync-permissions`: the catalogue follows the code, and a second run changes nothing."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cli.permissions import describe, sync
from app.cli.runtime import Runtime
from app.modules.access.models import Permission
from app.modules.access.services.sync import SyncReport


async def test_a_second_run_changes_nothing(runtime: Runtime, db_session: AsyncSession) -> None:
    await sync(runtime)

    assert await sync(runtime) == "Permissions are up to date. Nothing changed."
    codes = set((await db_session.execute(select(Permission.code))).scalars())
    assert set(runtime.registry.permissions) <= codes


def test_the_report_lists_each_kind_of_change() -> None:
    report = SyncReport(added=("a.read", "b.read"), refreshed=(), deprecated=("c.read",))
    assert describe(report) == "Added (2): a.read, b.read\nDeprecated (1): c.read"
    assert describe(SyncReport((), ("d.read",), ())) == "Refreshed (1): d.read"
    assert describe(SyncReport((), (), ())) == "Permissions are up to date. Nothing changed."
