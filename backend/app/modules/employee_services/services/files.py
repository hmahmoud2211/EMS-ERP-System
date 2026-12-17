"""Files of service orders (D-092, D-111): what came of one, such as the letter somebody asked for,
which whoever asked and whoever sees the order may open. Whoever sees an order may also open what
came with its request."""

import uuid
from typing import Final

from sqlalchemy import ColumnElement
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Member
from app.modules.employee_services.models import ServiceOrder
from app.modules.employee_services.permissions import MODULE_ID, VIEW
from app.modules.employee_services.repositories.orders import OrderRepository
from app.shared.services.files.kinds import ATTACHMENTS, FilePurpose
from app.shared.services.scope import OrgScope

RESULT: Final = FilePurpose(f"{MODULE_ID}.result", ATTACHMENTS)


async def may_read_result(session: AsyncSession, member: Member, order_id: uuid.UUID) -> bool:
    order = await OrderRepository(session, member.organization_id).get(order_id)
    if order is not None and order.requester_user_id == member.principal.user_id:
        return True
    return await _sees(session, member, ServiceOrder.id == order_id)


async def may_read_request(session: AsyncSession, member: Member, request_id: uuid.UUID) -> bool:
    """Beside those the request's own rules let: whoever does what it asks for."""
    return await _sees(session, member, ServiceOrder.generic_request_id == request_id)


async def _sees(session: AsyncSession, member: Member, condition: ColumnElement[bool]) -> bool:
    grant = await member.grant_for(VIEW)
    if grant is None:
        return False
    scope = OrgScope(member.organization_id, grant.scope, grant.reach)
    orders = OrderRepository(session, member.organization_id)
    return await orders.in_scope(scope, condition) is not None
