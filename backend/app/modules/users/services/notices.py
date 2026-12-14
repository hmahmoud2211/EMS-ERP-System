"""Emails that tell users about changes to their account (SECURITY §3.5 to §3.7)."""

from app.core.request_context import locale_var
from app.modules.users.models import User
from app.shared.services.email import Email, compose


def recipient_locale(user: User) -> str:
    """The user's language, or the request's when they have not chosen one."""
    return user.preferred_locale or locale_var.get()


def account_email(template: str, user: User, **params: object) -> Email:
    return compose(
        f"users.{template}",
        recipient_locale(user),
        user.email,
        {"name": user.display_name, **params},
    )


def password_changed_email(user: User) -> Email:
    """Sent after every password change or reset, so the owner notices one they didn't make."""
    return account_email("password_changed", user)


def recovery_code_used_email(user: User, left: int) -> Email:
    return account_email("recovery_code_used", user, left=left)
