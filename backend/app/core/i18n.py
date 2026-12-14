"""Server-side message catalogs (AR/EN) and Accept-Language negotiation (API_CONVENTIONS §7, §15).

Messages are for display and logs only. Clients branch on stable codes, never on message text.
"""

import json
from functools import cache
from pathlib import Path
from typing import Any, Final

SUPPORTED_LOCALES: Final = ("en", "ar")
DEFAULT_LOCALE: Final = "en"
_LOCALES_DIR = Path(__file__).parent / "locales"


@cache
def _catalog(locale: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((_LOCALES_DIR / f"{locale}.json").read_text("utf-8"))
    return data


def _lookup(catalog: dict[str, Any], key: str) -> str | None:
    node: Any = catalog
    for part in key.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node if isinstance(node, str) else None


def translate(key: str, locale: str) -> str:
    """Returns the message for a dotted key, falling back to the default locale, then the key."""
    for candidate in (locale, DEFAULT_LOCALE):
        if candidate in SUPPORTED_LOCALES and (message := _lookup(_catalog(candidate), key)):
            return message
    return key


def has_message(key: str) -> bool:
    return _lookup(_catalog(DEFAULT_LOCALE), key) is not None


def negotiate_locale(accept_language: str | None) -> str:
    """Picks the supported language with the highest q-value: 'ar-EG,ar;q=0.9,en;q=0.8' -> 'ar'.

    User and organization language preferences are applied on top of this from P1-14.
    """
    if not accept_language:
        return DEFAULT_LOCALE
    best_locale, best_quality = DEFAULT_LOCALE, -1.0
    for entry in accept_language.split(",")[:20]:
        tag, _, params = entry.strip().partition(";")
        language = tag.strip().lower().split("-")[0]
        if language not in SUPPORTED_LOCALES:
            continue
        quality = 1.0
        if params.strip().startswith("q="):
            try:
                quality = float(params.strip()[2:])
            except ValueError:
                continue
        if quality > best_quality:
            best_locale, best_quality = language, quality
    return best_locale
