"""`seed`: the synthetic demo organization, for development and demos (Rule §24, D-075).

It refuses to run in production and needs a super admin, whose authority it acts with, so every
record goes through its module's rules. Each record is looked up by its code (accounts by email,
those without a code by name) first, so a second run adds only what is missing. The accounts share
one password, from `EMS_SEED_PASSWORD` or a prompt; it is never printed.
"""

from app.cli.inputs import CliError, Inputs
from app.cli.runtime import Operator, Runtime
from app.cli.seed.approvals import seed_approvals
from app.cli.seed.attendance import seed_attendance
from app.cli.seed.background import seed_background
from app.cli.seed.calendar import seed_calendar
from app.cli.seed.communication import seed_communication
from app.cli.seed.contracts import seed_contracts
from app.cli.seed.crm import seed_crm
from app.cli.seed.data import ORGANIZATION, PEOPLE
from app.cli.seed.employee_services import seed_employee_services
from app.cli.seed.finance import seed_finance
from app.cli.seed.inventory import seed_inventory
from app.cli.seed.leave import seed_leave
from app.cli.seed.people import email_of, seed_people
from app.cli.seed.procurement import seed_procurement
from app.cli.seed.profiles import seed_profiles
from app.cli.seed.projects import seed_projects
from app.cli.seed.sales import seed_sales
from app.cli.seed.seeding import Seeding
from app.cli.seed.stock import seed_stock
from app.cli.seed.structure import seed_structure
from app.cli.seed.tenders import seed_tenders
from app.cli.seed.timesheets import seed_timesheets
from app.core.config import Environment
from app.modules.access.services.provisioning import system_role_holders


async def seed(runtime: Runtime, inputs: Inputs) -> str:
    if runtime.settings.app_environment is Environment.PRODUCTION:
        msg = "The synthetic seed never runs in production."
        raise CliError(msg)
    holders = await system_role_holders(runtime.session)
    if not holders:
        msg = "Run bootstrap-admin first: the seed acts with a super admin's authority."
        raise CliError(msg)
    seeding = Seeding(runtime, inputs, Operator(min(holders)))
    await seed_structure(seeding)
    await seed_calendar(seeding)
    await seed_finance(seeding)
    await seed_people(seeding)
    await seed_profiles(seeding)
    await seed_background(seeding)
    await seed_attendance(seeding)
    await seed_leave(seeding)
    await seed_timesheets(seeding)
    await seed_approvals(seeding)
    await seed_employee_services(seeding)
    await seed_communication(seeding)
    await seed_crm(seeding)
    await seed_sales(seeding)
    await seed_tenders(seeding)
    await seed_contracts(seeding)
    await seed_projects(seeding)
    await seed_inventory(seeding)
    await seed_stock(seeding)
    await seed_procurement(seeding)
    return _summary(seeding)


def _summary(seeding: Seeding) -> str:
    code = ORGANIZATION["code"]
    if seeding.created:
        made = ", ".join(f"{kind} {count}" for kind, count in seeding.created.items())
        lines = [f"Synthetic organization {code}. Created: {made}."]
    else:
        lines = [f"Synthetic organization {code} is complete. Nothing changed."]
    lines.append("Synthetic accounts (password from EMS_SEED_PASSWORD or the prompt):")
    for person in PEOPLE:
        roles = ", ".join(role.template for role in person.roles) or "employee"
        lines.append(f"  {email_of(person)}  ({roles})")
    return "\n".join(lines)
