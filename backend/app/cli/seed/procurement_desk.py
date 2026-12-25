"""Whom the synthetic purchases are made as: somebody of the seed, with its authority."""

from app.cli.runtime import Operator
from app.cli.seed.data import EMAIL_DOMAIN
from app.cli.seed.seeding import Seeding
from app.core.permissions import AccessContext
from app.modules.procurement.services.order_desk import OrderDesk
from app.modules.procurement.services.request_desk import RequestDesk
from app.modules.procurement.services.rfq_desk import RfqDesk


def access_of(seeding: Seeding, who: str, permission: str) -> AccessContext:
    caller = Operator(seeding.ids[f"{who}@{EMAIL_DOMAIN}"])
    return caller.access(seeding.organization_id, permission)


def order_desk(seeding: Seeding, who: str, permission: str) -> OrderDesk:
    access = access_of(seeding, who, permission)
    return OrderDesk(RfqDesk(RequestDesk(seeding.session, seeding.runtime.registry, access)))
