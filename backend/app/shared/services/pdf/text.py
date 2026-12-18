"""Numbers, amounts, and days as a document shows them (D-127).

Digits are Western (0-9) in both languages, the app's default (Q-010). A number or a code is
isolated (U+2066 ... U+2069): beside Arabic, the parts of 2026-12-31 or of -1,000.00 would trade
places otherwise. What a user wrote is isolated line by line in the direction of its first letter
(U+2068 ... U+2069), as `dir="auto"` would: an English address keeps its order in an Arabic
document. WeasyPrint supports neither `unicode-bidi: isolate` nor `dir="auto"`, so the marks are in
the text.
"""

from datetime import date
from decimal import Decimal
from typing import Final

from app.core.i18n import translate

LEFT_TO_RIGHT: Final = "\u2066"
FIRST_STRONG: Final = "\u2068"
POP: Final = "\u2069"


def isolated(text: str) -> str:
    return f"{LEFT_TO_RIGHT}{text}{POP}"


def natural(text: str) -> str:
    """Each line in the direction its first letter sets. A line break ends an isolate, so each
    line has its own."""
    return "\n".join(f"{FIRST_STRONG}{line}{POP}" if line else line for line in text.split("\n"))


def plain(value: Decimal) -> str:
    """Grouped, without trailing zeros: 1,250 and 2.5."""
    return isolated(f"{value.normalize():,f}")


def percent(value: Decimal) -> str:
    """14%, with the sign on the number's side in Arabic text too."""
    return isolated(f"{value.normalize():,f}%")


def amount(value: Decimal, places: int) -> str:
    """Grouped, to the currency's minor units: 1,250.00."""
    return isolated(f"{value:,.{places}f}")


def day(value: date, locale: str) -> str:
    """18 December 2026, or 18 ديسمبر 2026."""
    return f"{value.day} {translate(f'pdfs.months.{value.month}', locale)} {value.year}"


def in_language(english: str | None, arabic: str | None, locale: str) -> str:
    """The name in the document's language, or else in the other one."""
    first, second = (arabic, english) if locale == "ar" else (english, arabic)
    return first or second or ""
