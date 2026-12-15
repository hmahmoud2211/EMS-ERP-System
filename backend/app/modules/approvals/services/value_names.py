"""The names of the people and departments a request's values choose (D-096).

Values hold ids. Their names go beside them, so an approver reads who and what was chosen without
the permission to open those records. Someone who has since left, or a closed department, keeps
its name here.
"""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.enums import FieldType
from app.modules.approvals.models import GenericRequest
from app.modules.approvals.schemas.forms import FormSchema
from app.modules.approvals.schemas.generic_requests import ValueName
from app.modules.employees.interface import employee_names
from app.modules.organizations.interface import Department, find_all


async def value_names(
    session: AsyncSession, record: GenericRequest, schema: FormSchema
) -> dict[uuid.UUID, ValueName]:
    chosen: dict[FieldType, set[uuid.UUID]] = {
        FieldType.EMPLOYEE: set(),
        FieldType.DEPARTMENT: set(),
    }
    for field in schema.all_fields():
        value = record.values.get(field.key)
        if field.type in chosen and isinstance(value, str):
            chosen[field.type].add(uuid.UUID(value))
    organization_id = record.organization_id
    people = await employee_names(session, organization_id, chosen[FieldType.EMPLOYEE])
    departments = await find_all(session, organization_id, Department, chosen[FieldType.DEPARTMENT])
    names = {
        id_: ValueName(name_en=each.name_en, name_ar=each.name_ar) for id_, each in people.items()
    }
    return names | {id_: ValueName.model_validate(each) for id_, each in departments.items()}
