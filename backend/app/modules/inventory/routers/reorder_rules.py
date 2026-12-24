"""The points where a product is ordered again: `/reorder-rules` (D-163)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.inventory.repositories.control_specs import REORDER_SPEC
from app.modules.inventory.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageWarehouses,
    CanView,
)
from app.modules.inventory.schemas.reorder import (
    ReorderRuleCreate,
    ReorderRuleRead,
    ReorderRuleUpdate,
)
from app.modules.inventory.services.control_views import rule_reads
from app.modules.inventory.services.reorder import ReorderRules
from app.shared.http import set_location
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/reorder-rules", tags=TAGS)
list_query = ListQueryDependency(REORDER_SPEC)
ITEM = "/{rule_id}"


@router.get("", name="inventory_list_reorder_rules", openapi_extra=list_query.openapi_extra)
async def list_reorder_rules(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[ReorderRuleRead]:
    page = await ReorderRules(session, access).page(query)
    return listed(page, await rule_reads(session, access.organization_id, page.items))


# Before the route of one rule, whose id it would be taken for.
@router.get("/due", name="inventory_list_due_reorder_rules", openapi_extra=list_query.openapi_extra)
async def list_due_reorder_rules(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[ReorderRuleRead]:
    """What to order now: what is available is at the reorder point, or below it."""
    page = await ReorderRules(session, access).page(query, only_due=True)
    return listed(page, await rule_reads(session, access.organization_id, page.items))


@router.post(
    "",
    name="inventory_create_reorder_rule",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_reorder_rule(
    payload: ReorderRuleCreate,
    session: DbSession,
    access: CanManageWarehouses,
    request: Request,
    response: Response,
) -> ReorderRuleRead:
    """One for a product in a warehouse."""
    rule = await ReorderRules(session, access).create(payload)
    set_location(request, response, "inventory_get_reorder_rule", rule_id=rule.id)
    [read] = await rule_reads(session, access.organization_id, [rule])
    return read


@router.get(ITEM, name="inventory_get_reorder_rule")
async def get_reorder_rule(
    rule_id: uuid.UUID, session: DbSession, access: CanView
) -> ReorderRuleRead:
    rule = await ReorderRules(session, access).get(rule_id)
    [read] = await rule_reads(session, access.organization_id, [rule])
    return read


@router.patch(ITEM, name="inventory_update_reorder_rule", responses=CONFLICT_RESPONSES)
async def update_reorder_rule(
    rule_id: uuid.UUID,
    payload: ReorderRuleUpdate,
    session: DbSession,
    access: CanManageWarehouses,
) -> ReorderRuleRead:
    rule = await ReorderRules(session, access).update(rule_id, payload)
    [read] = await rule_reads(session, access.organization_id, [rule])
    return read


@router.delete(ITEM, name="inventory_delete_reorder_rule", status_code=status.HTTP_204_NO_CONTENT)
async def delete_reorder_rule(
    rule_id: uuid.UUID, session: DbSession, access: CanManageWarehouses
) -> None:
    await ReorderRules(session, access).delete(rule_id)
