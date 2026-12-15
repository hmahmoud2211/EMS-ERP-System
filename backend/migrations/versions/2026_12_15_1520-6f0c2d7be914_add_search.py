"""Add global search: normalized search texts with trigram indexes (P2-08, D-094).

`normalize_search` is what every search compares with, on both sides, so it is never changed in
place: a new version needs its generated columns and indexes built again.

Revision ID: 6f0c2d7be914
Revises: 21ca0019b658
Create Date: 2026-12-15 15:20:11.604318+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "6f0c2d7be914"
down_revision: str | Sequence[str] | None = "21ca0019b658"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# One letter for another: the forms of alef, yaa, taa marbuta, and hamza on a carrier; the Persian
# yaa and kaf; and the Arabic and Persian digits.
_LETTERS = {
    "آ": "ا",
    "أ": "ا",
    "إ": "ا",
    "ٱ": "ا",
    "ى": "ي",
    "ی": "ي",
    "ئ": "ي",
    "ؤ": "و",
    "ة": "ه",
    "ک": "ك",
    **{chr(0x0660 + digit): str(digit) for digit in range(10)},
    **{chr(0x06F0 + digit): str(digit) for digit in range(10)},
}
# Left out: tatweel, the short vowels and other marks, and invisible direction marks.
_DROPPED = "ـ" + "".join(map(chr, range(0x064B, 0x0660))) + "ٰ؜‎‏"

# Each table, with the columns its records are found by.
_SEARCHED = {
    "employees": ("full_name_en", "full_name_ar", "work_email"),
    "documents": ("number", "title"),
    "generic_requests": ("number",),
    "calendar_events": ("title", "location"),
}


def _literal(text: str) -> str:
    return "U&'" + "".join(f"\\{ord(character):04x}" for character in text) + "'"


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    # `translate` drops the characters of its first list that have no counterpart in the second.
    op.execute(
        f"""
        CREATE FUNCTION normalize_search(value text) RETURNS text
        LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE
        RETURN translate(
            lower(normalize(value, NFKC)),
            {_literal("".join(_LETTERS) + _DROPPED)},
            {_literal("".join(_LETTERS.values()))}
        )
        """
    )
    for table, columns in _SEARCHED.items():
        texts = " || ' ' || ".join(f"coalesce({column}, '')" for column in columns)
        computed = sa.Computed(f"normalize_search({texts})", persisted=True)
        op.add_column(table, sa.Column("search_text", sa.Text(), computed, nullable=False))
        op.create_index(
            op.f(f"ix_{table}_search_text"),
            table,
            ["search_text"],
            postgresql_using="gin",
            postgresql_ops={"search_text": "gin_trgm_ops"},
        )


def downgrade() -> None:
    """The extension stays: something else in the database may use it by then."""
    for table in reversed(_SEARCHED):
        op.drop_index(op.f(f"ix_{table}_search_text"), table_name=table)
        op.drop_column(table, "search_text")
    op.execute("DROP FUNCTION normalize_search(text)")
