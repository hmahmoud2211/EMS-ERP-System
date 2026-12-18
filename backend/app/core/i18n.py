"""Server-side message catalogs (AR/EN) and Accept-Language negotiation (API_CONVENTIONS §7, §15).

Messages are for display and logs only. Clients branch on stable codes, never on message text.
The core catalog lives in `core/locales/`. A module adds its own messages, namespaced as
`errors.<module_id>.*`, `emails.<module_id>.*`, `notifications.<module_id>.*` (the texts of each
notification type, D-091), `permissions.<module_id>.*` (the description of each permission it
declares, keyed by its code), and `pdfs.<module_id>.*` (the text of its documents, D-127), in its
`locales/<locale>.json`. The core's `pdfs.*` holds what every document says, such as the months.
"""

import json
import re
import string
from collections.abc import Mapping
from functools import cache
from pathlib import Path
from typing import Any, Final

SUPPORTED_LOCALES: Final = ("en", "ar")
DEFAULT_LOCALE: Final = "en"
RIGHT_TO_LEFT_LOCALES: Final = frozenset({"ar"})
_ISO_DATE: Final = re.compile(r"\d{4}-\d{2}-\d{2}")
_CORE_LOCALES_DIR = Path(__file__).parent / "locales"
_MODULES_DIR = Path(__file__).parents[1] / "modules"


class CatalogError(Exception):
    """A module catalog is malformed or steps outside its own namespace."""


def _read(path: Path) -> dict[str, Any]:
    data: dict[str, Any] = json.loads(path.read_text("utf-8"))
    return data


# The sections a module catalog may add to, each only under the module's own id.
MODULE_SECTIONS: Final = frozenset({"errors", "emails", "permissions", "notifications", "pdfs"})


def _module_messages(module_id: str, data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """A module may only define `<section>.<module_id>` for the sections in MODULE_SECTIONS.

    So it can never replace a core message or another module's.
    """
    sections = set(data)
    if not sections or not sections <= MODULE_SECTIONS:
        msg = f"Module catalog for {module_id!r} may contain only {sorted(MODULE_SECTIONS)}"
        raise CatalogError(msg)
    messages: dict[str, dict[str, Any]] = {}
    for section in sections:
        content = data[section]
        if not isinstance(content, dict) or set(content) != {module_id}:
            msg = f"Module catalog for {module_id!r} must contain only {section}.{module_id}"
            raise CatalogError(msg)
        messages[section] = content[module_id]
    return messages


@cache
def _catalog(locale: str) -> dict[str, Any]:
    catalog = _read(_CORE_LOCALES_DIR / f"{locale}.json")
    for path in sorted(_MODULES_DIR.glob(f"*/locales/{locale}.json")):
        module_id = path.parents[1].name
        for section, messages in _module_messages(module_id, _read(path)).items():
            catalog.setdefault(section, {})[module_id] = messages
    return catalog


def _lookup(catalog: dict[str, Any], key: str) -> str | None:
    node: Any = catalog
    for part in key.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node if isinstance(node, str) else None


def _placed(value: Any, locale: str) -> Any:
    """Beside Arabic letters the parts of 2026-01-31 trade places, unless the date is isolated."""
    if locale in RIGHT_TO_LEFT_LOCALES and _ISO_DATE.fullmatch(str(value)):
        return f"\u2066{value}\u2069"
    return value


def _format(message: str, params: Mapping[str, Any], locale: str) -> str:
    """Fills `{name}` placeholders. A message whose placeholders lack values is returned as is."""
    names = {name for _, name, _, _ in string.Formatter().parse(message) if name}
    if not names or not names <= params.keys():
        return message
    return message.format_map({name: _placed(params[name], locale) for name in names})


def translate(key: str, locale: str, params: Mapping[str, Any] | None = None) -> str:
    """Returns the message for a dotted key, falling back to the default locale, then the key."""
    for candidate in (locale, DEFAULT_LOCALE):
        if candidate in SUPPORTED_LOCALES and (message := _lookup(_catalog(candidate), key)):
            return _format(message, params or {}, candidate)
    return key


def has_message(key: str, locale: str = DEFAULT_LOCALE) -> bool:
    return _lookup(_catalog(locale), key) is not None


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
