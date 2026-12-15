"""Runs one search over every source the caller may use, and keeps the best matches (D-094).

A record matches when each word of the query is somewhere in its search text. Trigram similarity
ranks the matches: a whole word above the start of one, and that above its middle; among equals,
the record the query covers more of, then the newest.
"""

import uuid
from collections.abc import Collection
from dataclasses import dataclass
from typing import Any, Final

from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import Caller
from app.core.request_context import locale_var
from app.modules.search.schemas import SearchResult, SearchResults
from app.shared.registries import ModuleRegistry
from app.shared.services.app_links import link_to
from app.shared.services.configuration import Configuration
from app.shared.services.query import containing, normalized
from app.shared.services.search import SearchSource

MAX_WORDS: Final = 8


@dataclass(frozen=True, slots=True)
class _Match:
    source: SearchSource[Any]
    record: Any
    rank: tuple[float, float, uuid.UUID]


class SearchService:
    def __init__(
        self,
        session: AsyncSession,
        registry: ModuleRegistry,
        caller: Caller,
        configuration: Configuration,
    ) -> None:
        self.session = session
        self.registry = registry
        self.caller = caller
        self.configuration = configuration

    async def search(self, term: str, entity_types: Collection[str], limit: int) -> SearchResults:
        """Of the types named, or of every one. A module that is off here finds nothing."""
        sources = self.registry.search.sources
        if unknown := set(entity_types) - sources.keys():
            params = {"choices": sorted(sources), "invalid": sorted(unknown)}
            detail = field_detail("entity_type", FieldErrorCode.INVALID_CHOICE, params)
            raise AppError(ErrorCode.INVALID_QUERY_PARAMETER, details=[detail])
        matches: list[_Match] = []
        for entity_type, source in sources.items():
            wanted = not entity_types or entity_type in entity_types
            if wanted and self.configuration.module_enabled(source.module_id):
                matches += await self._matches(source, term, limit + 1)
        matches.sort(key=lambda match: match.rank, reverse=True)
        best = matches[:limit]
        return SearchResults(items=await self._described(best), has_more=len(matches) > limit)

    async def _matches(self, source: SearchSource[Any], term: str, limit: int) -> list[_Match]:
        statement = await source.records(self.session, self.registry, self.caller)
        if statement is None:
            return []
        text, wanted = source.text_column, normalized(term)
        close, covered = func.word_similarity(wanted, text), func.similarity(wanted, text)
        statement = (
            statement.where(*(containing(text, word) for word in term.split()[:MAX_WORDS]))
            .add_columns(close, covered)
            .order_by(close.desc(), covered.desc(), source.id_column.desc())
            .limit(limit)
        )
        rows = (await self.session.execute(statement)).all()
        return [_Match(source, row[0], (row[1], row[2], row[0].id)) for row in rows]

    async def _described(self, matches: list[_Match]) -> list[SearchResult]:
        """Each source describes its records together, and they keep their places."""
        locale = locale_var.get()
        results: dict[uuid.UUID, SearchResult] = {}
        for source in {match.source.entity_type: match.source for match in matches}.values():
            records = [match.record for match in matches if match.source is source]
            described = await source.describe(self.session, records)
            for record, found in zip(records, described, strict=True):
                results[record.id] = SearchResult(
                    entity_type=source.entity_type,
                    entity_id=record.id,
                    title=found.title(locale),
                    subtitle=found.subtitle(locale),
                    starts_at=found.starts_at,
                    link=link_to(source.link, record.id) or "",
                )
        return [results[match.record.id] for match in matches]
