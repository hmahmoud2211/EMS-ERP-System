"""Database rules of documents, versions, folders, and the lists they refer to (DATABASE_SCHEMA
§11)."""

import uuid
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.documents.models import (
    Document,
    DocumentCategory,
    DocumentFolder,
    DocumentVersion,
    RetentionPolicy,
)
from app.modules.documents.tests.support import Library
from tests.support.constraints import violated_constraint


@pytest.mark.parametrize(
    ("overrides", "constraint"),
    [
        ({"confidentiality": "secret"}, "ck_documents_confidentiality"),
        ({"status": "lost"}, "ck_documents_status"),
        ({"remind_days_before": 366}, "ck_documents_remind_days_before_range"),
        ({"remind_days_before": -1}, "ck_documents_remind_days_before_range"),
        ({"description": "x" * 2001}, "ck_documents_description_length"),
    ],
)
async def test_document_rules(
    db_session: AsyncSession, library: Library, overrides: dict[str, Any], constraint: str
) -> None:
    owner = await library.person()
    values: dict[str, Any] = {"confidentiality": "internal", "status": "draft", "tags": []}
    record = Document(
        id=uuid.uuid7(),
        organization_id=library.organization_id,
        number="DOC-TEST",
        title="Synthetic document",
        owner_user_id=owner.user_id,
        **(values | overrides),
    )
    assert await violated_constraint(db_session, record) == constraint


@pytest.mark.parametrize("column", ["folder_id", "category_id", "retention_policy_id"])
async def test_a_document_refers_only_to_its_own_organization(
    db_session: AsyncSession, library: Library, elsewhere: Library, column: str
) -> None:
    owner = await library.person()
    theirs = {
        "folder_id": await elsewhere.folder(),
        "category_id": await elsewhere.category(),
        "retention_policy_id": await elsewhere.policy(),
    }
    record = Document(
        id=uuid.uuid7(),
        organization_id=library.organization_id,
        number="DOC-TEST",
        title="Synthetic document",
        owner_user_id=owner.user_id,
        confidentiality="internal",
        status="draft",
        tags=[],
        **{column: theirs[column]},
    )
    assert (await violated_constraint(db_session, record)).startswith(
        f"fk_documents_organization_id_{column}"
    )


async def test_a_number_is_used_once(db_session: AsyncSession, library: Library) -> None:
    owner = await library.person()
    await library.document(owner, number="DOC-TEST")
    record = Document(
        id=uuid.uuid7(),
        organization_id=library.organization_id,
        number="DOC-TEST",
        title="Synthetic document",
        owner_user_id=owner.user_id,
        confidentiality="internal",
        status="draft",
        tags=[],
    )
    assert await violated_constraint(db_session, record) == "uq_documents_organization_id_number"


async def test_versions_share_neither_a_number_nor_a_file(
    db_session: AsyncSession, library: Library
) -> None:
    owner = await library.person()
    document_id, other_id = await library.document(owner), await library.document(owner)
    file_id = await library.version(document_id, owner)

    def version(document: uuid.UUID, number: int, file: uuid.UUID) -> DocumentVersion:
        return DocumentVersion(
            id=uuid.uuid7(),
            organization_id=library.organization_id,
            document_id=document,
            version_no=number,
            file_id=file,
        )

    free = await library.upload(owner)
    cases = {
        version(document_id, 2, free): "uq_document_versions_document_id_version_no",
        version(other_id, 2, file_id): "uq_document_versions_file_id",
        version(other_id, 0, free): "ck_document_versions_version_no_positive",
    }
    for record, constraint in cases.items():
        assert await violated_constraint(db_session, record) == constraint


async def test_folder_rules(db_session: AsyncSession, library: Library, elsewhere: Library) -> None:
    await library.folder("Projects")
    folder_id = uuid.uuid7()
    cases: list[tuple[dict[str, Any], str]] = [
        ({"name": "PROJECTS"}, "uq_document_folders_name"),
        ({"parent_id": folder_id}, "ck_document_folders_not_its_own_parent"),
        ({"confidentiality": "secret"}, "ck_document_folders_confidentiality"),
        (
            {"parent_id": await elsewhere.folder()},
            "fk_document_folders_organization_id_parent_id_document_folders",
        ),
    ]
    for overrides, constraint in cases:
        values = {"id": folder_id, "name": "Synthetic"} | overrides
        record = DocumentFolder(organization_id=library.organization_id, **values)
        assert await violated_constraint(db_session, record) == constraint


async def test_catalog_rules(db_session: AsyncSession, library: Library) -> None:
    policy = {"code": "kept", "name_en": "Kept", "retain_days": 30, "action": "review"}
    cases: list[tuple[type[Any], dict[str, Any], str]] = [
        (RetentionPolicy, policy | {"retain_days": 0}, "ck_retention_policies_retain_days_range"),
        (RetentionPolicy, policy | {"action": "burn"}, "ck_retention_policies_action"),
        (RetentionPolicy, policy | {"code": "Kept"}, "ck_retention_policies_code_format"),
        (RetentionPolicy, policy | {"name_en": None}, "ck_retention_policies_name_present"),
        (DocumentCategory, {"code": "kept"}, "ck_document_categories_name_present"),
        (
            DocumentCategory,
            {"code": "Kept", "name_en": "Kept"},
            "ck_document_categories_code_format",
        ),
    ]
    for model, values, constraint in cases:
        record = model(id=uuid.uuid7(), organization_id=library.organization_id, **values)
        assert await violated_constraint(db_session, record) == constraint
