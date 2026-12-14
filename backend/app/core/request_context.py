"""Per-request context for logging, error responses, and services, without passing it around."""

from contextvars import ContextVar

request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)
locale_var: ContextVar[str] = ContextVar("locale", default="en")
# Set by authentication and by the active organization header (`get_active_organization_id`).
user_id_var: ContextVar[str | None] = ContextVar("user_id", default=None)
organization_id_var: ContextVar[str | None] = ContextVar("organization_id", default=None)
# The client as the server sees it, for the audit trail (SECURITY §13). Behind a proxy, the server
# must run with trusted proxy headers.
client_ip_var: ContextVar[str | None] = ContextVar("client_ip", default=None)
user_agent_var: ContextVar[str | None] = ContextVar("user_agent", default=None)
