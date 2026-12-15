"""The organization's security policy: password rules, lockout, and required MFA (D-074).

Until the organization saves its own, SECURITY's defaults apply. A policy can be weaker than the
defaults only within the hard limits (`account_policy`), and members of several organizations follow
the strictest one. Changing it needs step-up, like other security settings (PERMISSIONS §9).
"""

from dataclasses import asdict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.modules.settings.models import PasswordPolicy
from app.modules.settings.schemas.policy import PasswordPolicyRead, PasswordPolicyUpdate
from app.modules.settings.services.policies import policy_of
from app.shared.services.records import organization_wide_scope


class PasswordPolicyService:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.scope = organization_wide_scope(access)

    async def get(self) -> PasswordPolicyRead:
        record = await self._record(for_update=False)
        values = asdict(policy_of(record))
        return PasswordPolicyRead(**values, customized=record is not None)

    async def replace(self, payload: PasswordPolicyUpdate) -> PasswordPolicyRead:
        record = await self._record(for_update=True)
        if record is None:
            record = PasswordPolicy(organization_id=self.scope.organization_id)
            self.session.add(record)
        for name, value in payload.model_dump().items():
            setattr(record, name, value)
        await self.session.commit()
        return await self.get()

    async def _record(self, *, for_update: bool) -> PasswordPolicy | None:
        statement = select(PasswordPolicy).where(
            PasswordPolicy.organization_id == self.scope.organization_id
        )
        if for_update:
            statement = statement.with_for_update()
        return (await self.session.execute(statement)).scalar_one_or_none()
