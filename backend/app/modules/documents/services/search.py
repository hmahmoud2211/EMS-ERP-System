"""Documents in global search (D-094): by number or title, the ones the caller may read, which are
none without `documents.view` (`DocumentAccess.readable`)."""

from collections.abc import Sequence
from typing import Final

from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.documents.models import DOCUMENT_TYPE, Document
from app.modules.documents.repositories.documents import DocumentRepository
from app.modules.documents.services.access import DocumentAccess
from app.shared.registries import ModuleRegistry
from app.shared.services.search import Found, SearchSource


async def _readable(
    session: AsyncSession, registry: ModuleRegistry, caller: Caller
) -> Select[Document]:
    visible = await DocumentAccess(session, registry, caller).readable()
    return DocumentRepository(session, caller.organization_id).readable(visible)


async def _describe(_: AsyncSession, documents: Sequence[Document]) -> list[Found]:
    return [Found.plain(document.title, document.number) for document in documents]


DOCUMENTS: Final = SearchSource(
    DOCUMENT_TYPE, "/documents/{id}", Document.id, Document.search_text, _readable, _describe
)
