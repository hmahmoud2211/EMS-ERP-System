"""The access rule of every `auth` route (API_CONVENTIONS §17)."""

from fastapi.routing import APIRoute

from app.api.v1.router import access_rules
from app.core.permissions import public_access, require_authenticated
from app.modules.auth.routers import ROUTERS

PUBLIC = {
    "auth_create_session",
    "auth_refresh_token",
    "auth_request_password_reset",
    "auth_confirm_password_reset",
    "auth_confirm_email_verification",
    "auth_verify_mfa",
}


def test_sign_in_refresh_and_email_links_are_public_and_the_rest_need_a_signed_in_user() -> None:
    routes = [route for router in ROUTERS for route in router.routes]
    assert all(isinstance(route, APIRoute) for route in routes)
    rules = {route.name: access_rules(route) for route in routes if isinstance(route, APIRoute)}
    assert set(rules) == PUBLIC | {
        "auth_end_current_session",
        "auth_list_sessions",
        "auth_end_session",
        "auth_request_email_verification",
        "auth_confirm_identity",
        "auth_end_other_sessions",
    }
    for name, rule in rules.items():
        assert rule == [public_access if name in PUBLIC else require_authenticated]
