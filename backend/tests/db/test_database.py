"""The test harness, the application role's privileges (D-045), and the base model mixins."""

from datetime import UTC

import pytest
from sqlalchemy import func, select, text, update
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.exc import StaleDataError

from app.core.config import Settings
from tests.support.factories import QueryItemFactory
from tests.support.models import QueryItem


async def test_runs_as_the_application_role_with_utc_sessions(
    db_session: AsyncSession, settings: Settings
) -> None:
    role, timezone = (
        await db_session.execute(text("SELECT current_user, current_setting('TimeZone')"))
    ).one()
    assert (role, timezone) == (settings.database_app_role, "UTC")


async def test_the_application_role_cannot_change_the_schema(db_session: AsyncSession) -> None:
    with pytest.raises(ProgrammingError, match="permission denied"):
        await db_session.execute(text("CREATE TABLE synthetic_intruder (id int)"))


async def test_the_application_role_cannot_touch_migration_state(db_session: AsyncSession) -> None:
    with pytest.raises(ProgrammingError, match="permission denied"):
        await db_session.execute(text("DELETE FROM alembic_version"))


async def test_a_committing_service_cannot_leak_data_into_other_tests(
    db_session: AsyncSession, query_items: QueryItemFactory
) -> None:
    await query_items.create(db_session, name="Synthetic leak probe")
    await db_session.commit()  # Releases a savepoint; the outer transaction still rolls back.
    count = await db_session.scalar(select(func.count()).select_from(QueryItem))
    assert count == 1


async def test_each_test_starts_with_empty_tables(db_session: AsyncSession) -> None:
    assert await db_session.scalar(select(func.count()).select_from(QueryItem)) == 0


async def test_mixins_set_a_uuid7_id_utc_timestamps_and_version_one(
    db_session: AsyncSession, query_items: QueryItemFactory
) -> None:
    item = await query_items.create(db_session)
    await db_session.refresh(item)
    assert item.id.version == 7
    assert item.created_at.tzinfo is not None
    assert item.created_at.utcoffset() == UTC.utcoffset(None)
    assert item.version == 1


async def test_every_update_increments_the_version(
    db_session: AsyncSession, query_items: QueryItemFactory
) -> None:
    item = await query_items.create(db_session)
    item.priority += 1
    await db_session.flush()
    assert item.version == 2


async def test_a_stale_update_raises_stale_data_error(
    db_session: AsyncSession, query_items: QueryItemFactory
) -> None:
    item = await query_items.create(db_session)
    # Someone else updates the row and bumps its version behind this session's back.
    await db_session.execute(
        update(QueryItem)
        .where(QueryItem.id == item.id)
        .values(version=QueryItem.version + 1)
        .execution_options(synchronize_session=False)
    )
    item.priority += 1
    with pytest.raises(StaleDataError):
        await db_session.flush()


def test_constraint_names_follow_the_naming_convention() -> None:
    table = QueryItem.metadata.tables["fixture_query_items"]
    assert table.primary_key.name == "pk_fixture_query_items"
