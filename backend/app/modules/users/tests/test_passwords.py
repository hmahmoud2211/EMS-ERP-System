"""Argon2id hashing (SECURITY §3.1)."""

from app.modules.users.services.passwords import Passwords

PASSWORDS = Passwords(time_cost=2, memory_kib=19456, parallelism=1)


async def test_hashes_with_argon2id_and_a_salt() -> None:
    first = await PASSWORDS.hash("synthetic-pass-phrase")
    second = await PASSWORDS.hash("synthetic-pass-phrase")
    assert first.startswith("$argon2id$v=19$m=19456,t=2,p=1$")
    assert first != second
    assert "synthetic-pass-phrase" not in first


async def test_verifies_only_the_right_password() -> None:
    password_hash = await PASSWORDS.hash("synthetic-pass-phrase")
    assert await PASSWORDS.verify(password_hash, "synthetic-pass-phrase")
    assert not await PASSWORDS.verify(password_hash, "synthetic-pass-phrasE")


async def test_a_missing_or_malformed_hash_never_matches() -> None:
    assert not await PASSWORDS.verify(None, "synthetic-pass-phrase")
    assert not await PASSWORDS.verify("not-a-hash", "synthetic-pass-phrase")


async def test_matches_any_of_several_hashes() -> None:
    hashes = [await PASSWORDS.hash(f"synthetic-pass-{n}") for n in range(3)]
    assert await PASSWORDS.matches_any(hashes, "synthetic-pass-2")
    assert not await PASSWORDS.matches_any(hashes, "synthetic-pass-3")
