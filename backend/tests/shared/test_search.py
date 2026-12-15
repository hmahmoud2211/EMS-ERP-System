"""The kernel of global search: what modules may register, and how texts are compared (D-094)."""

import uuid
from typing import Any

import pytest
from sqlalchemy import func, literal, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.models import Employee
from app.shared.services.query import containing, normalized
from app.shared.services.search import Found, SearchRegistry, SearchRegistryError, SearchSource


async def _nothing(*_: object) -> None:
    return None


async def _undescribed(*_: object) -> list[Found]:
    return []


def _source(entity_type: str = "crm.lead", link: str = "/leads/{id}") -> SearchSource[Any]:
    return SearchSource(
        entity_type, link, Employee.id, Employee.search_text, _nothing, _undescribed
    )


def test_a_module_registers_its_own_sources_once() -> None:
    registry = SearchRegistry()
    registry.add_sources("crm", _source())
    assert list(registry.sources) == ["crm.lead"]
    with pytest.raises(SearchRegistryError, match="outside module"):
        registry.add_sources("sales", _source("crm.account"))
    with pytest.raises(SearchRegistryError, match="already registered"):
        registry.add_sources("crm", _source())


@pytest.mark.parametrize("entity_type", ["lead", "crm.Lead", "crm.lead.note"])
def test_an_entity_type_is_module_dot_entity(entity_type: str) -> None:
    with pytest.raises(ValueError, match=r"<module>\.<entity>"):
        _source(entity_type)


def test_a_link_is_a_route_of_the_app() -> None:
    with pytest.raises(ValueError, match=r"Search source 'crm\.lead'"):
        _source(link="https://example.com/{id}")


@pytest.mark.parametrize(
    ("found", "english", "arabic"),
    [
        (Found("Pump", "مضخة", "Water", "مياه"), ("Pump", "Water"), ("مضخة", "مياه")),
        (Found("Pump", None, None, "مياه"), ("Pump", "مياه"), ("Pump", "مياه")),
        (Found(None, "مضخة"), ("مضخة", None), ("مضخة", None)),
        (Found.plain("Pump", "DOC-1"), ("Pump", "DOC-1"), ("Pump", "DOC-1")),
    ],
)
def test_a_result_shows_in_the_readers_language_or_the_one_it_has(
    found: Found, english: tuple[str, str | None], arabic: tuple[str, str | None]
) -> None:
    assert (found.title("en"), found.subtitle("en")) == english
    assert (found.title("ar"), found.subtitle("ar")) == arabic


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Chiller PLANT", "chiller plant"),
        ("ÉLAN", "élan"),
        ("أحمد إبراهيم آدم ٱلله", "احمد ابراهيم ادم الله"),
        ("مُحَمَّد", "محمد"),
        ("محـــمد", "محمد"),
        ("شكراً", "شكرا"),
        ("مستشفى", "مستشفي"),
        ("محطة", "محطه"),
        ("مسؤول شؤون", "مسوول شوون"),
        ("هيئة", "هييه"),
        ("علی کریم", "علي كريم"),  # The Persian yaa and kaf, as some keyboards type them.
        ("٢٠٢٦ ۱۴", "2026 14"),
        ("ﻻ", "لا"),  # A presentation form, as some PDFs copy them.
        ("\u200fDOC\u200e-1", "doc-1"),
        ("", ""),
    ],
)
async def test_what_makes_no_difference(db_session: AsyncSession, text: str, expected: str) -> None:
    assert await db_session.scalar(select(normalized(text))) == expected
    # Normalizing again changes nothing, so a column may hold what it returned.
    assert await db_session.scalar(select(normalized(expected))) == expected


@pytest.mark.parametrize(
    ("text", "part", "expected"),
    [
        ("water plant", "ater PL", True),
        ("water plant", "waterplant", False),
        ("محطه مياه", "محطة", True),
        ("100% done", "0%", True),
        ("100 done", "0%", False),
        ("100 done", "0\uff05", False),  # A full-width sign, which normalizes to the plain one.
        ("pump_a", "p_a", True),
        ("pumpxa", "p_a", False),
        ("a_bxc", "a_b_c", False),  # The second wildcard too.
        (r"c:\plans", r":\p", True),
        ("c:plans", r":\p", False),
    ],
)
async def test_a_part_matches_literally(
    db_session: AsyncSession, text: str, part: str, expected: bool
) -> None:
    assert await db_session.scalar(select(containing(literal(text), part))) is expected


async def test_similarity_counts_arabic_letters(db_session: AsyncSession) -> None:
    """Under a `C` locale PostgreSQL takes Arabic letters for punctuation, and ranks nothing."""
    close = await db_session.scalar(select(func.word_similarity("محطه", "محطه مياه القاهره")))
    assert close == 1


async def test_a_search_text_follows_its_record_and_stays_out_of_it(
    db_session: AsyncSession,
) -> None:
    """PostgreSQL derives it, so it is never loaded and never in the audit trail."""
    assert "search_text" in Employee.__table__.columns
    column = Employee.__table__.columns["search_text"]
    assert column.computed is not None
    assert Employee.__mapper__.attrs["search_text"].deferred
    statement = str(select(Employee).where(Employee.id == uuid.uuid7()))
    assert "search_text" not in statement.partition("FROM")[0]
