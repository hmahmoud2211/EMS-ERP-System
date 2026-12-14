"""Lookups of the shared reference data (DATABASE_SCHEMA §2). Repositories never commit."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.models.reference import Currency


async def get_currency(session: AsyncSession, code: str) -> Currency | None:
    return await session.get(Currency, code)
