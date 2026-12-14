"""The tenant column (DATABASE_SCHEMA §1, ARCHITECTURE §8).

Tenant data carries `organization_id NOT NULL`. Each table also declares an index or unique
constraint that starts with `organization_id`, and references to other tenant records are composite
foreign keys on `(organization_id, <record>_id)`, so a row can never point into another
organization.
"""

import uuid

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column


class TenantMixin:
    organization_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("organizations.id"), sort_order=-90
    )
