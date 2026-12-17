"""What a new organization's CRM starts with (D-122)."""

import uuid

import httpx
from sqlalchemy import func, select

from app.modules.crm.models import LeadSource, LostReason, PipelineStage
from app.modules.crm.services.setup import DEFAULT_LOST_REASONS, DEFAULT_SOURCES, DEFAULT_STAGES
from app.modules.crm.tests.support import SalesOffice
from app.shared.services.scope import DataScope
from tests.support.access import Caller


async def test_a_new_organization_has_a_pipeline_to_start_from(
    client: httpx.AsyncClient, office: SalesOffice
) -> None:
    admin = Caller((await office.person()).user_id, office.organization_id)
    office.grants.grant(
        admin.user_id, office.organization_id, "organizations.create", scope=DataScope.ALL
    )
    body = {
        "code": "SYN-CRM",
        "legal_name_en": "Synthetic company",
        "country_code": "EG",
        "base_currency_code": "EGP",
        "timezone": "Africa/Cairo",
        "default_locale": "en",
        "fiscal_year_start_month": 1,
    }
    response = await client.post("/api/v1/organizations", json=body, headers=admin.headers)
    assert response.status_code == 201, response.text
    organization_id = uuid.UUID(response.json()["id"])
    for model, defaults in (
        (PipelineStage, DEFAULT_STAGES),
        (LeadSource, DEFAULT_SOURCES),
        (LostReason, DEFAULT_LOST_REASONS),
    ):
        statement = select(func.count()).where(model.organization_id == organization_id)
        assert (await office.session.execute(statement)).scalar_one() == len(defaults)
