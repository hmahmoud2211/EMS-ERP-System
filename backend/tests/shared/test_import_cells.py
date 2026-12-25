"""How the cells of a file to import are read (D-112, D-174)."""

import pytest

from app.shared.services.imports.cells import as_choice, as_codes


@pytest.mark.parametrize(
    ("cell", "codes"),
    [
        ("cab", ["CAB"]),
        ("CAB, sen;VAL", ["CAB", "SEN", "VAL"]),
        ("CAB\u060c SEN\u061b VAL", ["CAB", "SEN", "VAL"]),
        ("CAB,, cab,", ["CAB"]),
    ],
)
def test_several_codes_in_a_cell_each_once(cell: str, codes: list[str]) -> None:
    assert as_codes(cell) == codes


@pytest.mark.parametrize("cell", ["spare_part", "Spare part", "SPARE-PART", "spare  part"])
def test_a_choice_of_several_words(cell: str) -> None:
    assert as_choice(cell) == "spare_part"
