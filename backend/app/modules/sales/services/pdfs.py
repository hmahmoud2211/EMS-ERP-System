"""A quotation's PDF (D-127): kept with its revision once approved, a preview before that.

Whoever reads the quotation may have it, its approvers among them (D-126). An approved revision's
PDF is made the first time somebody asks for it in a language, then kept: the same file every time
after, which whoever reads the quotation downloads. A revision not approved yet gives a preview,
marked as a draft. It belongs to no record, so only whoever asked for it downloads it, and the
cleanup job deletes it within a day.
"""

import uuid
from dataclasses import fields
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Final
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Member
from app.integrations.object_storage import ObjectStorage
from app.modules.crm.interface import addressee
from app.modules.organizations.interface import letterhead
from app.modules.sales.models import Quotation, QuotationPdf, QuotationRevision
from app.modules.sales.services.access import SalesDesk
from app.modules.sales.services.document import Offer, QuotationDocument, quotation_document
from app.modules.sales.services.revisions import Revisions
from app.modules.settings.interface import branding_of, logo_of
from app.shared.models.files import StoredFile
from app.shared.registries import ModuleRegistry
from app.shared.repositories.records import RecordRepository
from app.shared.repositories.reference import get_currency
from app.shared.services.files.attachments import files_by_id
from app.shared.services.files.generated import store_made
from app.shared.services.files.kinds import PDF
from app.shared.services.files.names import safe_name
from app.shared.services.files.papers import file_owner
from app.shared.services.files.reading import read_bytes
from app.shared.services.pdf.frame import data_uri
from app.shared.services.pdf.rendering import pdf_of
from app.shared.services.pdf.templates import Templates
from app.shared.services.records import found

PURPOSE: Final = "sales.quotation_pdf"
TEMPLATES: Final = Templates(Path(__file__).parents[1] / "templates")


class QuotationPdfs:
    def __init__(self, desk: SalesDesk, storage: ObjectStorage) -> None:
        self.desk = desk
        self.session = desk.session
        self.organization_id = desk.organization_id
        self.storage = storage
        self.revisions = Revisions(desk.session, desk.organization_id)
        self.pdfs = RecordRepository(desk.session, QuotationPdf, desk.organization_id)

    async def make(self, quotation_id: uuid.UUID, revision_no: int, language: str) -> StoredFile:
        quotation = await self.desk.to_read(quotation_id)
        revision = found(await self.revisions.numbered(quotation, revision_no))
        if revision.approved_at is None:
            return await self._store(quotation, revision, language, kept=False)
        if (file := await self._kept(revision, language)) is not None:
            return file
        # Two asking at once make one: the second waits here, then finds the first one's.
        await self.revisions.revisions.get(revision.id, lock=True)
        if (file := await self._kept(revision, language)) is not None:
            return file
        return await self._store(quotation, revision, language, kept=True)

    async def _kept(self, revision: QuotationRevision, language: str) -> StoredFile | None:
        kept = await self.pdfs.one(
            QuotationPdf.revision_id == revision.id, QuotationPdf.language == language
        )
        if kept is None:
            return None
        return (await files_by_id(self.session, self.organization_id, [kept.file_id]))[kept.file_id]

    async def _store(
        self, quotation: Quotation, revision: QuotationRevision, language: str, *, kept: bool
    ) -> StoredFile:
        content = await self._render(quotation, revision, language)
        file = await store_made(
            self.session,
            self.storage,
            content,
            kind=PDF,
            file_name=_file_name(quotation, revision, language, kept=kept),
            purpose=PURPOSE,
            made_by=self.desk.user_id,
            organization_id=self.organization_id,
            owner=file_owner(revision) if kept else None,
        )
        if kept:
            self.session.add(
                QuotationPdf(
                    organization_id=self.organization_id,
                    revision_id=revision.id,
                    language=language,
                    file_id=file.id,
                )
            )
        await self.session.commit()
        return file

    async def _render(
        self, quotation: Quotation, revision: QuotationRevision, language: str
    ) -> bytes:
        session, organization_id = self.session, self.organization_id
        head = await letterhead(session, organization_id, language)
        sections, lines = await self.revisions.bill(revision.id)
        currency = found(await get_currency(session, revision.currency_code))
        offer = Offer(
            number=quotation.number,
            revision=revision,
            sections=sections,
            lines=lines,
            minor_units=currency.minor_units,
            issuer=head.issuer,
            addressee=await addressee(
                session, organization_id, quotation.customer_id, revision.contact_id, language
            ),
            issued_on=_issued_on(revision, head.timezone),
            color=(await branding_of(session, organization_id)).primary_color,
            logo=await self._logo(),
        )
        return await pdf_of(html_of(quotation_document(offer, language), language))

    async def _logo(self) -> str | None:
        logo = await logo_of(self.session, self.organization_id)
        if logo is None:
            return None
        return data_uri(await read_bytes(self.storage, logo), logo.content_type)


class RevisionReader:
    """A revision's `MayRead`: whoever reads its quotation downloads its PDFs."""

    def __init__(self, registry: ModuleRegistry) -> None:
        self.registry = registry

    async def __call__(self, session: AsyncSession, member: Member, revision_id: uuid.UUID) -> bool:
        revisions = RecordRepository(session, QuotationRevision, member.organization_id)
        revision = await revisions.get(revision_id)
        if revision is None:
            return False
        desk = SalesDesk(session, self.registry, member)
        return await desk.seen(revision.quotation_id) is not None


def html_of(document: QuotationDocument, locale: str) -> str:
    values = {each.name: getattr(document, each.name) for each in fields(document)}
    return TEMPLATES.render("quotation.html", locale, **values)


def _issued_on(revision: QuotationRevision, timezone: str) -> date:
    """The day it was approved where the organization is; today, for a draft."""
    moment = revision.approved_at or datetime.now(UTC)
    return moment.astimezone(ZoneInfo(timezone)).date()


def _file_name(
    quotation: Quotation, revision: QuotationRevision, language: str, *, kept: bool
) -> str:
    """Such as QUO-2026-00001-R2-en.pdf. A number the organization formats with a slash keeps
    its parts."""
    number = quotation.number.replace("/", "-").replace("\\", "-")
    draft = "" if kept else "-draft"
    name = f"{number}-R{revision.revision_no}{draft}-{language}.pdf"
    return safe_name(name) or f"quotation{draft}-{language}.pdf"
