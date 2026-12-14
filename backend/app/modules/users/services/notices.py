"""Emails that tell users about changes to their account (SECURITY §3.5, §3.6)."""

from app.core.request_context import locale_var
from app.modules.users.models import User
from app.shared.services.email import Email, compose


def recipient_locale(user: User) -> str:
    """The user's language, or the request's when they have not chosen one."""
    return user.preferred_locale or locale_var.get()


def password_changed_email(user: User) -> Email:
    """Sent after every password change or reset, so the owner notices one they didn't make."""
    return compose(
        "users.password_changed",
        recipient_locale(user),
        user.email,
        {"name": user.display_name},
    )
