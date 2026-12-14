"""Field masking (SECURITY §5, PERMISSIONS §2): restricted fields need their own permission.

A response schema names its restricted fields in a FieldMask, each with the field permission that
reveals it, such as `employees.salary.view`. The router removes the fields the caller can't see
and declares `response_model_exclude_unset=True`, so they are left out of the response rather than
sent as null. Input schemas never accept a restricted field the caller can't write.
"""

from collections.abc import Mapping, Set
from dataclasses import dataclass

from pydantic import BaseModel

from app.core.permissions import AccessContext


@dataclass(frozen=True)
class FieldMask:
    # Field name -> the permission that reveals it.
    fields: Mapping[str, str]

    async def hidden(self, access: AccessContext) -> frozenset[str]:
        """The fields this caller may not see in the active organization."""
        hidden: set[str] = set()
        for field, permission in self.fields.items():
            if await access.grant_for(permission) is None:
                hidden.add(field)
        return frozenset(hidden)

    async def apply[ModelT: BaseModel](self, model: ModelT, access: AccessContext) -> ModelT:
        return without(model, await self.hidden(access))


def without[ModelT: BaseModel](model: ModelT, hidden: Set[str]) -> ModelT:
    """A copy of `model` in which the hidden fields are unset, so serialization leaves them out."""
    if not hidden:
        return model
    values = {name: value for name, value in model if name not in hidden}
    return model.model_construct(_fields_set=model.model_fields_set - hidden, **values)
