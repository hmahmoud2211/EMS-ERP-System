"""A stand-in for the ClamAV daemon, which the local stack doesn't run (D-092)."""

import asyncio
import struct
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Final

# What the stand-in calls malware. It is harmless, and unknown to any real scanner.
MALWARE_MARKER: Final = b"SYNTHETIC-MALWARE-TEST-MARKER"


@dataclass
class FakeClamav:
    answer: str | None = None
    silent: bool = False
    host: str = "127.0.0.1"
    port: int = 0
    received: list[bytes] = field(default_factory=list)
    stopped: asyncio.Event = field(default_factory=asyncio.Event)

    async def serve(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        assert await reader.readuntil(b"\0") == b"zINSTREAM\0"
        content = b""
        while size := struct.unpack("!L", await reader.readexactly(4))[0]:
            content += await reader.readexactly(size)
        self.received.append(content)
        if self.silent:
            await self.stopped.wait()
        found = "stream: Synthetic.Test FOUND" if MALWARE_MARKER in content else "stream: OK"
        writer.write((found if self.answer is None else self.answer).encode() + b"\0")
        await writer.drain()
        writer.close()


@asynccontextmanager
async def fake_clamav(
    answer: str | None = None, *, silent: bool = False
) -> AsyncIterator[FakeClamav]:
    scanner = FakeClamav(answer, silent)
    server = await asyncio.start_server(scanner.serve, scanner.host, 0)
    scanner.port = server.sockets[0].getsockname()[1]
    async with server:
        yield scanner
        scanner.stopped.set()
