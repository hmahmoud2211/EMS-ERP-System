"""The ClamAV daemon (SECURITY §11), over its INSTREAM command: the bytes go in length-prefixed
chunks, and the answer is `stream: OK` or `stream: <signature> FOUND`."""

import asyncio
import struct
from typing import IO, Final

_CHUNK: Final = 64 * 1024


class ScannerUnavailableError(Exception):
    """The scanner can't be reached, or answered neither clean nor found."""


async def find_malware(content: IO[bytes], host: str, port: int, timeout_seconds: float) -> bool:
    """Whether the scanner found something in the content."""
    try:
        async with asyncio.timeout(timeout_seconds):
            answer = await _scan(content, host, port)
    except (OSError, TimeoutError) as error:
        raise ScannerUnavailableError(type(error).__name__) from None
    if answer.endswith("FOUND"):
        return True
    if answer.endswith("OK"):
        return False
    msg = "UnexpectedAnswer"
    raise ScannerUnavailableError(msg)


async def _scan(content: IO[bytes], host: str, port: int) -> str:
    reader, writer = await asyncio.open_connection(host, port)
    try:
        writer.write(b"zINSTREAM\0")
        while chunk := content.read(_CHUNK):
            writer.write(struct.pack("!L", len(chunk)) + chunk)
            await writer.drain()
        writer.write(struct.pack("!L", 0))
        await writer.drain()
        return (await reader.read(4096)).decode(errors="replace").strip("\0\r\n ")
    finally:
        writer.close()
