"""File names are for people only, and can't pretend to be another type (D-092)."""

import pytest

from app.shared.models.files import FILE_NAME_MAX_LENGTH
from app.shared.services.files.names import extension, safe_name


@pytest.mark.parametrize(
    ("given", "kept"),
    [
        ("Pump test report.pdf", "Pump test report.pdf"),
        ("  تقرير المضخة.pdf ", "تقرير المضخة.pdf"),
        ("../../etc/passwd.txt", "passwd.txt"),
        ("C:\\Users\\someone\\plan.DWG", "plan.DWG"),
        ('a<b>:"c|d?*.csv', "a_b_c_d_.csv"),
        ("two\n lines\t here.txt", "two lines here.txt"),
        ("...hidden.pdf", "hidden.pdf"),
        ("v1.2 final.docx", "v1.2 final.docx"),
    ],
)
def test_keeps_the_readable_part_of_the_name(given: str, kept: str) -> None:
    assert safe_name(given) == kept


def test_drops_characters_that_turn_the_reading_direction() -> None:
    # Shown as `invoiceexe.pdf` with the override in place.
    assert safe_name("invoice\u202efdp.exe") == "invoicefdp.exe"
    assert safe_name("a\u200bb\x00.pdf") == "ab.pdf"


@pytest.mark.parametrize("given", ["", "   ", "report", ".pdf", "report.", "a.p df", "x/", "..."])
def test_a_name_without_a_stem_and_an_extension_is_none(given: str) -> None:
    assert safe_name(given) is None


def test_a_long_name_keeps_its_extension() -> None:
    kept = safe_name("ط" * 400 + ".pdf")
    assert kept is not None
    assert len(kept) == FILE_NAME_MAX_LENGTH
    assert kept.endswith("ط.pdf")


def test_extensions_are_compared_in_lower_case() -> None:
    assert extension("plan.DWG") == "dwg"
