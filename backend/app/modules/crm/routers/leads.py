"""Leads: `/leads` (D-122). The scope of the caller's permission says whose."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.modules.crm.repositories.specs import LEAD_SPEC
from app.modules.crm.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CreateDesk,
    DeleteDesk,
    UpdateDesk,
    ViewDesk,
)
from app.modules.crm.schemas.leads import (
    LeadCreate,
    LeadDisqualify,
    LeadListItem,
    LeadQualify,
    LeadRead,
    LeadUpdate,
)
from app.modules.crm.services.leads import LeadService
from app.modules.crm.services.pipeline_views import LeadViews
from app.modules.crm.services.qualification import Qualification
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/leads", tags=TAGS)
list_query = ListQueryDependency(LEAD_SPEC)
ITEM = "/{lead_id}"


@router.get("", name="crm_list_leads", openapi_extra=list_query.openapi_extra)
async def list_leads(
    desk: ViewDesk, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[LeadListItem]:
    page = await desk.leads.page(query)
    return listed(page, await LeadViews(desk).list_items(page.items))


@router.post("", name="crm_create_lead", status_code=status.HTTP_201_CREATED)
async def create_lead(
    payload: LeadCreate, desk: CreateDesk, request: Request, response: Response
) -> LeadRead:
    lead = await LeadService(desk).create(payload)
    set_location(request, response, "crm_get_lead", lead_id=lead.id)
    return await LeadViews(desk).read(lead)


@router.get(ITEM, name="crm_get_lead")
async def get_lead(lead_id: uuid.UUID, desk: ViewDesk) -> LeadRead:
    return await LeadViews(desk).read(await desk.leads.to_read(lead_id))


@router.patch(ITEM, name="crm_update_lead", responses=CONFLICT_RESPONSES)
async def update_lead(lead_id: uuid.UUID, payload: LeadUpdate, desk: UpdateDesk) -> LeadRead:
    return await LeadViews(desk).read(await LeadService(desk).update(lead_id, payload))


@router.delete(
    ITEM,
    name="crm_delete_lead",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_lead(lead_id: uuid.UUID, desk: DeleteDesk) -> None:
    """One entered by mistake. `409 record_in_use` once an activity or an opportunity names it."""
    await LeadService(desk).delete(lead_id)


@router.post(f"{ITEM}/actions/contact", name="crm_contact_lead", responses=CONFLICT_RESPONSES)
async def contact_lead(lead_id: uuid.UUID, payload: ActionRequest, desk: UpdateDesk) -> LeadRead:
    """Somebody got in touch with them."""
    lead = await LeadService(desk).act(lead_id, "contact", payload.version)
    return await LeadViews(desk).read(lead)


@router.post(f"{ITEM}/actions/qualify", name="crm_qualify_lead", responses=CONFLICT_RESPONSES)
async def qualify_lead(lead_id: uuid.UUID, payload: LeadQualify, desk: CreateDesk) -> LeadRead:
    """Makes a customer of the lead, or takes the one chosen, with its contact and an opportunity.
    `409 crm.customer_exists` names the customer that has the lead's name already: choose that one,
    or send `allow_same_name`."""
    return await LeadViews(desk).read(await Qualification(desk).qualify(lead_id, payload))


@router.post(f"{ITEM}/actions/disqualify", name="crm_disqualify_lead", responses=CONFLICT_RESPONSES)
async def disqualify_lead(
    lead_id: uuid.UUID, payload: LeadDisqualify, desk: UpdateDesk
) -> LeadRead:
    lead = await LeadService(desk).act(lead_id, "disqualify", payload.version, payload.reason)
    return await LeadViews(desk).read(lead)


@router.post(f"{ITEM}/actions/reopen", name="crm_reopen_lead", responses=CONFLICT_RESPONSES)
async def reopen_lead(lead_id: uuid.UUID, payload: ActionRequest, desk: UpdateDesk) -> LeadRead:
    lead = await LeadService(desk).act(lead_id, "reopen", payload.version)
    return await LeadViews(desk).read(lead)
