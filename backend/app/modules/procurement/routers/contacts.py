"""The people to talk to at a supplier, and how it did: `/suppliers/{supplier_id}/contacts` and
`/evaluations` (D-166)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.modules.procurement.repositories.specs import EVALUATION_SPEC
from app.modules.procurement.routers.common import CONFLICT_RESPONSES, TAGS, ManageDesk, ViewDesk
from app.modules.procurement.schemas.contacts import (
    SupplierContactCreate,
    SupplierContactList,
    SupplierContactRead,
    SupplierContactUpdate,
)
from app.modules.procurement.schemas.evaluations import (
    SupplierEvaluationCreate,
    SupplierEvaluationRead,
)
from app.modules.procurement.services.contacts import SupplierContactService
from app.modules.procurement.services.evaluations import EvaluationService
from app.modules.procurement.services.views import ProcurementViews
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/suppliers/{supplier_id}", tags=TAGS)
evaluation_query = ListQueryDependency(EVALUATION_SPEC)
CONTACT = "/contacts/{contact_id}"


@router.get("/contacts", name="procurement_list_supplier_contacts")
async def list_contacts(supplier_id: uuid.UUID, desk: ViewDesk) -> SupplierContactList:
    """All of them: the primary one first, and those who have left last."""
    contacts = await SupplierContactService(desk).of(supplier_id)
    return SupplierContactList(
        items=[SupplierContactRead.model_validate(contact) for contact in contacts]
    )


@router.post(
    "/contacts",
    name="procurement_create_supplier_contact",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_contact(
    supplier_id: uuid.UUID, payload: SupplierContactCreate, desk: ManageDesk
) -> SupplierContactRead:
    contact = await SupplierContactService(desk).create(supplier_id, payload)
    return SupplierContactRead.model_validate(contact)


@router.patch(CONTACT, name="procurement_update_supplier_contact", responses=CONFLICT_RESPONSES)
async def update_contact(
    supplier_id: uuid.UUID,
    contact_id: uuid.UUID,
    payload: SupplierContactUpdate,
    desk: ManageDesk,
) -> SupplierContactRead:
    contact = await SupplierContactService(desk).update(supplier_id, contact_id, payload)
    return SupplierContactRead.model_validate(contact)


@router.delete(
    CONTACT,
    name="procurement_delete_supplier_contact",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_contact(supplier_id: uuid.UUID, contact_id: uuid.UUID, desk: ManageDesk) -> None:
    """One entered by mistake. Somebody who has left becomes inactive."""
    await SupplierContactService(desk).delete(supplier_id, contact_id)


@router.get(
    "/evaluations",
    name="procurement_list_supplier_evaluations",
    openapi_extra=evaluation_query.openapi_extra,
)
async def list_evaluations(
    supplier_id: uuid.UUID, desk: ViewDesk, query: Annotated[ListQuery, Depends(evaluation_query)]
) -> ListResponse[SupplierEvaluationRead]:
    page = await EvaluationService(desk).of(supplier_id, query)
    return listed(page, await ProcurementViews(desk).evaluations(page.items))


@router.post(
    "/evaluations",
    name="procurement_create_supplier_evaluation",
    status_code=status.HTTP_201_CREATED,
)
async def create_evaluation(
    supplier_id: uuid.UUID, payload: SupplierEvaluationCreate, desk: ManageDesk
) -> SupplierEvaluationRead:
    """How it did. It isn't changed later, only removed."""
    evaluation = await EvaluationService(desk).create(supplier_id, payload)
    [read] = await ProcurementViews(desk).evaluations([evaluation])
    return read


@router.delete(
    "/evaluations/{evaluation_id}",
    name="procurement_delete_supplier_evaluation",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_evaluation(
    supplier_id: uuid.UUID, evaluation_id: uuid.UUID, desk: ManageDesk
) -> None:
    """One entered by mistake."""
    await EvaluationService(desk).delete(supplier_id, evaluation_id)
