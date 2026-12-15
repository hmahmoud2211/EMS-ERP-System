"""The posting registry: what modules say they post to the ledger (ACCOUNTING_RULES §5, D-095)."""

import re
from pathlib import Path

import pytest

from app.main import build_registry
from app.shared.services.postings import (
    JournalType,
    PostingKind,
    PostingRegistry,
    PostingRegistryError,
)

RULES = Path(__file__).resolve().parents[3] / "docs" / "ACCOUNTING_RULES.md"


def _kind(code: str = "goods_receipt", module_id: str = "procurement") -> PostingKind:
    return PostingKind(code, module_id, JournalType.INVENTORY)


def test_registers_a_modules_kinds() -> None:
    registry = PostingRegistry()
    receipt, bill = _kind(), _kind("supplier_bill")
    registry.add("procurement", receipt, bill)
    assert registry.kinds == {"goods_receipt": receipt, "supplier_bill": bill}


def test_a_kind_belongs_to_the_module_that_declares_it() -> None:
    with pytest.raises(PostingRegistryError, match="outside module 'inventory'"):
        PostingRegistry().add("inventory", _kind())


@pytest.mark.parametrize("code", ["", "Goods", "goods-receipt", "1st", "goods receipt", "g" * 51])
def test_a_code_is_a_short_identifier(code: str) -> None:
    with pytest.raises(PostingRegistryError, match="invalid code"):
        PostingRegistry().add("procurement", _kind(code))


def test_a_code_has_one_owner() -> None:
    """With the source, it is what makes posting a document twice give one entry."""
    registry = PostingRegistry()
    registry.add("procurement", _kind("g" * 50), _kind())
    with pytest.raises(PostingRegistryError, match="already registered"):
        registry.add("inventory", _kind(module_id="inventory"))


def test_every_kind_is_in_the_accounting_rules() -> None:
    """Nothing is posted that the rules don't describe."""
    section = RULES.read_text().split("\n## 5.", 1)[1].split("\n## ", 1)[0]
    described = set(re.findall(r"`([a-z][a-z0-9_]*)`", section))
    declared = build_registry().postings.kinds
    assert declared
    assert declared.keys() - described == set()
