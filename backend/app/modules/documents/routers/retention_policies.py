"""Retention policies: `/retention-policies` (D-092). They have no deletion: `active: false` takes
one out of use, and documents already under it stay under it."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.core.database import DbSession
from app.core.permissions import AccessContext
from app.modules.documents.models import RetentionPolicy
from app.modules.documents.repositories.specs import RETENTION_POLICY_SPEC
from app.modules.documents.routers.common import CONFLICT_RESPONSES, TAGS, CanManageRetention
from app.modules.documents.schemas.catalogs import (
    RetentionPolicyCreate,
    RetentionPolicyRead,
    RetentionPolicyUpdate,
)
from app.modules.documents.services.catalogs import CatalogService
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/retention-policies", tags=TAGS)
list_query = ListQueryDependency(RETENTION_POLICY_SPEC)
ITEM = "/{retention_policy_id}"


def _service(session: DbSession, access: AccessContext) -> CatalogService[RetentionPolicy]:
    return CatalogService(session, access.organization_id, RetentionPolicy)


@router.get("", name="documents_list_retention_policies", openapi_extra=list_query.openapi_extra)
async def list_retention_policies(
    session: DbSession, access: CanManageRetention, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[RetentionPolicyRead]:
    page = await _service(session, access).page(query)
    return ListResponse[RetentionPolicyRead].from_page(page, RetentionPolicyRead)


@router.post(
    "",
    name="documents_create_retention_policy",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_retention_policy(
    payload: RetentionPolicyCreate, session: DbSession, access: CanManageRetention
) -> RetentionPolicyRead:
    return RetentionPolicyRead.model_validate(await _service(session, access).create(payload))


@router.get(ITEM, name="documents_get_retention_policy")
async def get_retention_policy(
    retention_policy_id: uuid.UUID, session: DbSession, access: CanManageRetention
) -> RetentionPolicyRead:
    return RetentionPolicyRead.model_validate(
        await _service(session, access).get(retention_policy_id)
    )


@router.patch(ITEM, name="documents_update_retention_policy", responses=CONFLICT_RESPONSES)
async def update_retention_policy(
    retention_policy_id: uuid.UUID,
    payload: RetentionPolicyUpdate,
    session: DbSession,
    access: CanManageRetention,
) -> RetentionPolicyRead:
    """Applies to every document under the policy, from the next daily run."""
    record = await _service(session, access).update(retention_policy_id, payload)
    return RetentionPolicyRead.model_validate(record)
