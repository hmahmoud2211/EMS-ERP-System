"""The ClamAV client, against a stand-in daemon that speaks its INSTREAM protocol (D-092)."""

import io
import os

import pytest

from app.integrations.clamav import ScannerUnavailableError, find_malware
from tests.support.clamav import MALWARE_MARKER, fake_clamav


async def test_sends_every_byte_and_understands_the_answer() -> None:
    clean = os.urandom(200_000)
    async with fake_clamav() as scanner:
        assert await find_malware(io.BytesIO(clean), scanner.host, scanner.port, 5) is False
        infected = io.BytesIO(clean + MALWARE_MARKER)
        assert await find_malware(infected, scanner.host, scanner.port, 5) is True
    assert scanner.received == [clean, clean + MALWARE_MARKER]


@pytest.mark.parametrize("answer", ["INSTREAM size limit exceeded. ERROR", ""])
async def test_anything_but_an_answer_is_no_result(answer: str) -> None:
    async with fake_clamav(answer=answer) as scanner:
        with pytest.raises(ScannerUnavailableError):
            await find_malware(io.BytesIO(b"synthetic"), scanner.host, scanner.port, 5)


async def test_a_scanner_that_is_away_or_silent_is_no_result() -> None:
    with pytest.raises(ScannerUnavailableError):
        await find_malware(io.BytesIO(b"synthetic"), "127.0.0.1", 9, 5)
    async with fake_clamav(silent=True) as scanner:
        with pytest.raises(ScannerUnavailableError, match="TimeoutError"):
            await find_malware(io.BytesIO(b"synthetic"), scanner.host, scanner.port, 0.2)
