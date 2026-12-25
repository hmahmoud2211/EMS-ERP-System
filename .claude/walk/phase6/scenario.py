"""What a walk through Phase 6 needs beyond the seed, made through the API by gate_server.py.

Turns the modules on, which are off until the phase is signed off, and gives the synthetic sales
engineer the warehouse manager's and the procurement manager's roles, so that one account sees and
changes both. The seed has the purchases (P6-13); this adds what it leaves out: an evaluation, a
bank account that waits, a price, and a draft. All of it is synthetic."""

from datetime import date, timedelta

BUYER = "sales.engineer"
SUPPLIER = "Synthetic Nile Controls"
TODAY = date.today()


def user_id(api, who):
    users = api("GET", "/users?limit=100")["items"]
    return next(each["id"] for each in users if each["email"].startswith(f"{who}@"))


def about_a_supplier(buyer):
    supplier = next(
        each for each in buyer("GET", "/suppliers")["items"] if each["name_en"] == SUPPLIER
    )["id"]
    scores = {"quality": 5, "delivery": 4, "price": 3, "service": 4}
    buyer(
        "POST", f"/suppliers/{supplier}/evaluations", {"evaluated_on": TODAY.isoformat(), **scores}
    )
    account = {"bank_name": "Synthetic Bank", "holder_name": SUPPLIER, "currency_code": "EGP"}
    number = {"number_type": "local", "number": "000SYNTHETIC0001"}
    buyer("POST", "/supplier-bank-accounts", {**account, **number, "supplier_id": supplier})
    product = buyer("GET", "/products")["items"][0]["id"]
    price = {"product_id": product, "unit_price": "118.5", "currency_code": "EGP"}
    buyer(
        "POST",
        "/supplier-prices",
        {**price, "supplier_id": supplier, "valid_from": TODAY.isoformat()},
    )
    return product


def a_draft(buyer, product):
    department = buyer("GET", "/departments")["items"][0]["id"]
    asked = {
        "title": "Synthetic spare parts",
        "department_id": department,
        "currency_code": "EGP",
        "needed_by": (TODAY + timedelta(days=30)).isoformat(),
        "lines": [{"product_id": product, "quantity": "4", "estimated_unit_price": "120"}],
    }
    buyer("POST", "/purchase-requests", asked)


def run(api, as_user):
    for module in ("inventory", "procurement"):
        api("PUT", f"/feature-flags/module.{module}", {"enabled": True})
    roles = {each["code"]: each["id"] for each in api("GET", "/roles?limit=100")["items"]}
    buyer_id = user_id(api, BUYER)
    for role in ("warehouse_manager", "procurement_manager"):
        api("POST", "/role-assignments", {"user_id": buyer_id, "role_id": roles[role]})
    buyer = as_user(BUYER)
    a_draft(buyer, about_a_supplier(buyer))
