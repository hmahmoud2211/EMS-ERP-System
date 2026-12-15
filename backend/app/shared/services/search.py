"""Global search across modules (D-094): what each module makes searchable, and who finds it.

A module registers a source for each record type worth finding by name:

    registry.search.add_sources("documents", SearchSource(
        DOCUMENT_TYPE, "/documents/{id}",
        Document.id, Document.search_text,
        readable_documents, describe,
    ))

Its table has a `search_text` column (`search_column`), which PostgreSQL derives from the texts it
names, so it can't fall behind the record. `records` is the statement the module's own list uses,
with the caller's grants and scope in it: search finds exactly what the caller may open, and there
is no second copy of a title to protect.
"""

import re
import uuid
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute

from app.shared.services.app_links import check_link
from app.shared.services.approvables import ENTITY_TYPE_PATTERN

if TYPE_CHECKING:
    from app.core.permissions import Caller
    from app.shared.registries import ModuleRegistry


@dataclass(frozen=True, slots=True)
class Found:
    """How a record shows in the results. A text without a translation goes in both languages."""

    title_en: str | None
    title_ar: str | None
    subtitle_en: str | None = None
    subtitle_ar: str | None = None
    # When it starts, where that tells two records with one title apart.
    starts_at: datetime | None = None

    @classmethod
    def plain(
        cls, title: str, subtitle: str | None = None, starts_at: datetime | None = None
    ) -> Found:
        """Texts somebody wrote once, such as a document's title."""
        return cls(title, title, subtitle, subtitle, starts_at)

    def title(self, locale: str) -> str:
        return _localized(self.title_en, self.title_ar, locale) or ""

    def subtitle(self, locale: str) -> str | None:
        return _localized(self.subtitle_en, self.subtitle_ar, locale)


def _localized(english: str | None, arabic: str | None, locale: str) -> str | None:
    """The reader's language, or the other one where a text has only that (D-018)."""
    return (arabic or english) if locale == "ar" else (english or arabic)


# `(session, registry, caller)`: the statement the caller's own list of these records runs, or None
# when they may open none of them.
type RecordsOf[RecordT] = Callable[
    [AsyncSession, ModuleRegistry, Caller], Awaitable[Select[RecordT] | None]
]
# How each of the records shows, in their order.
type Describe[RecordT] = Callable[[AsyncSession, Sequence[RecordT]], Awaitable[list[Found]]]


@dataclass(frozen=True, slots=True)
class SearchSource[RecordT]:
    # `<module>.<entity>`, as in the audit trail and notifications.
    entity_type: str
    # The app's route to one of them.
    link: str
    id_column: InstrumentedAttribute[uuid.UUID]
    text_column: InstrumentedAttribute[str]
    records: RecordsOf[RecordT]
    describe: Describe[RecordT]

    def __post_init__(self) -> None:
        if not re.fullmatch(ENTITY_TYPE_PATTERN, self.entity_type):
            msg = f"Entity type {self.entity_type!r} must be `<module>.<entity>`"
            raise ValueError(msg)
        check_link(self.link, f"Search source {self.entity_type!r}")

    @property
    def module_id(self) -> str:
        return self.entity_type.partition(".")[0]


class SearchRegistryError(Exception):
    """A source was registered twice, or outside its module."""


@dataclass
class SearchRegistry:
    sources: dict[str, SearchSource[Any]] = field(default_factory=dict)

    def add_sources(self, module_id: str, *sources: SearchSource[Any]) -> None:
        for source in sources:
            if source.module_id != module_id:
                msg = f"Search source {source.entity_type!r} is outside module {module_id!r}"
                raise SearchRegistryError(msg)
            if source.entity_type in self.sources:
                msg = f"Search source {source.entity_type!r} is already registered"
                raise SearchRegistryError(msg)
            self.sources[source.entity_type] = source
