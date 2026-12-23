"""The documents of customers and opportunities (D-125): whoever may change the record links them,
and whoever sees it reads its internal ones."""

import uuid

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.crm.models import CUSTOMER, OPPORTUNITY
from app.modules.crm.permissions import DELETE, UPDATE, VIEW
from app.modules.crm.tests.support import CUSTOMERS, MODULES, OPPORTUNITIES, SalesOffice, reach_of
from app.modules.documents.tests.support import DOCUMENTS, Library
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import FeatureFlagDefinition
from tests.support.access import Caller, GrantTable
from tests.support.api import error_code, field_errors
from tests.support.http import module_client

LINKS = "/api/v1/document-links"
# The documents module's permissions, as the role templates grant them.
DOCUMENTS_VIEW, DOCUMENTS_UPDATE = "documents.view", "documents.update"
CONFIDENTIAL_VIEW = "documents.confidential.view"


def library_of(office: SalesOffice) -> Library:
    return Library(office.session, office.staff, office.grants)


async def documents_of(
    client: httpx.AsyncClient, caller: Caller, record_type: str, record_id: uuid.UUID
) -> httpx.Response:
    params = {"record_type": record_type, "record_id": str(record_id)}
    return await client.get(LINKS, params=params, headers=caller.headers)


async def attach(
    client: httpx.AsyncClient,
    caller: Caller,
    document_id: uuid.UUID,
    record_type: str,
    record_id: uuid.UUID,
) -> httpx.Response:
    body = {
        "document_id": str(document_id),
        "record_type": record_type,
        "record_id": str(record_id),
    }
    return await client.post(LINKS, json=body, headers=caller.headers)


async def test_a_sales_engineer_looks_after_the_documents_of_their_own_customers(
    client: httpx.AsyncClient, office: SalesOffice
) -> None:
    """As in the role templates: the engineer's grants reach their own records only."""
    library = library_of(office)
    engineer, colleague, manager = [await office.person() for _ in range(3)]
    own = reach_of(engineer)
    office.caller(engineer, VIEW, UPDATE, over=own)
    engineering = office.caller(engineer, DOCUMENTS_VIEW, DOCUMENTS_UPDATE, over=own)
    managing = office.caller(manager, VIEW, UPDATE, DOCUMENTS_VIEW)
    mine, theirs = await office.customer(engineer), await office.customer(colleague)

    profile = await library.document(manager, title="Synthetic company profile")
    assert (await attach(client, managing, profile, CUSTOMER, mine)).status_code == 201
    listing = await documents_of(client, engineering, CUSTOMER, mine)
    assert [item["document"]["id"] for item in listing.json()["items"]] == [str(profile)]
    page = await client.get(f"{DOCUMENTS}/{profile}", headers=engineering.headers)
    assert page.status_code == 200, page.text

    offer = await library.document(engineer, title="Synthetic offer")
    assert (await attach(client, engineering, offer, CUSTOMER, mine)).status_code == 201
    refused = await attach(client, engineering, offer, CUSTOMER, theirs)
    assert field_errors(refused) == {("record_id", "invalid_reference")}
    hidden = await documents_of(client, engineering, CUSTOMER, theirs)
    assert error_code(hidden) == (404, "not_found")

    link_id = listing.json()["items"][0]["id"]
    removed = await client.delete(f"{LINKS}/{link_id}", headers=engineering.headers)
    assert removed.status_code == 204, removed.text
    assert (
        await client.get(f"{DOCUMENTS}/{profile}", headers=engineering.headers)
    ).status_code == 404


async def test_whoever_sees_an_opportunity_reads_its_customers_documents(
    client: httpx.AsyncClient, office: SalesOffice
) -> None:
    """They see the customer, so its internal documents, but change neither."""
    library = library_of(office)
    engineer, colleague = await office.person(), await office.person()
    caller = office.caller(engineer, VIEW, UPDATE, over=reach_of(engineer))
    customer_id = await office.customer(colleague)
    opportunity_id = await office.opportunity(engineer, customer_id=customer_id)
    internal = await library.document(colleague)
    confidential = await library.document(colleague, confidentiality="confidential")
    managing = office.caller(colleague, VIEW, UPDATE, DOCUMENTS_VIEW, CONFIDENTIAL_VIEW)
    for document_id in (internal, confidential):
        assert (
            await attach(client, managing, document_id, CUSTOMER, customer_id)
        ).status_code == 201

    listing = await documents_of(client, caller, CUSTOMER, customer_id)
    assert [item["document"]["id"] for item in listing.json()["items"]] == [str(internal)]
    mine = await library.document(engineer)
    office.caller(engineer, DOCUMENTS_VIEW, over=reach_of(engineer))
    refused = await attach(client, caller, mine, CUSTOMER, customer_id)
    assert error_code(refused) == (403, "permission_denied")
    assert (await attach(client, caller, mine, OPPORTUNITY, opportunity_id)).status_code == 201


async def test_a_record_that_keeps_documents_is_not_deleted(
    client: httpx.AsyncClient, office: SalesOffice
) -> None:
    library = library_of(office)
    manager = await office.person()
    caller = office.caller(manager, VIEW, UPDATE, DELETE, DOCUMENTS_VIEW)
    opportunity_id = await office.opportunity(manager)
    customer_id = await office.customer(manager)
    for record_type, record_id, url in [
        (OPPORTUNITY, opportunity_id, f"{OPPORTUNITIES}/{opportunity_id}"),
        (CUSTOMER, customer_id, f"{CUSTOMERS}/{customer_id}"),
    ]:
        document_id = await library.document(manager)
        linked = await attach(client, caller, document_id, record_type, record_id)
        assert linked.status_code == 201, linked.text
        assert error_code(await client.delete(url, headers=caller.headers)) == (
            409,
            "record_in_use",
        )
        await client.delete(f"{LINKS}/{linked.json()['id']}", headers=caller.headers)
        assert (await client.delete(url, headers=caller.headers)).status_code == 204
        assert (
            await client.get(f"{DOCUMENTS}/{document_id}", headers=caller.headers)
        ).status_code == 200


def crm_switched_off(registry: ModuleRegistry) -> None:
    """The CRM off, as an organization may switch it off."""
    flag = FeatureFlagDefinition("module.crm", default=False)
    registry.feature_flags[flag.key] = flag


async def test_with_the_crm_switched_off_its_records_open_no_document(
    settings: Settings, db_session: AsyncSession, grants: GrantTable, office: SalesOffice
) -> None:
    library = library_of(office)
    manager = await office.person()
    caller = office.caller(manager, VIEW, UPDATE)
    customer_id = await office.customer(manager)
    document_id = await library.document(manager)
    async with module_client(
        settings, db_session, grants, *MODULES, extend=crm_switched_off
    ) as client:
        listing = await documents_of(client, caller, CUSTOMER, customer_id)
        assert error_code(listing) == (404, "not_found")
        refused = await attach(client, caller, document_id, CUSTOMER, customer_id)
        assert field_errors(refused) == {("record_type", "invalid_reference")}
