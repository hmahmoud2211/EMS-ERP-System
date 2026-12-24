"""What a walk through Phase 6 needs beyond the seed, made through the API by gate_server.py.

Turns the modules on, which are off until the phase is signed off, and gives the synthetic sales
engineer the warehouse manager's and the procurement manager's roles, so that one account sees and
changes both. The sales manager approves purchase requests, and has no grant for purchasing. Then
two suppliers, a purchase request, and its quotations to compare: all synthetic."""

from datetime import date, timedelta

BUYER, APPROVER = "sales.engineer", "sales.manager"
TODAY = date.today()


def days(count):
    return (TODAY + timedelta(days=count)).isoformat()


def user_id(api, who):
    users = api("GET", "/users?limit=100")["items"]
    return next(each["id"] for each in users if each["email"].startswith(f"{who}@"))


def approvals(api):
    """Every purchase request waits for the approver."""
    entity = {"entity_type": "procurement.purchase_request"}
    names = {"code": "synthetic_purchasing", "name_en": "Purchasing", "name_ar": "المشتريات"}
    definition = api("POST", "/workflow-definitions", {**names, **entity})["id"]
    version = api("GET", f"/workflow-definitions/{definition}/versions")[0]["id"]
    step = {
        "step_order": 1,
        "name_en": "Manager",
        "name_ar": "المدير",
        "resolver_type": "specific_user",
        "resolver_config": {"user_id": user_id(api, APPROVER)},
    }
    api("PUT", f"/workflow-versions/{version}/steps", {"steps": [step]})
    api("POST", f"/workflow-versions/{version}/actions/publish")
    api("POST", "/request-types", {**names, **entity, "workflow_definition_id": definition})


def suppliers(buyer):
    category = buyer("POST", "/supplier-categories", {"code": "AUT", "name_en": "Automation"})["id"]
    made = [
        buyer(
            "POST",
            "/suppliers",
            {
                "name_en": name,
                "name_ar": arabic,
                "email": f"sales@{domain}.example",
                "phone": phone,
                "city": "Cairo",
                "country_code": "EG",
                "currency_code": currency,
                "payment_terms_days": 30,
                "lead_time_days": 14,
                "category_ids": [category],
            },
        )
        for name, arabic, domain, phone, currency in (
            ("Synthetic Automation Supplies", "التوريدات التجريبية", "supplies", "+20225550100", "EGP"),
            ("Synthetic Import House", "دار الاستيراد التجريبية", "imports", "+20225550101", "USD"),
        )
    ]
    first = made[0]["id"]
    buyer("POST", f"/suppliers/{first}/actions/approve", {"version": 1})
    person = {"name": "Synthetic Contact", "job_title": "Sales", "mobile": "+201000000000"}
    buyer("POST", f"/suppliers/{first}/contacts", {**person, "is_primary": True})
    scores = {"quality": 5, "delivery": 4, "price": 3, "service": 4}
    buyer("POST", f"/suppliers/{first}/evaluations", {"evaluated_on": TODAY.isoformat(), **scores})
    account = {"bank_name": "Synthetic Bank", "holder_name": "Synthetic Automation Supplies"}
    number = {"number_type": "local", "number": "000SYNTHETIC0001", "currency_code": "EGP"}
    buyer("POST", "/supplier-bank-accounts", {**account, **number, "supplier_id": first})
    return [each["id"] for each in made]


def purchasing(buyer, approver, supplier_ids):
    products = buyer("GET", "/products")["items"][:2]
    unit = buyer("GET", "/units-of-measure")["items"][0]["id"]
    department = buyer("GET", "/departments")["items"][0]["id"]
    price = {"product_id": products[0]["id"], "unit_price": "118.5", "currency_code": "EGP"}
    buyer(
        "POST",
        "/supplier-prices",
        {**price, "supplier_id": supplier_ids[0], "valid_from": TODAY.isoformat()},
    )
    lines = [
        *(
            {"product_id": each["id"], "quantity": "4", "estimated_unit_price": "120"}
            for each in products
        ),
        {"description": "Synthetic installation work", "unit_id": unit, "quantity": "1"},
    ]
    asked = {"department_id": department, "currency_code": "EGP", "needed_by": days(30)}
    buyer("POST", "/purchase-requests", {**asked, "title": "Synthetic spare parts", "lines": lines})
    request = buyer(
        "POST", "/purchase-requests", {**asked, "title": "Synthetic pump station", "lines": lines}
    )
    path = f"/purchase-requests/{request['id']}"
    buyer("POST", f"{path}/actions/submit", {"version": request["version"]})
    step = approver("GET", "/approval-tasks")["items"][0]
    approver("POST", f"/approval-tasks/{step['id']}/actions/approve", {})
    rfq = buyer(
        "POST",
        "/rfqs",
        {
            "purchase_request_id": request["id"],
            "respond_by": days(10),
            "suppliers": [{"supplier_id": each} for each in supplier_ids],
        },
    )
    rfq = buyer("POST", f"/rfqs/{rfq['id']}/actions/send", {"version": rfq["version"]})
    for supplier, currency, prices in (
        (supplier_ids[0], "EGP", ["118.5", "240", "900"]),
        (supplier_ids[1], "USD", ["2.1", "4.6"]),
    ):
        quoted = [
            {"rfq_line_id": line["id"], "unit_price": amount}
            for line, amount in zip(rfq["lines"], prices, strict=False)
        ]
        buyer(
            "POST",
            "/supplier-quotations",
            {
                "rfq_id": rfq["id"],
                "supplier_id": supplier,
                "received_on": TODAY.isoformat(),
                "valid_until": days(20),
                "currency_code": currency,
                "lead_time_days": 14,
                "lines": quoted,
            },
        )


def run(api, as_user):
    for module in ("inventory", "procurement"):
        api("PUT", f"/feature-flags/module.{module}", {"enabled": True})
    roles = {each["code"]: each["id"] for each in api("GET", "/roles?limit=100")["items"]}
    buyer_id = user_id(api, BUYER)
    for role in ("warehouse_manager", "procurement_manager"):
        api("POST", "/role-assignments", {"user_id": buyer_id, "role_id": roles[role]})
    approvals(api)
    buyer = as_user(BUYER)
    purchasing(buyer, as_user(APPROVER), suppliers(buyer))
