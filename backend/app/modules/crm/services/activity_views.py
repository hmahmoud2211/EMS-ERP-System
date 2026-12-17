"""Builds the read models of activities, with a fixed number of queries per page."""

from collections.abc import Collection

from app.modules.crm.enums import ActivityKind, ActivityStatus
from app.modules.crm.models import CrmActivity, Customer, CustomerContact, Lead, Opportunity
from app.modules.crm.permissions import ACTIVITIES_MANAGE
from app.modules.crm.schemas.activities import ActivityRead
from app.modules.crm.schemas.contacts import ContactSummary
from app.modules.crm.schemas.customers import CustomerSummary
from app.modules.crm.schemas.leads import LeadSummary
from app.modules.crm.schemas.opportunities import OpportunitySummary
from app.modules.crm.services.access import CrmDesk
from app.modules.crm.services.related import Related


class ActivityViews:
    def __init__(self, desk: CrmDesk) -> None:
        self.desk = desk
        self.related = Related(desk)

    async def read(self, activity: CrmActivity) -> ActivityRead:
        [item] = await self.items([activity])
        return item

    async def items(self, rows: Collection[CrmActivity]) -> list[ActivityRead]:
        of = self.related.of
        customers = await of(Customer, CustomerSummary, (x.customer_id for x in rows))
        contacts = await of(CustomerContact, ContactSummary, (x.contact_id for x in rows))
        leads = await of(Lead, LeadSummary, (x.lead_id for x in rows))
        opportunities = await of(Opportunity, OpportunitySummary, (x.opportunity_id for x in rows))
        people = [x.owner_user_id for x in rows] + [x.created_by_id for x in rows]
        users = await self.related.users(people)
        changeable = await self._changeable(rows)
        return [
            ActivityRead(
                id=row.id,
                kind=ActivityKind(row.kind),
                subject=row.subject,
                status=ActivityStatus(row.status),
                scheduled_at=row.scheduled_at,
                done_at=row.done_at,
                owner=users.get(row.owner_user_id),
                customer=customers.get(row.customer_id),
                contact=contacts.get(row.contact_id),
                lead=leads.get(row.lead_id),
                opportunity=opportunities.get(row.opportunity_id),
                notes=row.notes,
                result=row.result,
                remind_minutes_before=row.remind_minutes_before,
                can_change=row.id in changeable,
                version=row.version,
                created_by=users.get(row.created_by_id),
                created_at=row.created_at,
                updated_at=row.updated_at,
            )
            for row in rows
        ]

    async def _changeable(self, rows: Collection[CrmActivity]) -> set[object]:
        ids = [row.id for row in rows]
        activities = self.desk.activities
        mine = activities.repository.scoped(
            CrmActivity.id.in_(ids), await activities.owned(ACTIVITIES_MANAGE)
        )
        return set(
            (await self.desk.session.execute(mine.with_only_columns(CrmActivity.id))).scalars()
        )
