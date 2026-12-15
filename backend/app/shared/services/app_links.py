"""Links to the app's own routes, which notifications open (D-091).

A link is a route fixed in code, such as `/requests/tasks/{id}`, with the record's id in place of
`{id}`. It never holds user input, a host, or a query, so a notification can only open the app.
"""

import re
import uuid
from typing import Final

APP_LINK: Final = re.compile(r"(/[a-z0-9-]+)+(/\{id\}(/[a-z0-9-]+)*)?")


def check_link(link: str | None, owner: str) -> None:
    if link is not None and not APP_LINK.fullmatch(link):
        msg = f"{owner} has an invalid app link {link!r}"
        raise ValueError(msg)


def link_to(link: str | None, record_id: uuid.UUID | None) -> str | None:
    """The link to the record, or None without one to open."""
    if link is None or ("{id}" in link and record_id is None):
        return None
    return link.replace("{id}", str(record_id))
