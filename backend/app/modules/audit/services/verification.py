"""Checking the audit trail's hash chains, on demand and every night (SECURITY §13, D-024, D-098).

A break is a critical security event. It is also logged as soon as it is found: some tampering, such
as a chain's head moved back, leaves a chain that takes no further event, the alarm's own included.
"""

import logging
import uuid
from datetime import timedelta
from typing import Final

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.models.audit import DEPLOYMENT_CHAIN, SecurityEventType
from app.shared.services.audit import record_security_event
from app.shared.services.audit.chain import ChainCheck, chain_ids, verify_chain
from app.shared.services.jobs import JobContext, ScheduledJob

logger = logging.getLogger("ems.security")


def organization_of(chain_id: uuid.UUID) -> uuid.UUID | None:
    return None if chain_id == DEPLOYMENT_CHAIN else chain_id


async def check_chain(session: AsyncSession, chain_id: uuid.UUID) -> ChainCheck:
    """Recomputes a chain. If it is broken, the caller commits the security event."""
    check = await verify_chain(session, chain_id)
    if not check.intact:
        details = {"chain_id": chain_id, "broken_at": check.broken_at}
        logger.critical("audit chain broken", extra={name: str(v) for name, v in details.items()})
        record_security_event(
            session,
            SecurityEventType.HASH_CHAIN_BREAK,
            user_id=None,
            organization_id=organization_of(chain_id),
            details=details,
        )
    return check


async def verify_chains(context: JobContext) -> int:
    """Checks every chain, each in a transaction of its own; returns how many."""
    async with context.sessions() as session:
        chains = await chain_ids(session)
    for chain_id in chains:
        try:
            async with context.sessions() as session:
                await check_chain(session, chain_id)
                await session.commit()
        except SQLAlchemyError:  # The other chains are still checked.
            logger.exception("audit chain not checked", extra={"chain_id": str(chain_id)})
    return len(chains)


VERIFICATION_JOB: Final = ScheduledJob("audit.verify_chains", timedelta(hours=24), verify_chains)
