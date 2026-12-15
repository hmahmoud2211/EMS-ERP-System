"""Document sequences: `/document-sequences` (D-088)."""

from fastapi import APIRouter, Path, Request

from app.core.database import DbSession
from app.modules.settings.routers.common import TAGS, CanManageSequences, CanView
from app.modules.settings.schemas.sequences import (
    DocumentSequenceRead,
    DocumentSequenceUpdate,
    NextNumber,
)
from app.modules.settings.services.sequences import SequenceService
from app.shared.registries import get_registry
from app.shared.services.numbering import CODE_PATTERN

router = APIRouter(prefix="/document-sequences", tags=TAGS)
DocumentTypeCode = Path(pattern=CODE_PATTERN, examples=["approvals.request"])


@router.get("", name="settings_list_document_sequences")
async def list_document_sequences(
    session: DbSession, access: CanView, request: Request
) -> list[DocumentSequenceRead]:
    """Every numbered document type, with the organization's format and the next number."""
    return await SequenceService(session, access, get_registry(request.app)).list()


@router.get("/{document_type}", name="settings_get_document_sequence")
async def get_document_sequence(
    session: DbSession, access: CanView, request: Request, document_type: str = DocumentTypeCode
) -> DocumentSequenceRead:
    return await SequenceService(session, access, get_registry(request.app)).get(document_type)


@router.put("/{document_type}", name="settings_update_document_sequence")
async def replace_document_sequence(
    payload: DocumentSequenceUpdate,
    session: DbSession,
    access: CanManageSequences,
    request: Request,
    document_type: str = DocumentTypeCode,
) -> DocumentSequenceRead:
    """Replaces the organization's format. `409 settings.sequence_reset_locked` if the reset
    policy changes after numbers were issued."""
    service = SequenceService(session, access, get_registry(request.app))
    return await service.replace(document_type, payload)


@router.post("/{document_type}/actions/set-next-number", name="settings_set_next_document_number")
async def set_next_document_number(
    payload: NextNumber,
    session: DbSession,
    access: CanManageSequences,
    request: Request,
    document_type: str = DocumentTypeCode,
) -> DocumentSequenceRead:
    """Sets the next number of today's period. `409 settings.sequence_number_issued` for a
    number already issued, `409 settings.sequence_gapless` for a skip in a gapless sequence."""
    service = SequenceService(session, access, get_registry(request.app))
    return await service.set_next_number(document_type, payload.next_number)
