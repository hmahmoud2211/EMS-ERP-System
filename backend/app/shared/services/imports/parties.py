"""A file of customers or suppliers, with a row for each of their contacts (D-132, D-174).

Rows with the same reference, the file's own name for a party, are the same party: its first row
has its details, and every row may have a contact. Its first contact is the primary one.
"""

import uuid
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.shared.services.imports.cells import Column, by_field
from app.shared.services.imports.parts import References, read_part
from app.shared.services.imports.problems import Issues
from app.shared.services.imports.sheet import Row


@dataclass(frozen=True, slots=True)
class PartyProblems:
    """In the module's own words, which say whether they are customers or suppliers."""

    no_reference: StrEnum
    no_name: StrEnum
    # With the first row as `line`.
    details_on_later_row: StrEnum
    no_contact: StrEnum


@dataclass(frozen=True, slots=True)
class PartyFile[ColumnT: StrEnum, PartyT: BaseModel, ContactT: BaseModel]:
    """What a row's cells become, and which columns say whose the row is and what it adds."""

    party: type[PartyT]
    contact: type[ContactT]
    party_columns: Mapping[ColumnT, Column]
    contact_columns: Mapping[ColumnT, Column]
    reference: ColumnT
    # At least one. Problems with the name show in the first.
    names: tuple[ColumnT, ...]
    contact_name: ColumnT
    problems: PartyProblems

    def has_contact(self, row: Row[ColumnT]) -> bool:
        return not self.contact_columns.keys().isdisjoint(row.cells)


@dataclass
class Entry[PartyT: BaseModel, ContactT: BaseModel]:
    """A row as it is about to be added. A part that can't be read is None, and has an issue."""

    issues: Issues
    # The file's name for the party, in any case. None: the row says nothing about whose it is.
    ref: str | None
    # The party's first row: the one that adds it.
    first: bool
    party: PartyT | None
    contact: ContactT | None


def read_parties[ColumnT: StrEnum, PartyT: BaseModel, ContactT: BaseModel](
    rows: Sequence[Row[ColumnT]], kind: PartyFile[ColumnT, PartyT, ContactT], references: References
) -> list[Entry[PartyT, ContactT]]:
    """In the file's order."""
    firsts: dict[str, int] = {}
    reached: set[str] = set()
    entries = []
    for row in rows:
        issues = Issues(row.line)
        cell = row.cells.get(kind.reference)
        ref = None if cell is None else cell.casefold()
        first = ref is not None and ref not in firsts
        party = None
        if ref is None:
            issues.add(kind.problems.no_reference, kind.reference)
        elif first:
            firsts[ref] = row.line
            party = _party(row, kind, references, issues)
        else:
            _check_later_row(row, kind, firsts[ref], issues)
        contact = None
        if kind.has_contact(row):
            contact = read_part(kind.contact, row, kind.contact_columns, references, issues)
        if contact is not None and ref is not None and ref not in reached:
            reached.add(ref)
            contact = contact.model_copy(update={"is_primary": True})
        entries.append(Entry(issues, ref, first, party, contact))
    return entries


def _party[ColumnT: StrEnum, PartyT: BaseModel](
    row: Row[ColumnT], kind: PartyFile[ColumnT, PartyT, Any], references: References, issues: Issues
) -> PartyT | None:
    if row.cells.keys().isdisjoint(kind.names):
        issues.add(kind.problems.no_name, kind.names[0])
    party = read_part(kind.party, row, kind.party_columns, references, issues)
    return party if not issues else None


def _check_later_row[ColumnT: StrEnum](
    row: Row[ColumnT], kind: PartyFile[ColumnT, Any, Any], first: int, issues: Issues
) -> None:
    """Its details are on its first row, so that two rows never disagree about them."""
    for column in kind.party_columns.keys() & row.cells.keys():
        issues.add(kind.problems.details_on_later_row, column, line=first)
    if not kind.has_contact(row):
        issues.add(kind.problems.no_contact, kind.contact_name)


@dataclass
class PartyAdder[PartyT: BaseModel, ContactT: BaseModel]:
    """Adds what the rows say through the module's services, and keeps what they refuse."""

    session: AsyncSession
    kind: PartyFile[Any, PartyT, ContactT]
    # Each in the caller's transaction. The party's answers with its id.
    add_party: Callable[[PartyT], Awaitable[uuid.UUID]]
    add_contact: Callable[[uuid.UUID, ContactT], Awaitable[object]]
    _added: dict[str, uuid.UUID | None] = field(default_factory=dict)

    async def add(self, entry: Entry[PartyT, ContactT]) -> None:
        """A party whose own row has a problem gets none of its contacts, so that the problem is
        reported once."""
        if entry.ref is None:
            return
        if entry.first:
            self._added[entry.ref] = await self._party(entry)
        party_id = self._added.get(entry.ref)
        if party_id is None or entry.contact is None:
            return
        try:
            async with self.session.begin_nested():
                await self.add_contact(party_id, entry.contact)
        except AppError as error:
            entry.issues.add_error(error, by_field(self.kind.contact_columns))

    async def _party(self, entry: Entry[PartyT, ContactT]) -> uuid.UUID | None:
        if entry.party is None:
            return None
        try:
            async with self.session.begin_nested():
                return await self.add_party(entry.party)
        except AppError as error:
            # A name that is kept already is the English name's, or the Arabic's.
            fields = by_field(self.kind.party_columns) | {"name": self.kind.names[0].value}
            entry.issues.add_error(error, fields)
            return None
