"""List-endpoint specification for user accounts (API_CONVENTIONS §6)."""

from app.modules.users.enums import UserStatus, UserType
from app.modules.users.models import User
from app.shared.services.query import FieldType, FilterField, QuerySpec, SortField

USER_SPEC = QuerySpec(
    tiebreaker=User.id,
    default_sort=("display_name",),
    filters=(
        FilterField("status", User.status, FieldType.CHOICE, choices=tuple(UserStatus)),
        FilterField("user_type", User.user_type, FieldType.CHOICE, choices=tuple(UserType)),
        FilterField("must_change_password", User.must_change_password, FieldType.BOOLEAN),
        FilterField("last_login_at", User.last_login_at, FieldType.DATETIME, nullable=True),
    ),
    sorts=(
        SortField("display_name", User.display_name, FieldType.STRING),
        SortField("email", User.email, FieldType.STRING),
        SortField("last_login_at", User.last_login_at, FieldType.DATETIME, nullable=True),
        SortField("created_at", User.created_at, FieldType.DATETIME),
    ),
    search_columns=(User.display_name, User.email),
    allow_total=True,
)
