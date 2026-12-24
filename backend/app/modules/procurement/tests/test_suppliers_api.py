"""Suppliers: entered once, sorted, approved, and known to the ledger (D-166)."""

import uuid

import httpx
import pytest

from app.modules.documents.tests.support import Library
from app.modules.finance.tests.partners import partner_of
from app.modules.procurement.models import SUPPLIER
from app.modules.procurement.permissions import SUPPLIERS_MANAGE, VIEW
from app.modules.procurement.tests.support import CATEGORIES, SUPPLIERS, Api, PurchasingOffice, made
from tests.support.api import error_code, field_errors

LINKS = "/api/v1/document-links"
FULL = {
    "name_en": "Synthetic Supplies",
    "name_ar": "توريدات تجريبية",
    "tax_registration_no": "SYN-TAX-1",
    "commercial_registration_no": "SYN-CR-1",
    "email": "sales@supplier.example",
    "phone": "+20 2 0000 0000",
    "website": "supplier.example",
    "country_code": "EG",
    "city": "Cairo",
    "address": "1 Synthetic Street",
    "currency_code": "USD",
    "payment_terms_days": 45,
    "payment_terms_note": "30% in advance",
    "lead_time_days": 21,
    "notes": "Synthetic",
}


async def test_keeps_a_supplier_that_the_ledger_knows(api: Api, office: PurchasingOffice) -> None:
    sensors = await office.supplier_category(code="SYN-A")
    panels = await office.supplier_category(code="SYN-B")
    supplier = made(await api.post(SUPPLIERS, **FULL, category_ids=[str(panels), str(sensors)]))
    assert {name: supplier[name] for name in FULL} == FULL
    assert supplier["number"] == "SUP-00001"
    assert [each["code"] for each in supplier["categories"]] == ["SYN-A", "SYN-B"]
    assert (supplier["approval_status"], supplier["status"]) == ("unreviewed", "active")
    assert (supplier["primary_contact"], supplier["performance"]) == (None, None)
    partner = await partner_of(office.session, SUPPLIER, uuid.UUID(supplier["id"]))
    assert (partner.partner_kind, partner.name_en) == ("supplier", FULL["name_en"])

    url = f"{SUPPLIERS}/{supplier['id']}"
    renamed = made(await api.patch(url, version=1, name_en="Synthetic Trading"))
    assert renamed["payment_terms_days"] == 45
    made(await api.post(f"{url}/actions/deactivate", version=renamed["version"]))
    partner = await partner_of(office.session, SUPPLIER, uuid.UUID(supplier["id"]))
    assert (partner.name_en, partner.status) == ("Synthetic Trading", "inactive")


async def test_a_supplier_is_entered_once(api: Api) -> None:
    first = made(await api.post(SUPPLIERS, **FULL))
    same_name = await api.post(SUPPLIERS, name_ar="توريدات تجريبيه")
    assert error_code(same_name) == (409, "procurement.supplier_exists")
    assert same_name.json()["error"]["details"][0]["params"] == {"number": first["number"]}
    twin = made(await api.post(SUPPLIERS, name_en="synthetic supplies", allow_same_name=True))
    taken = await api.patch(f"{SUPPLIERS}/{twin['id']}", version=1, tax_registration_no="SYN-TAX-1")
    assert error_code(taken) == (409, "duplicate_record")
    assert field_errors(taken) == {("tax_registration_no", "not_unique")}
    # Its own name, written again, isn't another's.
    made(await api.patch(f"{SUPPLIERS}/{twin['id']}", version=1, name_en="synthetic supplies"))


@pytest.mark.parametrize(
    ("values", "error"),
    [
        ({"name_en": None}, ("name_en", "required")),
        ({"currency_code": "ZZZ"}, ("currency_code", "invalid_reference")),
        ({"country_code": "ZZ"}, ("country_code", "invalid_reference")),
        ({"payment_terms_days": -1}, ("payment_terms_days", "out_of_range")),
        ({"lead_time_days": 731}, ("lead_time_days", "out_of_range")),
        ({"category_ids": [str(uuid.uuid7())]}, ("category_ids.0", "invalid_reference")),
    ],
)
async def test_what_a_supplier_says(
    api: Api, values: dict[str, object], error: tuple[str, str]
) -> None:
    response = await api.post(SUPPLIERS, **({"name_en": "Synthetic"} | values))
    assert response.status_code == 422, response.text
    assert error in field_errors(response)


async def test_its_categories_are_replaced_as_a_whole(api: Api, office: PurchasingOffice) -> None:
    first, second = await office.supplier_category(), await office.supplier_category()
    supplier = made(await api.post(SUPPLIERS, name_en="Synthetic", category_ids=[str(first)]))
    url = f"{SUPPLIERS}/{supplier['id']}"
    category = f"{CATEGORIES}/{first}"
    made(await api.post(f"{category}/actions/deactivate", version=1))
    # One out of use stays with a supplier that has it.
    both = made(await api.patch(url, version=1, category_ids=[str(first), str(second)]))
    assert {each["id"] for each in both["categories"]} == {str(first), str(second)}
    assert both["version"] == 2
    assert await api.ids(SUPPLIERS, category_id=str(first)) == [supplier["id"]]
    assert error_code(await api.delete(category)) == (409, "record_in_use")
    moved = made(await api.patch(url, version=2, category_ids=[str(second)]))
    assert [each["id"] for each in moved["categories"]] == [str(second)]
    assert await api.ids(SUPPLIERS, category_id=str(first)) == []
    refused = await api.patch(url, version=3, category_ids=[str(first)])
    assert field_errors(refused) == {("category_ids.0", "inactive_reference")}


async def test_the_approved_list(api: Api, office: PurchasingOffice, manager_id: str) -> None:
    supplier_id = await office.supplier()
    url = f"{SUPPLIERS}/{supplier_id}"
    approved = made(await api.post(f"{url}/actions/approve", version=1, note="Synthetic visit"))
    assert approved["approval_status"] == "approved"
    assert approved["approval_decided_by"]["id"] == manager_id
    assert approved["approval_note"] == "Synthetic visit"
    assert await api.ids(SUPPLIERS, approval_status="approved") == [str(supplier_id)]
    again = await api.post(f"{url}/actions/approve", version=2)
    assert error_code(again) == (409, "invalid_state_transition")
    assert field_errors(await api.post(f"{url}/actions/refuse", version=2)) == {
        ("note", "required")
    }
    refused = made(await api.post(f"{url}/actions/refuse", version=2, note="Late again"))
    assert (refused["approval_status"], refused["approval_note"]) == ("refused", "Late again")
    assert await api.ids(SUPPLIERS, approval_status="approved") == []


async def test_one_out_of_use_is_not_approved(api: Api, office: PurchasingOffice) -> None:
    supplier_id = await office.supplier(status="inactive")
    response = await api.post(f"{SUPPLIERS}/{supplier_id}/actions/approve", version=1)
    assert error_code(response) == (409, "procurement.supplier_inactive")


async def test_deletes_only_one_that_nothing_needs(
    api: Api, office: PurchasingOffice, manager_id: str
) -> None:
    supplier_id, paid_id = await office.supplier(), await office.supplier()
    await office.contact(supplier_id)
    await office.evaluation(supplier_id)
    await office.price(supplier_id)
    await office.account(paid_id, uuid.UUID(manager_id))
    kept = await api.delete(f"{SUPPLIERS}/{paid_id}")
    assert error_code(kept) == (409, "record_in_use")
    assert (await api.delete(f"{SUPPLIERS}/{supplier_id}")).status_code == 204
    assert error_code(await api.get(f"{SUPPLIERS}/{supplier_id}")) == (404, "not_found")
    partner = await partner_of(office.session, SUPPLIER, supplier_id)
    assert partner.status == "inactive"


async def test_a_stale_change_is_refused(api: Api, office: PurchasingOffice) -> None:
    url = f"{SUPPLIERS}/{await office.supplier()}"
    made(await api.patch(url, version=1, city="Giza"))
    stale = await api.patch(url, version=1, city="Cairo")
    assert error_code(stale) == (409, "version_conflict")


async def test_says_what_the_caller_may_do(api: Api, reader: Api, office: PurchasingOffice) -> None:
    url = f"{SUPPLIERS}/{await office.supplier()}"
    names = ("can_manage", "can_approve", "can_view_prices", "can_manage_bank_accounts")
    mine, theirs = made(await api.get(url)), made(await reader.get(url))
    assert [mine[name] for name in names] == [True] * 4
    assert [theirs[name] for name in names] == [False] * 4


async def test_search_finds_a_supplier_for_whoever_sees_them(
    client: httpx.AsyncClient, reader: Api, office: PurchasingOffice, elsewhere: PurchasingOffice
) -> None:
    supplier_id = await office.supplier(name_ar="توريدات الأهرام", tax_registration_no="SYN-77")
    await elsewhere.supplier(name_ar="توريدات الأهرام")
    stranger = Api(client, office.caller(await office.person()))
    for term in ("الاهرام", "syn-77", "SUP-TEST"):
        found = made(await reader.get("/api/v1/search", q=term))["items"]
        assert [item["entity_id"] for item in found] == [str(supplier_id)], term
        assert made(await stranger.get("/api/v1/search", q=term))["items"] == []


async def test_whoever_manages_suppliers_links_their_documents(
    client: httpx.AsyncClient, office: PurchasingOffice
) -> None:
    library = Library(office.session, office.staff, office.grants)
    buyer, engineer = await office.person(), await office.person()
    buying = Api(client, office.caller(buyer, VIEW, SUPPLIERS_MANAGE, "documents.view"))
    reading = Api(client, office.caller(engineer, VIEW, "documents.view"))
    supplier_id = await office.supplier()
    certificate = await library.document(buyer, title="Synthetic certificate")
    record = {"record_type": SUPPLIER, "record_id": str(supplier_id)}
    refused = await reading.post(LINKS, **record, document_id=str(certificate))
    assert error_code(refused) == (403, "permission_denied")
    made(await buying.post(LINKS, **record, document_id=str(certificate)))
    listing = made(await reading.get(LINKS, **record))
    assert [item["document"]["id"] for item in listing["items"]] == [str(certificate)]
    kept = await buying.delete(f"{SUPPLIERS}/{supplier_id}")
    assert error_code(kept) == (409, "record_in_use")


async def test_a_category_has_a_code_of_its_own(api: Api) -> None:
    made(await api.post(CATEGORIES, code="syn-a", name_en="Synthetic"))
    again = await api.post(CATEGORIES, code="SYN-A", name_ar="تجريبي")
    assert error_code(again) == (409, "duplicate_record")
    assert field_errors(again) == {("code", "not_unique")}
