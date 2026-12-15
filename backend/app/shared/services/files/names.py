"""Safe file names (SECURITY §11): for people and downloads, never as a storage key."""

import re
import unicodedata
from typing import Final

from app.shared.models.files import FILE_NAME_MAX_LENGTH

_SEPARATORS: Final = re.compile(r"[/\\]+")
_RESERVED: Final = re.compile(r'[<>:"|?*]+')
_SPACES: Final = re.compile(r"\s+")


def safe_name(name: str) -> str | None:
    """The last part of the path, without control and direction-changing characters, which could
    make `exe.pdf` read as something else. None when nothing is left, or no extension."""
    last = _SEPARATORS.split(name.strip())[-1]
    visible = "".join(char for char in last if unicodedata.category(char) not in {"Cc", "Cf", "Cs"})
    clean = _SPACES.sub(" ", _RESERVED.sub("_", visible)).strip(" .")
    stem, dot, extension = clean.rpartition(".")
    if not dot or not stem.strip(" .") or not extension.isalnum():
        return None
    room = FILE_NAME_MAX_LENGTH - len(extension) - 1
    return f"{stem[:room].rstrip()}.{extension}"


def extension(name: str) -> str:
    return name.rpartition(".")[2].lower()
