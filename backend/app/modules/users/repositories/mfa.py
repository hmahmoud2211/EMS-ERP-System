"""Queries for second factors and recovery codes. Repositories never commit (Rule §11)."""

import uuid
from datetime import datetime

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.enums import MfaFactorType
from app.modules.users.models import MfaFactor, MfaRecoveryCode


class MfaRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def totp(self, user_id: uuid.UUID, *, for_update: bool = False) -> MfaFactor | None:
        statement = select(MfaFactor).where(
            MfaFactor.user_id == user_id, MfaFactor.factor_type == MfaFactorType.TOTP
        )
        if for_update:
            statement = statement.with_for_update()
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def replace_totp(self, factor: MfaFactor) -> None:
        await self.session.execute(
            delete(MfaFactor).where(
                MfaFactor.user_id == factor.user_id, MfaFactor.factor_type == factor.factor_type
            )
        )
        self.session.add(factor)
        await self.session.flush()

    async def remove_all(self, user_id: uuid.UUID) -> None:
        await self.session.execute(delete(MfaFactor).where(MfaFactor.user_id == user_id))
        await self.session.execute(
            delete(MfaRecoveryCode).where(MfaRecoveryCode.user_id == user_id)
        )

    async def replace_recovery_codes(self, user_id: uuid.UUID, hashes: list[bytes]) -> None:
        await self.session.execute(
            delete(MfaRecoveryCode).where(MfaRecoveryCode.user_id == user_id)
        )
        self.session.add_all(MfaRecoveryCode(user_id=user_id, code_hash=h) for h in hashes)
        await self.session.flush()

    async def use_recovery_code(self, user_id: uuid.UUID, code_hash: bytes, at: datetime) -> bool:
        """Marks the code used, if it is the user's and unused. Atomic, so it works only once."""
        statement = (
            update(MfaRecoveryCode)
            .where(
                MfaRecoveryCode.user_id == user_id,
                MfaRecoveryCode.code_hash == code_hash,
                MfaRecoveryCode.used_at.is_(None),
            )
            .values(used_at=at)
            .returning(MfaRecoveryCode.id)
        )
        return (await self.session.execute(statement)).first() is not None

    async def recovery_codes_left(self, user_id: uuid.UUID) -> int:
        statement = select(func.count()).where(
            MfaRecoveryCode.user_id == user_id, MfaRecoveryCode.used_at.is_(None)
        )
        return int((await self.session.execute(statement)).scalar_one())
