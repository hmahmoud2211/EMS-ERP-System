"""`created_by_id` and `updated_by_id` come from the signed-in user of the request (D-066)."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.request_context import user_id_var
from app.modules.organizations.tests.factories import OrganizationFactory
from app.modules.users.tests.factories import UserFactory


async def test_stamps_the_author_of_new_and_changed_records(db_session: AsyncSession) -> None:
    creator = await UserFactory().create(db_session)
    editor = await UserFactory().create(db_session)
    creator_id, editor_id = creator.id, editor.id

    token = user_id_var.set(str(creator_id))
    try:
        organization = await OrganizationFactory().create(db_session)
        assert (organization.created_by_id, organization.updated_by_id) == (creator_id, creator_id)

        user_id_var.set(str(editor_id))
        organization.legal_name_en = "Synthetic Renamed Company (test data)"
        await db_session.flush()
        assert (organization.created_by_id, organization.updated_by_id) == (creator_id, editor_id)

        untouched_version = organization.version
        await db_session.flush()
        assert organization.version == untouched_version
    finally:
        user_id_var.reset(token)


async def test_changes_outside_a_request_have_no_author(db_session: AsyncSession) -> None:
    assert user_id_var.get() is None
    organization = await OrganizationFactory().create(db_session)
    assert (organization.created_by_id, organization.updated_by_id) == (None, None)


async def test_an_unchanged_record_keeps_its_last_author(db_session: AsyncSession) -> None:
    author = await UserFactory().create(db_session)
    organization = await OrganizationFactory().create(db_session, created_by_id=author.id)
    token = user_id_var.set(str(uuid.uuid7()))
    try:
        db_session.add(organization)
        await db_session.flush()
        assert organization.updated_by_id is None
    finally:
        user_id_var.reset(token)
