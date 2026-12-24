"""What a walk through Phase 6 needs beyond the seed, made through the API by gate_server.py.

Turns the module on, which is off until the phase is signed off, and gives the synthetic sales
engineer the warehouse manager's role, so that one account sees and changes the catalogue."""


def run(api, as_user):
    api("PUT", "/feature-flags/module.inventory", {"enabled": True})
    roles = api("GET", "/roles?limit=100")["items"]
    role = next(each["id"] for each in roles if each["code"] == "warehouse_manager")
    users = api("GET", "/users?limit=100")["items"]
    user = next(each["id"] for each in users if each["email"].startswith("sales.engineer@"))
    api("POST", "/role-assignments", {"user_id": user, "role_id": role})
    products = as_user("sales.engineer")("GET", "/products")["items"]
    print("products", len(products), flush=True)
