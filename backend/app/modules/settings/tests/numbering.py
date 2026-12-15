"""Synthetic numbered document types for the sequence tests (D-088).

No module numbers its documents before P2-04, so the tests register these under `settings`.
"""

from typing import Any, Final

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.models.audit import AuditEvent
from app.shared.registries import ModuleRegistry
from app.shared.services.numbering import DocumentType, NumberFormat, ResetPolicy

REQUEST: Final = DocumentType(
    "settings.test_request", NumberFormat("TR-{YYYY}-", 4, ResetPolicy.YEARLY)
)
INVOICE: Final = DocumentType(
    "settings.test_invoice", NumberFormat("TI-", 6, ResetPolicy.NEVER), gapless=True
)
VOUCHER: Final = DocumentType(
    "settings.test_voucher",
    NumberFormat("{SERIES}-{FY}-", 4, ResetPolicy.FISCAL_YEAR),
    gapless=True,
    by_series=True,
)
SEQUENCES: Final = "/api/v1/document-sequences"


def add_test_types(registry: ModuleRegistry) -> None:
    registry.numbering.add("settings", REQUEST, INVOICE, VOUCHER)


def url(document_type: DocumentType, action: str = "") -> str:
    return f"{SEQUENCES}/{document_type.code}{action}"


async def audit_trail(session: AsyncSession, entity_type: str) -> list[tuple[str, Any]]:
    """The actions and changes recorded for an entity type, oldest first."""
    statement = (
        select(AuditEvent.action, AuditEvent.changes)
        .where(AuditEvent.entity_type == entity_type)
        .order_by(AuditEvent.chain_seq)
    )
    return [(row.action, row.changes) for row in await session.execute(statement)]
