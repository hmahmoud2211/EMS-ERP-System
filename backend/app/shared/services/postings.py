"""What modules post to the ledger (ACCOUNTING_RULES §3, §5; D-095).

A module that posts declares each kind of posting it makes on `registry.postings`, under its name
in ACCOUNTING_RULES §5:

    GOODS_RECEIPT = PostingKind("goods_receipt", "procurement", JournalType.INVENTORY)
    registry.postings.add("procurement", GOODS_RECEIPT)

`finance` writes the entry (`app.modules.finance.interface.post`), in the default journal of the
kind's type. The codes are unique across modules: with the source document, a code is what makes
posting it twice give one entry (I-6).
"""

import re
from dataclasses import dataclass
from enum import StrEnum
from typing import Final

CODE_PATTERN: Final = r"^[a-z][a-z0-9_]*$"
CODE_MAX_LENGTH: Final = 50


class JournalType(StrEnum):
    GENERAL = "general"
    SALES = "sales"
    PURCHASE = "purchase"
    CASH = "cash"
    BANK = "bank"
    PAYROLL = "payroll"
    INVENTORY = "inventory"
    DEPRECIATION = "depreciation"


class Dimension(StrEnum):
    """What a line can be counted by, besides its account (I-9)."""

    COST_CENTER = "cost_center"
    ANALYTIC_ACCOUNT = "analytic_account"
    PARTNER = "partner"


class PostingRegistryError(Exception):
    """A module declared a posting kind twice, with a bad code, or for another module."""


@dataclass(frozen=True, slots=True)
class PostingKind:
    code: str
    module_id: str
    journal_type: JournalType
    # At least one line of every entry names each of these.
    requires: frozenset[Dimension] = frozenset()


class PostingRegistry:
    """Every posting kind the installed modules declare."""

    def __init__(self) -> None:
        self.kinds: dict[str, PostingKind] = {}

    def add(self, module_id: str, *kinds: PostingKind) -> None:
        for kind in kinds:
            if kind.module_id != module_id:
                msg = f"Posting kind {kind.code!r} is outside module {module_id!r}"
                raise PostingRegistryError(msg)
            if re.fullmatch(CODE_PATTERN, kind.code) is None or len(kind.code) > CODE_MAX_LENGTH:
                msg = f"Posting kind {kind.code!r} has an invalid code"
                raise PostingRegistryError(msg)
            if kind.code in self.kinds:
                msg = f"Posting kind {kind.code!r} is already registered"
                raise PostingRegistryError(msg)
            self.kinds[kind.code] = kind
