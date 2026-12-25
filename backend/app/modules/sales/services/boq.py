"""The bill of quantities of the current revision (D-126): sections, and lines in them.

It changes while the revision is a draft or returned. Each change counts the revision again. A
line's cost is sent and changed only with `sales.quotations.cost_view` over the owner; without it,
a line keeps the cost it has.
"""

import uuid
from collections.abc import Sequence
from decimal import Decimal
from typing import Any, Final

from app.core.exceptions import AppError, ErrorCode
from app.modules.inventory.interface import check_product
from app.modules.sales import permissions
from app.modules.sales.exceptions import SalesError, sales_error
from app.modules.sales.models import Quotation, QuotationLine, QuotationRevision, QuotationSection
from app.modules.sales.schemas.boq import (
    LineCreate,
    LineUpdate,
    SectionCreate,
    SectionUpdate,
)
from app.modules.sales.services.access import SalesDesk
from app.modules.sales.services.quotations import invalid
from app.modules.sales.services.revisions import Revisions
from app.shared.services.records import apply, found
from app.shared.services.versioning import ensure_version

# A revision's bill of quantities stays readable on a phone, and quick to count (Rule §19).
MAX_SECTIONS: Final = 50
MAX_LINES: Final = 500
ZERO: Final = Decimal(0)


def arrange[ItemT: QuotationSection | QuotationLine](
    siblings: Sequence[ItemT], item: ItemT, position: int | None
) -> None:
    """Puts the item at the position, by default the end, and numbers them all from 1 again."""
    others = [each for each in siblings if each is not item]
    index = len(others) if position is None else min(position, len(others) + 1) - 1
    others.insert(index, item)
    for number, each in enumerate(others, start=1):
        if each.position != number:
            each.position = number


class BoqService:
    def __init__(self, desk: SalesDesk) -> None:
        self.desk = desk
        self.session = desk.session
        self.organization_id = desk.organization_id
        self.revisions = Revisions(desk.session, desk.organization_id)

    async def add_section(self, quotation_id: uuid.UUID, payload: SectionCreate) -> Quotation:
        quotation, revision = await self._open(quotation_id)
        sections, _ = await self.revisions.bill(revision.id)
        if len(sections) >= MAX_SECTIONS:
            raise sales_error(SalesError.BOQ_FULL)
        section = QuotationSection(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            revision_id=revision.id,
            title=payload.title,
            position=len(sections) + 1,
        )
        self.session.add(section)
        arrange([*sections, section], section, payload.position)
        return await self._counted(quotation, revision)

    async def update_section(
        self, quotation_id: uuid.UUID, section_id: uuid.UUID, payload: SectionUpdate
    ) -> Quotation:
        quotation, revision = await self._open(quotation_id)
        sections, _ = await self.revisions.bill(revision.id)
        section = _one(sections, section_id)
        ensure_version(section.version, payload.version)
        changes = payload.changes()
        if "title" in changes:
            section.title = changes["title"]
        if "position" in changes:
            arrange(sections, section, changes["position"])
        return await self._counted(quotation, revision)

    async def remove_section(self, quotation_id: uuid.UUID, section_id: uuid.UUID) -> Quotation:
        """With its lines."""
        quotation, revision = await self._open(quotation_id)
        sections, _ = await self.revisions.bill(revision.id)
        section = _one(sections, section_id)
        await self.session.delete(section)
        await self.session.flush()
        rest = [each for each in sections if each is not section]
        for number, each in enumerate(rest, start=1):
            if each.position != number:
                each.position = number
        return await self._counted(quotation, revision)

    async def add_line(self, quotation_id: uuid.UUID, payload: LineCreate) -> Quotation:
        quotation, revision = await self._open(quotation_id)
        await self._check_cost(quotation, payload.model_fields_set)
        sections, lines = await self.revisions.bill(revision.id)
        if len(lines) >= MAX_LINES:
            raise sales_error(SalesError.BOQ_FULL)
        if not any(section.id == payload.section_id for section in sections):
            raise invalid("section_id")
        await self._check_product(payload.product_id)
        values = payload.model_dump(exclude={"position"})
        line = QuotationLine(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            revision_id=revision.id,
            position=1 + sum(each.section_id == payload.section_id for each in lines),
            # Counted with the revision.
            amount=ZERO,
            cost_amount=None if payload.unit_cost is None else ZERO,
            **values,
        )
        self.session.add(line)
        siblings = [each for each in lines if each.section_id == payload.section_id]
        arrange([*siblings, line], line, payload.position)
        return await self._counted(quotation, revision)

    async def update_line(
        self, quotation_id: uuid.UUID, line_id: uuid.UUID, payload: LineUpdate
    ) -> Quotation:
        quotation, revision = await self._open(quotation_id)
        changes = payload.changes()
        await self._check_cost(quotation, changes.keys())
        sections, lines = await self.revisions.bill(revision.id)
        line = _one(lines, line_id)
        ensure_version(line.version, payload.version)
        if changes.get("product_id", line.product_id) != line.product_id:
            await self._check_product(changes["product_id"])
        left = line.section_id
        section_id = changes.pop("section_id", left)
        position = changes.pop("position", None)
        moved = section_id != left
        if moved:
            if not any(section.id == section_id for section in sections):
                raise invalid("section_id")
            line.section_id = section_id
            _number_again([each for each in lines if each.section_id == left])
        apply(line, changes)
        if "unit_cost" in changes:
            # Counted with the revision: until then, a cost has an amount and no cost has none.
            line.cost_amount = None if line.unit_cost is None else (line.cost_amount or ZERO)
        if moved or position is not None:
            arrange([each for each in lines if each.section_id == section_id], line, position)
        return await self._counted(quotation, revision)

    async def remove_line(self, quotation_id: uuid.UUID, line_id: uuid.UUID) -> Quotation:
        quotation, revision = await self._open(quotation_id)
        _, lines = await self.revisions.bill(revision.id)
        line = _one(lines, line_id)
        await self.session.delete(line)
        await self.session.flush()
        _number_again([each for each in lines if each.section_id == line.section_id])
        return await self._counted(quotation, revision)

    async def _open(self, quotation_id: uuid.UUID) -> tuple[Quotation, QuotationRevision]:
        quotation = await self.desk.to_change(quotation_id, permissions.UPDATE)
        return quotation, await self.revisions.editable(quotation)

    async def _check_product(self, product_id: uuid.UUID | None) -> None:
        """One newly chosen is in use. A line keeps the one it has."""
        if product_id is not None:
            await check_product(self.session, self.organization_id, "product_id", product_id)

    async def _check_cost(self, quotation: Quotation, fields: Any) -> None:
        if "unit_cost" in fields and not await self.desk.may(permissions.COST_VIEW, quotation.id):
            raise AppError(ErrorCode.PERMISSION_DENIED)

    async def _counted(self, quotation: Quotation, revision: QuotationRevision) -> Quotation:
        await self.session.flush()
        await self.revisions.recount(quotation, revision)
        await self.session.commit()
        await self.session.refresh(quotation)
        return quotation


def _one[ItemT: QuotationSection | QuotationLine](
    items: Sequence[ItemT], item_id: uuid.UUID
) -> ItemT:
    return found(next((each for each in items if each.id == item_id), None))


def _number_again(items: Sequence[QuotationSection | QuotationLine]) -> None:
    """After one left: from 1 again, in the order they were."""
    for number, each in enumerate(sorted(items, key=lambda item: item.position), start=1):
        if each.position != number:
            each.position = number
