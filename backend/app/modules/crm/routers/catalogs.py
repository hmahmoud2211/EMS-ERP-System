"""The lists that an organization sets up for its CRM, such as `/customer-segments` (D-121, D-122).

They all work alike, so one function makes the routes of each. None has a deletion: `active:
false` takes an entry out of use.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.core.database import DbSession
from app.modules.crm.models import CatalogEntry, CustomerSegment, LeadSource, LostReason
from app.modules.crm.repositories.specs import catalog_spec
from app.modules.crm.routers.common import CONFLICT_RESPONSES, TAGS, CanManagePipeline, CanView
from app.modules.crm.schemas.catalogs import CatalogCreate, CatalogRead, CatalogUpdate
from app.modules.crm.services.catalogs import CatalogService
from app.shared.repositories.records import RecordRepository
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency


def catalog_router(path: str, name: str, model: type[CatalogEntry]) -> APIRouter:
    """`name` is the entry's, for the operation ids: `crm_list_lead_sources`."""
    router = APIRouter(prefix=path, tags=TAGS)
    list_query = ListQueryDependency(catalog_spec(model))

    @router.get("", name=f"crm_list_{name}s", openapi_extra=list_query.openapi_extra)
    async def list_entries(
        session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
    ) -> ListResponse[CatalogRead]:
        """To choose from, so whoever sees any of the CRM reads them all."""
        page = await RecordRepository(session, model, access.organization_id).page(query)
        return ListResponse[CatalogRead].from_page(page, CatalogRead)

    @router.post(
        "",
        name=f"crm_create_{name}",
        status_code=status.HTTP_201_CREATED,
        responses=CONFLICT_RESPONSES,
    )
    async def create_entry(
        payload: CatalogCreate, session: DbSession, access: CanManagePipeline
    ) -> CatalogRead:
        entry = await CatalogService(session, access, model).create(payload)
        return CatalogRead.model_validate(entry)

    @router.patch("/{entry_id}", name=f"crm_update_{name}", responses=CONFLICT_RESPONSES)
    async def update_entry(
        entry_id: uuid.UUID, payload: CatalogUpdate, session: DbSession, access: CanManagePipeline
    ) -> CatalogRead:
        """A new name shows on every record that has it."""
        entry = await CatalogService(session, access, model).update(entry_id, payload)
        return CatalogRead.model_validate(entry)

    return router


segments = catalog_router("/customer-segments", "customer_segment", CustomerSegment)
sources = catalog_router("/lead-sources", "lead_source", LeadSource)
lost_reasons = catalog_router("/lost-reasons", "lost_reason", LostReason)
