"""What modules declare about files: purposes, kinds, limits, and who may read (D-092)."""

import uuid
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.shared.services.files.kinds import (
    ALL_KINDS,
    DWG,
    JPEG,
    PDF,
    FileCategory,
    FilePurpose,
    max_bytes,
)
from app.shared.services.files.registry import FileRegistry, FileRegistryError

PHOTO = FilePurpose("probes.photo", (JPEG,))


async def _nobody(_: AsyncSession, __: Any, ___: uuid.UUID) -> bool:
    return False


def test_a_purpose_knows_only_its_own_kinds() -> None:
    assert PHOTO.kind("image/jpeg") is JPEG
    assert PHOTO.kind("application/pdf") is None


@pytest.mark.parametrize(
    ("code", "kinds"), [("photo", (JPEG,)), ("probes.Photo", (JPEG,)), ("probes.photo", ())]
)
def test_a_purpose_needs_a_module_a_name_and_kinds(code: str, kinds: tuple[Any, ...]) -> None:
    with pytest.raises(ValueError, match="File purpose"):
        FilePurpose(code, kinds)


def test_each_module_registers_its_own_once() -> None:
    registry = FileRegistry()
    registry.add_purposes("probes", PHOTO)
    registry.add_owner("probes", "probes.record", _nobody)
    assert registry.purposes == {"probes.photo": PHOTO}
    assert registry.owners == {"probes.record": _nobody}
    with pytest.raises(FileRegistryError, match="already registered"):
        registry.add_purposes("probes", PHOTO)
    with pytest.raises(FileRegistryError, match="already registered"):
        registry.add_owner("probes", "probes.record", _nobody)
    with pytest.raises(FileRegistryError, match="outside module 'other'"):
        registry.add_purposes("other", PHOTO)
    with pytest.raises(FileRegistryError, match="outside module 'other'"):
        registry.add_owner("other", "probes.other", _nobody)


def test_only_a_record_with_an_owner_gets_more_readers() -> None:
    registry = FileRegistry()
    registry.add_owner("probes", "probes.record", _nobody)
    registry.add_reader("probes.record", _nobody)  # Any module's, unlike the rest.
    assert registry.readers == {"probes.record": [_nobody]}
    with pytest.raises(FileRegistryError, match="has no owner"):
        registry.add_reader("probes.other", _nobody)


def test_the_size_limit_follows_the_category(settings: Settings) -> None:
    limited = settings.model_copy(
        update={
            "file_max_image_bytes": 1,
            "file_max_document_bytes": 2,
            "file_max_drawing_bytes": 3,
        }
    )
    assert [max_bytes(kind, limited) for kind in (JPEG, PDF, DWG)] == [1, 2, 3]


def test_nothing_a_browser_or_a_system_would_run_is_accepted() -> None:
    extensions = {extension for kind in ALL_KINDS for extension in kind.extensions}
    assert extensions == {
        *("jpg", "jpeg", "png", "webp", "pdf", "docx", "xlsx", "pptx"),
        *("txt", "csv", "dwg", "dxf"),
    }
    assert {kind.category for kind in ALL_KINDS} == set(FileCategory)
    assert len({kind.content_type for kind in ALL_KINDS}) == len(ALL_KINDS)
