"""Files of synthetic employees for the import tests (D-112)."""

import csv
import io
import uuid
from dataclasses import dataclass
from typing import Any, Final

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.object_storage import ObjectStorage
from app.modules.employees.models import Employee, EmploymentType
from app.modules.employees.tests.profiles import ProfileRecords
from app.modules.organizations.interface import Branch, Department, JobPosition, Team
from tests.support.access import Caller, ensure_test_user
from tests.support.files import stored_file

IMPORTS: Final = "/api/v1/employee-imports"
CHECK: Final = f"{IMPORTS}/actions/check"
PURPOSE: Final = "employees.import"

type Cells = dict[str, str]
# (row, column, code) of a problem.
type Problem = tuple[int | None, str | None, str]


async def placement_codes(session: AsyncSession, records: ProfileRecords) -> Cells:
    """The codes of the records' structure, and of their employee as the manager."""
    return {
        "branch": (await session.get_one(Branch, records.branch_id)).code,
        "department": (await session.get_one(Department, records.department_id)).code,
        "team": (await session.get_one(Team, records.team_id)).code,
        "job_position": (await session.get_one(JobPosition, records.position_id)).code,
        "manager": (await session.get_one(Employee, records.employee_id)).employee_code,
    }


async def employment_type_code(session: AsyncSession, records: ProfileRecords) -> str:
    return (await session.get_one(EmploymentType, records.employment_type_id)).code


def as_csv(*rows: Cells, delimiter: str = ",") -> bytes:
    """With a heading for every column that any of the rows has."""
    headings = list(dict.fromkeys(name for row in rows for name in row))
    content = io.StringIO()
    writer = csv.DictWriter(content, headings, restval="", delimiter=delimiter)
    writer.writeheader()
    writer.writerows(rows)
    return content.getvalue().encode()


async def upload(
    session: AsyncSession, storage: ObjectStorage, caller: Caller, content: bytes, **values: Any
) -> str:
    """The caller's inspected upload, with its bytes; returns its id."""
    file_id = values.pop("id", None) or uuid.uuid7()
    await storage.write(f"files/{file_id}", io.BytesIO(content), "text/csv")
    defaults: dict[str, Any] = {
        "id": file_id,
        "purpose": PURPOSE,
        "file_name": "Synthetic.csv",
        "content_type": "text/csv",
        "size_bytes": len(content),
    }
    await ensure_test_user(session, caller.user_id)
    await stored_file(session, caller.organization_id, caller.user_id, **(defaults | values))
    await session.commit()
    return str(file_id)


@dataclass
class Importer:
    """HR's imports into profile A's organization."""

    client: httpx.AsyncClient
    session: AsyncSession
    storage: ObjectStorage
    hr: Caller
    codes: Cells
    employment_type: str

    def person(self, number: int = 1, **cells: str | None) -> Cells:
        """A valid row: placed with the records' employee, who manages them. None leaves a column
        out."""
        row = {
            "employee_code": f"SYN-I{number:03d}",
            "full_name_en": f"Synthetic Import {number}",
            **self.codes,
            "joined_on": "2024-05-01",
        }
        return {name: cell for name, cell in (row | cells).items() if cell is not None}

    async def upload(self, *rows: Cells, caller: Caller | None = None, **values: Any) -> str:
        return await self.upload_bytes(as_csv(*rows), caller=caller, **values)

    async def upload_bytes(
        self, content: bytes, *, caller: Caller | None = None, **values: Any
    ) -> str:
        return await upload(self.session, self.storage, caller or self.hr, content, **values)

    async def send(
        self,
        url: str,
        file_id: str,
        caller: Caller | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        headers = (caller or self.hr).headers | (headers or {})
        return await self.client.post(url, headers=headers, json={"file_id": file_id})

    async def check(self, *rows: Cells) -> dict[str, Any]:
        return await self.check_file(await self.upload(*rows))

    async def check_file(self, file_id: str) -> dict[str, Any]:
        response = await self.send(CHECK, file_id)
        assert response.status_code == 200, response.text
        answer: dict[str, Any] = response.json()
        return answer

    async def problems(self, *rows: Cells) -> list[Problem]:
        return problems_in(await self.check(*rows))


def problems_in(answer: dict[str, Any]) -> list[Problem]:
    return [(issue["line"], issue["column"], issue["code"]) for issue in answer["issues"]]
