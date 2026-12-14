"""The guessable-password check (SECURITY §3.1, D-068)."""

import pytest

from app.modules.users.services.strength import is_guessable

CONTEXT = ("layla.hassan@example.test", "Synthetic Layla Hassan")


@pytest.mark.parametrize(
    "password",
    [
        "password",
        "Password123!",
        "123password",
        "P@ssw0rd2025",
        "qwertyuiop",
        "poiuytrewq",
        "abcdefghijkl",
        "123456789012",
        "1qaz2wsx3edc",
        "aaaaaaaaaaaa",
        "abababababab",
        "Layla2026!!x",
        "hassan-river-9",
        "my-synthetic-pass",
    ],
)
def test_refuses_guessable_passwords(password: str) -> None:
    assert is_guessable(password, CONTEXT)


@pytest.mark.parametrize(
    "password",
    [
        "maple-river-stone-2",
        "correct horse battery staple",
        "Tr0ub4dor&3-xyz",
        "كلمة-مرور-طويلة-١٢",
    ],
)
def test_accepts_passwords_that_are_not(password: str) -> None:
    assert not is_guessable(password, CONTEXT)


def test_separators_do_not_hide_a_context_word() -> None:
    assert is_guessable("lay-la-is-split", CONTEXT)


def test_ignores_short_context_words() -> None:
    assert not is_guessable("abu-river-stone-7", ("abu@example.test", "Abu Ali"))


def test_needs_no_context() -> None:
    assert is_guessable("letmein2024")
    assert not is_guessable("maple-river-stone-2")
