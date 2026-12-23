"""Files of synthetic records to import, for any module's tests (D-112, D-132)."""

import csv
import io
import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.object_storage import ObjectStorage
from tests.support.access import Caller, ensure_test_user
from tests.support.files import stored_file

type Cells = dict[str, str]
# (row, column, code) of a problem.
type Problem = tuple[int | None, str | None, str]


def as_csv(*rows: Cells, delimiter: str = ",") -> bytes:
    """With a heading for every column that any of the rows has."""
    headings = list(dict.fromkeys(name for row in rows for name in row))
    content = io.StringIO()
    writer = csv.DictWriter(content, headings, restval="", delimiter=delimiter)
    writer.writeheader()
    writer.writerows(rows)
    return content.getvalue().encode()


async def upload_csv(
    session: AsyncSession,
    storage: ObjectStorage,
    caller: Caller,
    content: bytes,
    purpose: str,
    **values: Any,
) -> str:
    """The caller's inspected upload for the purpose, with its bytes; returns its id."""
    file_id = values.pop("id", None) or uuid.uuid7()
    await storage.write(f"files/{file_id}", io.BytesIO(content), "text/csv")
    defaults: dict[str, Any] = {
        "id": file_id,
        "purpose": purpose,
        "file_name": "Synthetic.csv",
        "content_type": "text/csv",
        "size_bytes": len(content),
    }
    await ensure_test_user(session, caller.user_id)
    await stored_file(session, caller.organization_id, caller.user_id, **(defaults | values))
    await session.commit()
    return str(file_id)


def problems_in(answer: dict[str, Any]) -> list[Problem]:
    return [(issue["line"], issue["column"], issue["code"]) for issue in answer["issues"]]
