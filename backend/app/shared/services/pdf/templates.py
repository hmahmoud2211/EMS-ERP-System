"""A module's document templates, beside the shared frame (D-127).

Templates are code: nothing a user writes is ever one. Every value is escaped (SECURITY §10), and
a name a template uses without a value is an error, not a blank. Text in the page margins is a CSS
string, so `css_string` escapes it for CSS inside `<style>`. What a user wrote goes through
`natural`, so that it reads in its own direction in either language.
"""

from functools import partial
from pathlib import Path
from typing import Any, Final

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup

from app.core.i18n import RIGHT_TO_LEFT_LOCALES, translate
from app.shared.services.pdf.rendering import ARABIC, LATIN
from app.shared.services.pdf.text import natural

SHARED_TEMPLATES: Final = Path(__file__).parent / "templates"
# Escaped in a CSS string: what could end it, or the `<style>` element around it.
_CSS_ESCAPED: Final = frozenset('"\\<>&\n\r')
# The font families, as CSS: constants of the code, never escaped.
_LATIN_FIRST: Final = Markup(f'"{LATIN}", "{ARABIC}", sans-serif')  # noqa: S704
_ARABIC_FIRST: Final = Markup(f'"{ARABIC}", "{LATIN}", sans-serif')  # noqa: S704


def css_string(value: str) -> Markup:
    escaped = "".join(f"\\{ord(char):x} " if char in _CSS_ESCAPED else char for char in value)
    return Markup(f'"{escaped}"')  # noqa: S704 - every character that could leave it is escaped.


class Templates:
    def __init__(self, directory: Path) -> None:
        self.environment = Environment(
            loader=FileSystemLoader([directory, SHARED_TEMPLATES]),
            autoescape=True,
            undefined=StrictUndefined,
            trim_blocks=True,
            lstrip_blocks=True,
        )
        self.environment.filters["css_string"] = css_string
        self.environment.filters["natural"] = natural

    def render(self, name: str, locale: str, **values: Any) -> str:
        rtl = locale in RIGHT_TO_LEFT_LOCALES
        return self.environment.get_template(name).render(
            locale=locale,
            rtl=rtl,
            start="right" if rtl else "left",
            end="left" if rtl else "right",
            fonts=_ARABIC_FIRST if rtl else _LATIN_FIRST,
            t=partial(_translated, locale=locale),
            **values,
        )


def _translated(key: str, locale: str, **params: Any) -> str:
    return translate(key, locale, params)
