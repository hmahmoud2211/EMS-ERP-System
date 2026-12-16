"""Races, with real commits on separate connections (D-100, D-101).

These tests commit for real, so they delete what they create. The audit trail stays: it is
append-only.
"""

import asyncio
import uuid
from collections.abc import AsyncIterator, Coroutine
from dataclasses import dataclass
from datetime import date
from typing import Any

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.core.exceptions import AppError
from app.core.permissions import AccessContext, Grant
from app.core.security import Principal
from app.modules.employees.models import (
    BankAccount,
    EmergencyContact,
    Employee,
    EmploymentContract,
)
from app.modules.employees.permissions import (
    BANK_ACCOUNTS_MANAGE,
    CONTRACTS_MANAGE,
    PERSONAL_DETAILS_MANAGE,
    UPDATE,
)
from app.modules.employees.schemas.bank_accounts import BankAccountCreate
from app.modules.employees.schemas.contracts import ContractCreate
from app.modules.employees.schemas.personal import EmergencyContactCreate, PersonalDetailsUpdate
from app.modules.employees.services.bank_accounts import BankAccountService
from app.modules.employees.services.contracts import ContractService
from app.modules.employees.services.emergency_contacts import EmergencyContactService
from app.modules.employees.services.employment import EmploymentService
from app.modules.employees.services.personal import PersonalDetailsService
from app.modules.employees.tests.profiles import (
    BANK_ACCOUNT,
    CONTACT,
    ProfileFactories,
    ProfileRecords,
)
from app.modules.users.interface import User
from app.shared.services.encryption import secret_box_for
from app.shared.services.scope import DataScope
from tests.support.locks import until_someone_waits
from tests.support.purge import purge


@dataclass(frozen=True)
class Race:
    sessions: async_sessionmaker[AsyncSession]
    records: ProfileRecords
    user_id: uuid.UUID

    def access(self, permission: str) -> AccessContext:
        grant = Grant(permission, DataScope.ORGANIZATION)
        return AccessContext(Principal(self.user_id), self.records.organization_id, grant)

    async def contracts(self) -> list[EmploymentContract]:
        statement = select(EmploymentContract).where(
            EmploymentContract.organization_id == self.records.organization_id
        )
        async with self.sessions() as session:
            return list((await session.execute(statement)).scalars())


@pytest.fixture
async def race(db_engine: AsyncEngine) -> AsyncIterator[Race]:
    """The records of `ProfileRecords`, and an account that acts on them, committed."""
    sessions = async_sessionmaker(db_engine, expire_on_commit=False, autoflush=False)
    user_id = uuid.uuid7()
    async with sessions() as setup:
        records = await ProfileFactories().organization_with_profiles(setup)
        setup.add(User(id=user_id, email=f"{user_id}@example.test", display_name="Synthetic"))
        await setup.commit()
    try:
        yield Race(sessions, records, user_id)
    finally:
        await purge(sessions, records.organization_id, [user_id])


async def _outcomes(*attempts: Coroutine[Any, Any, None]) -> list[str]:
    """Each attempt's error code, or `done`, sorted."""
    results = await asyncio.gather(*attempts, return_exceptions=True)
    unexpected = [
        r for r in results if isinstance(r, BaseException) and not isinstance(r, AppError)
    ]
    assert not unexpected, unexpected
    return sorted(str(r.code) if isinstance(r, AppError) else "done" for r in results)


async def _add_contract(race: Race, employee_id: uuid.UUID, starts_on: date) -> None:
    async with race.sessions() as session:
        payload = ContractCreate(
            employment_type_id=race.records.employment_type_id, starts_on=starts_on
        )
        service = ContractService(session, race.access(CONTRACTS_MANAGE))
        await service.create(employee_id, payload)


async def test_two_contracts_at_once_never_overlap(race: Race) -> None:
    employee_id = race.records.employee_id
    starts = (date(2026, 1, 1), date(2026, 2, 1), date(2026, 3, 1))
    attempts = (_add_contract(race, employee_id, day) for day in starts)
    overlap = "employees.contract_overlap"
    assert await _outcomes(*attempts) == ["done", overlap, overlap]
    assert sum(c.employee_id == employee_id for c in await race.contracts()) == 1


async def _end_employment(race: Race, employee_id: uuid.UUID, left_on: date) -> None:
    async with race.sessions() as session:
        service = EmploymentService(session, race.access(UPDATE))
        await service.end_employment(employee_id, 1, left_on)


async def test_the_end_of_an_employment_waits_for_a_contract_being_added(race: Race) -> None:
    """Otherwise it would end the contracts it sees, and miss the one that is saved next."""
    employee_id, left_on = race.records.employee_id, date(2026, 6, 30)
    async with race.sessions() as adding:
        service = ContractService(adding, race.access(CONTRACTS_MANAGE))
        employee = await service.repository.lock(employee_id)
        assert employee is not None
        terms = {"employment_type_id": race.records.employment_type_id}
        await service.add(employee, terms | {"starts_on": date(2026, 1, 1)})
        await adding.flush()
        ending = asyncio.create_task(_end_employment(race, employee_id, left_on))
        await until_someone_waits(adding)
        await adding.commit()
    await ending
    (contract,) = [c for c in await race.contracts() if c.employee_id == employee_id]
    assert contract.ended_on == left_on


async def test_no_contract_slips_past_the_end_of_the_employment(race: Race) -> None:
    """Whichever comes first, nobody who has left has a contract in force."""
    employee_id, left_on = race.records.employee_id, date(2026, 6, 30)
    end = _end_employment(race, employee_id, left_on)
    outcomes = await _outcomes(end, _add_contract(race, employee_id, date(2026, 1, 1)))
    async with race.sessions() as session:
        assert (await session.get_one(Employee, employee_id)).left_on == left_on
    contracts = [c for c in await race.contracts() if c.employee_id == employee_id]
    assert [c.ended_on for c in contracts] in ([], [left_on])
    expected = ["done", "done"] if contracts else ["done", "employees.contract_outlasts_employment"]
    assert outcomes == expected


async def test_the_details_are_recorded_once(race: Race, settings: Settings) -> None:
    async def record(phone: str) -> None:
        async with race.sessions() as session:
            access = race.access(PERSONAL_DETAILS_MANAGE)
            service = PersonalDetailsService(session, access, secret_box_for(settings))
            payload = PersonalDetailsUpdate(version=0, personal_phone=phone)
            await service.update(race.records.employee_id, payload)

    attempts = (record(f"+20 100 000 001{number}") for number in range(3))
    assert await _outcomes(*attempts) == ["done", "version_conflict", "version_conflict"]


async def test_the_limit_of_contacts_holds(race: Race) -> None:
    async def add() -> None:
        async with race.sessions() as session:
            service = EmergencyContactService(session, race.access(PERSONAL_DETAILS_MANAGE))
            await service.create(race.records.employee_id, EmergencyContactCreate(**CONTACT))

    for _ in range(3):
        await add()
    assert (await _outcomes(*(add() for _ in range(4)))).count("done") == 2
    async with race.sessions() as session:
        of_employee = EmergencyContact.employee_id == race.records.employee_id
        kept = await session.execute(select(EmergencyContact.id).where(of_employee))
        assert len(kept.scalars().all()) == 5


async def test_one_account_is_primary_whatever_happens_at_once(
    race: Race, settings: Settings
) -> None:
    employee_id, box = race.records.employee_id, secret_box_for(settings)

    def service(session: AsyncSession) -> BankAccountService:
        return BankAccountService(session, race.access(BANK_ACCOUNTS_MANAGE), box)

    async def add() -> None:
        async with race.sessions() as session:
            await service(session).create(employee_id, BankAccountCreate(**BANK_ACCOUNT))

    async def make_primary(account_id: uuid.UUID) -> None:
        async with race.sessions() as session:
            await service(session).make_primary(employee_id, account_id, 1)

    async def remove(account_id: uuid.UUID) -> None:
        async with race.sessions() as session:
            await service(session).delete(employee_id, account_id)

    async def accounts() -> list[BankAccount]:
        async with race.sessions() as session:
            return await service(session).of(employee_id)

    assert await _outcomes(*(add() for _ in range(3))) == ["done"] * 3
    first, *others = await accounts()
    assert [first.is_primary, *(other.is_primary for other in others)] == [True, False, False]

    assert await _outcomes(*(make_primary(other.id) for other in others)) == ["done", "done"]
    second, *others = await accounts()
    assert second.id != first.id
    assert [other.is_primary for other in others] == [False, False]

    # Whichever is removed first, the one that stays is primary.
    refused = "employees.primary_bank_account"
    outcomes = await _outcomes(*(remove(each.id) for each in (second, *others)))
    assert outcomes in (["done", "done", refused], ["done", "done", "done"])
    assert all(each.is_primary for each in await accounts())
