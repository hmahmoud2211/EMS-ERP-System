"""A quotation's PDF: `/quotations/{quotation_id}/revisions/{revision_no}/pdf` (D-127).

Whoever reads the quotation may have it, its approvers among them. The app downloads the file with
`/files/{file_id}/download-url`.
"""

import uuid

from fastapi import APIRouter

from app.core.request_context import locale_var
from app.core.resources import Resources
from app.modules.sales.routers.common import ITEM, TAGS, ReadDesk
from app.modules.sales.schemas.pdfs import QuotationPdfCreate
from app.modules.sales.services.pdfs import QuotationPdfs
from app.shared.schemas.files import FileRead

router = APIRouter(tags=TAGS)


@router.post(f"{ITEM}/revisions/{{revision_no}}/pdf", name="sales_make_quotation_pdf")
async def make_pdf(
    quotation_id: uuid.UUID,
    revision_no: int,
    payload: QuotationPdfCreate,
    desk: ReadDesk,
    resources: Resources,
) -> FileRead:
    """An approved revision's PDF is kept with it: the same file every time, for whoever reads the
    quotation. Before its approval the PDF is a preview marked as a draft, which only the caller
    downloads, for a day. Never with costs or margins."""
    language = payload.language or locale_var.get()
    file = await QuotationPdfs(desk, resources.storage).make(quotation_id, revision_no, language)
    return FileRead.model_validate(file)
