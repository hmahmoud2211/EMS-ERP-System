"""Rejecting guessable passwords without any external call (SECURITY §3.1, NIST SP 800-63B).

A password is refused when its stem is a common password (also with swaps such as "@" for "a"),
when it uses fewer than four characters, when it is a keyboard or alphabet sequence, or when it
contains a word of the account's own email or name.
"""

import re
from collections.abc import Iterable
from functools import cache
from pathlib import Path
from typing import Final

_LIST = Path(__file__).parents[1] / "data" / "common_passwords.txt"
_SEQUENCES: Final = (
    "abcdefghijklmnopqrstuvwxyz",
    "0123456789012345678901234567890",
    "qwertyuiopasdfghjklzxcvbnm",
    "1qaz2wsx3edc4rfv5tgb6yhn7ujm8ik9ol0p",
    "zaq1xsw2cde3vfr4bgt5nhy6mju7",
)
_MIN_DISTINCT: Final = 4
_MIN_CONTEXT_WORD: Final = 4
_NOT_ALNUM = re.compile(r"[^0-9a-z]+")
_EDGES = re.compile(r"^[\W\d_]+|[\W\d_]+$")
# Common character swaps, undone before the list check: "P@ssw0rd" is "password".
_SWAPS = str.maketrans("@$01345|", "asoieasl")


@cache
def _common_stems() -> frozenset[str]:
    lines = _LIST.read_text("utf-8").splitlines()
    return frozenset(line.strip() for line in lines if line.strip() and not line.startswith("#"))


def _normalized(value: str) -> str:
    return _NOT_ALNUM.sub("", value.lower())


def _stems(password: str) -> set[str]:
    """The password without digits at either end, as typed and with common swaps undone."""
    lower = password.lower()
    swapped = _EDGES.sub("", lower).translate(_SWAPS)
    return {_normalized(lower).strip("0123456789"), _normalized(swapped)}


def _is_sequence(normalized: str) -> bool:
    return any(
        normalized in sequence or normalized in sequence[::-1]
        for sequence in _SEQUENCES
        if len(normalized) <= len(sequence)
    )


def _context_words(context: Iterable[str]) -> set[str]:
    words: set[str] = set()
    for value in context:
        local = value.split("@")[0]
        for part in re.split(r"[^0-9a-z]+", local.lower()):
            if len(part) >= _MIN_CONTEXT_WORD:
                words.add(part)
    return words


def is_guessable(password: str, context: Iterable[str] = ()) -> bool:
    """`context`: the account's email and names, which a password must not be built from."""
    normalized = _normalized(password)
    stems = _stems(password) - {""}
    if len(set(password.lower())) < _MIN_DISTINCT or stems & _common_stems():
        return True
    # Only Latin letters and digits are compared; a password without any skips these checks.
    candidates = stems | ({normalized} - {""})
    if any(_is_sequence(candidate) for candidate in candidates):
        return True
    return any(word in normalized for word in _context_words(context))
