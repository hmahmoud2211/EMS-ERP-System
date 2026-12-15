"""Registers the `auth` module with the kernel (ARCHITECTURE §6.3).

It provides the authenticator that every protected route uses, and the session revoker that
`users` calls when an account is suspended or its password changes.
"""

from app.modules.auth.routers import ROUTERS
from app.modules.auth.services.identifiers import FLAGS
from app.modules.auth.services.sessions import (
    authenticate,
    revoke_user_sessions,
    verify_access_token,
)
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    for router in ROUTERS:
        registry.add_router(router)
    registry.add_feature_flags("auth", *FLAGS)
    registry.set_authenticator(authenticate)
    registry.set_token_verifier(verify_access_token)
    registry.set_session_revoker(revoke_user_sessions)
