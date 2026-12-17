"""What the caller can ask for, `/me/employee-services`, and what became of it,
`/me/service-orders` (D-111). Asking is raising a request of the service's type, through
`/generic-requests`."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.core.database import DbSession
from app.modules.employee_services.repositories.orders import OrderRepository
from app.modules.employee_services.repositories.specs import OWN_ORDER_SPEC
from app.modules.employee_services.routers.common import TAGS, Own
from app.modules.employee_services.schemas.catalogue import OfferedServices
from app.modules.employee_services.schemas.orders import OwnOrderRead
from app.modules.employee_services.services.catalogue import offered_services
from app.modules.employee_services.services.orders import own_order
from app.modules.employee_services.services.views import ServiceViews
from app.shared.registries import get_registry
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/me", tags=TAGS)
list_query = ListQueryDependency(OWN_ORDER_SPEC)


@router.get("/employee-services", name="employee_services_list_offered")
async def list_offered(session: DbSession, member: Own, request: Request) -> OfferedServices:
    """In the order of the request catalogue."""
    services = await offered_services(session, get_registry(request.app), member)
    items = await ServiceViews(session, member.organization_id).offered(services)
    return OfferedServices(items=items)


@router.get(
    "/service-orders", name="employee_services_list_own", openapi_extra=list_query.openapi_extra
)
async def list_own(
    session: DbSession, member: Own, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[OwnOrderRead]:
    """`generic_request_id` finds the one that came of a request, once it is approved."""
    orders = OrderRepository(session, member.organization_id)
    page = await orders.page_of(member.principal.user_id, query)
    return listed(page, await ServiceViews(session, member.organization_id).own(page.items))


@router.get("/service-orders/{service_order_id}", name="employee_services_get_own")
async def get_own(service_order_id: uuid.UUID, session: DbSession, member: Own) -> OwnOrderRead:
    organization_id = member.organization_id
    order = await own_order(session, organization_id, member.principal.user_id, service_order_id)
    [read] = await ServiceViews(session, organization_id).own([order])
    return read
