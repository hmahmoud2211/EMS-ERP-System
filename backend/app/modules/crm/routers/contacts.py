"""The people to talk to at a customer, and how satisfied it is: `/customers/{customer_id}/contacts`
and `/ratings` (D-121)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.modules.crm.repositories.specs import RATING_SPEC
from app.modules.crm.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    UpdateDesk,
    ViewDesk,
)
from app.modules.crm.schemas.contacts import (
    ContactCreate,
    ContactList,
    ContactRead,
    ContactUpdate,
    RatingCreate,
    RatingRead,
)
from app.modules.crm.services.contacts import ContactService
from app.modules.crm.services.views import CustomerViews
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/customers/{customer_id}", tags=TAGS)
rating_query = ListQueryDependency(RATING_SPEC)
CONTACT = "/contacts/{contact_id}"


@router.get("/contacts", name="crm_list_customer_contacts")
async def list_contacts(customer_id: uuid.UUID, desk: ViewDesk) -> ContactList:
    """All of them: the primary one first, and those who have left last."""
    contacts = await ContactService(desk).of(customer_id)
    return ContactList(items=[ContactRead.model_validate(contact) for contact in contacts])


@router.post(
    "/contacts",
    name="crm_create_customer_contact",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_contact(
    customer_id: uuid.UUID,
    payload: ContactCreate,
    desk: UpdateDesk,
) -> ContactRead:
    contact = await ContactService(desk).create(customer_id, payload)
    return ContactRead.model_validate(contact)


@router.patch(CONTACT, name="crm_update_customer_contact", responses=CONFLICT_RESPONSES)
async def update_contact(
    customer_id: uuid.UUID,
    contact_id: uuid.UUID,
    payload: ContactUpdate,
    desk: UpdateDesk,
) -> ContactRead:
    service = ContactService(desk)
    return ContactRead.model_validate(await service.update(customer_id, contact_id, payload))


@router.delete(
    CONTACT,
    name="crm_delete_customer_contact",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_contact(
    customer_id: uuid.UUID,
    contact_id: uuid.UUID,
    desk: UpdateDesk,
) -> None:
    """One entered by mistake. `409 record_in_use` once anything names them: somebody who has left
    becomes inactive."""
    await ContactService(desk).delete(customer_id, contact_id)


@router.get("/ratings", name="crm_list_customer_ratings", openapi_extra=rating_query.openapi_extra)
async def list_ratings(
    customer_id: uuid.UUID,
    desk: ViewDesk,
    query: Annotated[ListQuery, Depends(rating_query)],
) -> ListResponse[RatingRead]:
    page = await ContactService(desk).ratings_of(customer_id, query)
    return listed(page, await CustomerViews(desk).ratings(page.items))


@router.post("/ratings", name="crm_create_customer_rating", status_code=status.HTTP_201_CREATED)
async def create_rating(
    customer_id: uuid.UUID,
    payload: RatingCreate,
    desk: UpdateDesk,
) -> RatingRead:
    """What the customer answered when somebody asked. It isn't changed later, only removed."""
    rating = await ContactService(desk).rate(customer_id, payload)
    [read] = await CustomerViews(desk).ratings([rating])
    return read


@router.delete(
    "/ratings/{rating_id}",
    name="crm_delete_customer_rating",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_rating(
    customer_id: uuid.UUID,
    rating_id: uuid.UUID,
    desk: UpdateDesk,
) -> None:
    """One entered by mistake."""
    await ContactService(desk).remove_rating(customer_id, rating_id)
