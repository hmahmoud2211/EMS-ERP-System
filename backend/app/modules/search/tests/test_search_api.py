"""`GET /search`: what matches, in which order, and how it shows (D-094)."""

import uuid
from typing import Any

import httpx
import pytest

from app.modules.approvals.tests.requests import numbered_request
from app.modules.approvals.tests.support import Person
from app.modules.calendar.tests.support import Agenda, ahead
from app.modules.documents.tests.support import Library
from app.modules.employees.tests.factories import rename
from app.modules.search.service import MAX_WORDS
from app.modules.search.tests.support import (
    CALENDAR_VIEW,
    DIRECTORY_VIEW,
    DOCUMENT,
    DOCUMENTS_VIEW,
    EMPLOYEE,
    EVENT,
    REQUEST,
    REQUESTS_CREATE,
    SEARCH,
    Switches,
    found,
    search,
)
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

EVERYTHING = (DIRECTORY_VIEW, DOCUMENTS_VIEW, REQUESTS_CREATE)


@pytest.fixture
async def reader(library: Library) -> Person:
    return await library.person()


@pytest.fixture
def caller(library: Library, reader: Person) -> Caller:
    """Somebody who may use every source."""
    return library.caller(reader, *EVERYTHING)


async def _rename(library: Library, person: Person, **names: str | None) -> None:
    await rename(library.session, person.employee_id, **names)


async def _request(library: Library, requester: Person, number: str) -> uuid.UUID:
    names = {"name_en": "Synthetic site visit", "name_ar": "زيارة موقع"}
    return await numbered_request(
        library.session, library.organization_id, requester, number, **names
    )


async def test_finds_records_of_every_module_at_once(
    client: httpx.AsyncClient, library: Library, caller: Caller, reader: Person
) -> None:
    colleague = await library.person()
    await _rename(library, colleague, full_name_en="Zeta Synthetic", full_name_ar="زيتا تجريبي")
    document = await library.document(reader, title="Zeta pump manual", number="DOC-9")
    request = await _request(library, reader, "REQ-ZETA-1")

    body = await search(client, caller, "zeta")
    items = {item["entity_type"]: item for item in body["items"]}
    assert items[EMPLOYEE] == {
        "entity_type": EMPLOYEE,
        "entity_id": str(colleague.employee_id),
        "title": "Zeta Synthetic",
        "subtitle": items[EMPLOYEE]["subtitle"],
        "starts_at": None,
        "link": f"/directory/{colleague.employee_id}",
    }
    assert items[EMPLOYEE]["subtitle"]
    assert items[DOCUMENT] == {
        "entity_type": DOCUMENT,
        "entity_id": str(document),
        "title": "Zeta pump manual",
        "subtitle": "DOC-9",
        "starts_at": None,
        "link": f"/documents/{document}",
    }
    assert items[REQUEST] == {
        "entity_type": REQUEST,
        "entity_id": str(request),
        "title": "Synthetic site visit",
        "subtitle": "REQ-ZETA-1",
        "starts_at": None,
        "link": f"/requests/{request}",
    }
    assert (len(body["items"]), body["has_more"]) == (3, False)


async def test_shows_where_and_when_an_event_is(
    client: httpx.AsyncClient, library: Library, agenda: Agenda
) -> None:
    organizer = await library.person()
    starts_at = ahead(days=3, hour=9)
    event = await agenda.event(
        organizer, title="Zeta handover", location="Site office", starts_at=starts_at
    )
    body = await search(client, agenda.caller(organizer, CALENDAR_VIEW), "zeta office")
    assert body["items"] == [
        {
            "entity_type": EVENT,
            "entity_id": str(event),
            "title": "Zeta handover",
            "subtitle": "Site office",
            "starts_at": f"{starts_at:%Y-%m-%dT%H:%M:%SZ}",
            "link": f"/calendar/{event}",
        }
    ]


async def test_shows_the_names_in_the_callers_language(
    client: httpx.AsyncClient, library: Library, caller: Caller, reader: Person
) -> None:
    await _rename(library, reader, full_name_en="Zeta Synthetic", full_name_ar="زيتا تجريبي")
    await _request(library, reader, "REQ-ZETA-1")
    body = await search(client, caller, "zeta", language="ar")
    titles = {item["entity_type"]: item["title"] for item in body["items"]}
    assert titles == {EMPLOYEE: "زيتا تجريبي", REQUEST: "زيارة موقع"}


@pytest.mark.parametrize(
    ("title", "term", "expected"),
    [
        ("Chiller plant drawings", "PLANT", True),
        ("Chiller plant drawings", "drawings chiller", True),  # In any order.
        ("Chiller plant drawings", "chil draw", True),  # Parts of words.
        ("Chiller plant drawings", "chiller pump", False),  # Every word has to be there.
        ("محطة معالجة المياه", "محطه", True),
        ("محطة معالجة المياه", "مُعالَجة", True),
        ("لوحات التحكم ٢٠٢٦", "2026", True),
        ("Panel 100% loaded", "100%", True),
        ("Panel 100 loaded", "100%", False),
    ],
)
async def test_a_record_matches_when_every_word_is_in_it(
    client: httpx.AsyncClient,
    library: Library,
    caller: Caller,
    reader: Person,
    title: str,
    term: str,
    expected: bool,
) -> None:
    document = await library.document(reader, title=title)
    assert await found(client, caller, term) == ([document] if expected else [])


async def test_finds_a_document_by_its_number_and_a_person_by_email(
    client: httpx.AsyncClient, library: Library, caller: Caller, reader: Person
) -> None:
    document = await library.document(reader, number="DOC-2026-00042")
    assert await found(client, caller, "2026-00042") == [document]
    await _rename(library, reader, work_email="zeta@example.com")
    assert await found(client, caller, "zeta@example") == [reader.employee_id]


async def test_never_finds_a_person_by_their_code(
    client: httpx.AsyncClient, library: Library, caller: Caller, reader: Person
) -> None:
    """The directory doesn't show it."""
    await _rename(library, reader, employee_code="SECRETCODE1")
    assert await found(client, caller, "secretcode1") == []


async def test_a_changed_record_is_found_by_its_new_text_at_once(
    client: httpx.AsyncClient, library: Library, caller: Caller, reader: Person
) -> None:
    await _rename(library, reader, full_name_en="Alpha Synthetic")
    await _rename(library, reader, full_name_en="Omega Synthetic")
    assert await found(client, caller, "omega") == [reader.employee_id]
    assert await found(client, caller, "alpha") == []


async def test_the_closest_matches_come_first(
    client: httpx.AsyncClient, library: Library, caller: Caller, reader: Person
) -> None:
    """A whole word, then the start of one, then its middle; of two whole words, the title that
    says less besides."""
    middle = await library.document(reader, title="Unpumped line", number="D1")
    start = await library.document(reader, title="Pumping line", number="D2")
    long = await library.document(reader, title="Pump station maintenance manual", number="D3")
    short = await library.document(reader, title="Pump manual", number="D4")
    assert await found(client, caller, "pump") == [short, long, start, middle]


async def test_the_best_are_chosen_across_modules(
    client: httpx.AsyncClient, library: Library, caller: Caller, reader: Person
) -> None:
    await _rename(library, reader, full_name_en="Unpumped Synthetic")
    document = await library.document(reader, title="Pump", number="D1")
    body = await search(client, caller, "pump", limit=1)
    assert [item["entity_id"] for item in body["items"]] == [str(document)]
    assert body["has_more"] is True


async def test_matches_of_different_modules_mix_by_rank(
    client: httpx.AsyncClient, library: Library, caller: Caller, reader: Person
) -> None:
    """Among whole words too, the record that says less besides comes first, whatever its age."""
    best = await library.document(reader, title="Pump", number="D1")
    last = await library.document(reader, title="Unpumped line", number="D2")
    colleague = await library.person()
    await _rename(library, colleague, full_name_en="Pump Synthetic Person", full_name_ar=None)
    assert await found(client, caller, "pump") == [best, colleague.employee_id, last]


@pytest.mark.parametrize(
    ("best", "others"),
    [
        ("Pump station manual", "Pump station maintenance manual for the northern plant"),
        ("Pump station maintenance manual", "Pumpx"),  # A short title, but not a whole word.
    ],
)
async def test_the_best_match_is_found_before_the_rest_are_left_out(
    client: httpx.AsyncClient,
    library: Library,
    caller: Caller,
    reader: Person,
    best: str,
    others: str,
) -> None:
    """With more matches on both sides of it in age than the answer has room for."""
    for number in ("D1", "D2"):
        await library.document(reader, title=others, number=number)
    document = await library.document(reader, title=best, number="D3")
    for number in ("D4", "D5"):
        await library.document(reader, title=others, number=number)
    assert await found(client, caller, "pump", limit=1) == [document]


async def test_ranks_by_the_normalized_words(
    client: httpx.AsyncClient, library: Library, caller: Caller, reader: Person
) -> None:
    """The word as typed ends in another letter than the one it is stored with."""
    whole = await library.document(reader, title="محطة مياه القاهرة الكبرى", number="D1")
    part = await library.document(reader, title="محطهم", number="D2")
    assert await found(client, caller, "محطة") == [whole, part]


async def test_shows_a_person_over_their_position_or_else_their_department(
    client: httpx.AsyncClient, library: Library, caller: Caller, reader: Person
) -> None:
    def subtitle(body: dict[str, Any]) -> str:
        [item] = body["items"]
        text: str = item["subtitle"]
        return text

    await _rename(library, reader, full_name_en="Zeta Synthetic")
    assert subtitle(await search(client, caller, "zeta")).startswith("Synthetic Engineer")
    await _rename(library, reader, job_position_id=None)
    assert subtitle(await search(client, caller, "zeta")).startswith("Synthetic Department")


async def test_says_when_there_is_more(
    client: httpx.AsyncClient, library: Library, caller: Caller, reader: Person
) -> None:
    documents = [await library.document(reader, title="Pump", number=f"D{n}") for n in range(3)]
    body = await search(client, caller, "pump", limit=2)
    # Among equals, the newest first.
    assert [item["entity_id"] for item in body["items"]] == [
        str(documents[2]),
        str(documents[1]),
    ]
    assert body["has_more"] is True
    assert (await search(client, caller, "pump", limit=3))["has_more"] is False


async def test_only_the_types_asked_for(
    client: httpx.AsyncClient, library: Library, caller: Caller, reader: Person
) -> None:
    await _rename(library, reader, full_name_en="Zeta Synthetic")
    document = await library.document(reader, title="Zeta")
    request = await _request(library, reader, "ZETA-1")
    assert await found(client, caller, "zeta", entity_type=[DOCUMENT]) == [document]
    both = await found(client, caller, "zeta", entity_type=[DOCUMENT, REQUEST, DOCUMENT])
    assert sorted(both) == sorted([document, request])


async def test_words_after_the_eighth_are_ignored(
    client: httpx.AsyncClient, library: Library, caller: Caller, reader: Person
) -> None:
    words = [f"w{n}" for n in range(MAX_WORDS)]
    document = await library.document(reader, title=" ".join(words))
    assert await found(client, caller, " ".join([*words, "missing"])) == [document]


@pytest.mark.parametrize(
    ("params", "field", "code"),
    [
        ({}, "q", "required"),
        ({"q": "a"}, "q", "too_short"),
        ({"q": " a "}, "q", "too_short"),
        ({"q": "a" * 101}, "q", "too_long"),
        ({"q": "pump", "limit": 0}, "limit", "out_of_range"),
        ({"q": "pump", "limit": 51}, "limit", "out_of_range"),
        ({"q": "pump", "entity_type": "crm.lead"}, "entity_type", "invalid_choice"),
    ],
)
async def test_refuses_a_query_that_makes_no_sense(
    client: httpx.AsyncClient, caller: Caller, params: dict[str, Any], field: str, code: str
) -> None:
    response = await client.get(SEARCH, params=params, headers=caller.headers)
    assert error_code(response) == (400, "invalid_query_parameter")
    assert field_errors(response) == {(field, code)}


async def test_a_module_that_is_off_finds_nothing(
    client: httpx.AsyncClient,
    library: Library,
    caller: Caller,
    reader: Person,
    switches: Switches,
) -> None:
    await _rename(library, reader, full_name_en="Zeta Synthetic")
    await library.document(reader, title="Zeta")
    await _request(library, reader, "ZETA-1")
    switches.off[library.organization_id] = {"documents", "approvals"}
    assert await found(client, caller, "zeta") == [reader.employee_id]
    assert await found(client, caller, "zeta", entity_type=DOCUMENT) == []
