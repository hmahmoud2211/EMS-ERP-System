"""The synthetic organization's books, through the `finance` services (D-095)."""

from datetime import UTC, datetime
from functools import partial

from sqlalchemy import select

from app.cli.seed.finance_data import CHART, JOURNALS, Group
from app.cli.seed.seeding import Seeding
from app.modules.finance.models import Account, FiscalYear, Journal
from app.modules.finance.permissions import ACCOUNTS_MANAGE, FISCAL_YEARS_MANAGE
from app.modules.finance.schemas.accounts import AccountCreate, AccountRoleUpdate
from app.modules.finance.schemas.journals import FiscalYearCreate, JournalCreate
from app.modules.finance.services.account_roles import AccountRoleService
from app.modules.finance.services.accounts import AccountService
from app.modules.finance.services.fiscal_years import FiscalYearService
from app.modules.finance.services.journals import JournalService


async def seed_finance(seeding: Seeding) -> None:
    for group in CHART:
        await _accounts(seeding, group)
    await _account_roles(seeding)
    journals = JournalService(seeding.session, seeding.access(ACCOUNTS_MANAGE))
    for code, name_en, name_ar, journal_type in JOURNALS:
        journal = JournalCreate(
            code=code, name_en=name_en, name_ar=name_ar, journal_type=journal_type
        )
        await seeding.ensure("journals", code, Journal, partial(journals.create, journal))
    await _fiscal_year(seeding)


async def _accounts(seeding: Seeding, group: Group) -> None:
    accounts = AccountService(seeding.session, seeding.access(ACCOUNTS_MANAGE))
    top = AccountCreate(
        code=group.code,
        name_en=group.name_en,
        name_ar=group.name_ar,
        account_type=group.account_type,
        is_postable=False,
    )
    above = await seeding.ensure("accounts", group.code, Account, partial(accounts.create, top))
    for each in group.accounts:
        account = AccountCreate(
            code=each.code,
            name_en=each.name_en,
            name_ar=each.name_ar,
            account_type=group.account_type,
            subtype=each.subtype,
            parent_id=above,
        )
        await seeding.ensure("accounts", each.code, Account, partial(accounts.create, account))


async def _account_roles(seeding: Seeding) -> None:
    """Only the roles without an account: one that somebody chose is theirs."""
    service = AccountRoleService(seeding.session, seeding.access(ACCOUNTS_MANAGE))
    unmapped = {each.role for each in await service.list() if each.account is None}
    for account in (each for group in CHART for each in group.accounts):
        if account.role in unmapped and account.role is not None:
            chosen = AccountRoleUpdate(account_id=seeding.ids[account.code])
            await service.replace(account.role, chosen)
            seeding.created["account roles"] += 1


async def _fiscal_year(seeding: Seeding) -> None:
    """This year, only while there is none at all."""
    statement = (
        select(FiscalYear.id).where(FiscalYear.organization_id == seeding.organization_id).limit(1)
    )
    if (await seeding.session.execute(statement)).scalar_one_or_none() is not None:
        return
    service = FiscalYearService(seeding.session, seeding.access(FISCAL_YEARS_MANAGE))
    await service.create(FiscalYearCreate(start_year=datetime.now(UTC).year))
    seeding.created["fiscal years"] += 1
