"""`seed`: the synthetic demo organization, complete after one run, unchanged by the next."""

import uuid
from collections import Counter
from collections.abc import Sequence
from datetime import UTC, date, datetime
from typing import Any

import pytest
from pydantic import SecretStr
from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.cli.bootstrap_admin import bootstrap_admin
from app.cli.inputs import CliError, Inputs
from app.cli.runtime import Runtime
from app.cli.seed import seed
from app.cli.seed.data import EMAIL_DOMAIN, PEOPLE
from app.cli.seed.people import email_of
from app.core.config import Environment
from app.core.permissions import Member
from app.core.security import Principal
from app.modules.access.models import Role, RoleAssignment
from app.modules.access.services.effective import effective_access
from app.modules.approvals.enums import TaskStatus
from app.modules.approvals.interface import GENERIC_REQUEST, available_types
from app.modules.approvals.models import (
    FormDefinition,
    RequestType,
    WorkflowDefinition,
    WorkflowInstance,
    WorkflowTask,
)
from app.modules.attendance.enums import WorkMode
from app.modules.attendance.models import (
    CORRECTION,
    OVERTIME,
    ScheduleAssignment,
    Shift,
    WorkSchedule,
)
from app.modules.attendance.services.days import work_days
from app.modules.calendar.interface import work_schedule
from app.modules.calendar.models import WorkCalendar
from app.modules.communication.models import Announcement
from app.modules.contracts.enums import ContractStatus, VariationStatus
from app.modules.contracts.models import (
    CONTRACT,
    VARIATION,
    Contract,
    ContractGuarantee,
    ContractMilestone,
    ContractVariation,
)
from app.modules.crm.enums import ActivityStatus, StageOutcome
from app.modules.crm.models import (
    CrmActivity,
    Customer,
    CustomerContact,
    CustomerSegment,
    Lead,
    Opportunity,
)
from app.modules.employee_services.models import EmployeeService
from app.modules.employees.models import (
    BankAccount,
    Certification,
    EmergencyContact,
    Employee,
    EmployeeSkill,
    EmploymentContract,
    EmploymentType,
    Experience,
    PersonalDetails,
    Qualification,
    Skill,
)
from app.modules.employees.services.sealed import ACCOUNT_NUMBER, NATIONAL_ID
from app.modules.finance.enums import AccountRole
from app.modules.finance.models import Account, AccountRoleMapping, FiscalYear, Journal
from app.modules.inventory.enums import ProductKind, Tracking
from app.modules.inventory.models import (
    InventoryCount,
    InventoryCountLine,
    Manufacturer,
    Product,
    ProductCategory,
    ProductSpecification,
    ReorderRule,
    StockAdjustment,
    StockOperation,
    StockReservation,
    StorageLocation,
    Warehouse,
)
from app.modules.inventory.tests.stocked import assert_reconciled
from app.modules.leave.models import LEAVE_REQUEST, LeavePolicy, LeavePolicyStep, LeaveType
from app.modules.organizations.models import (
    Branch,
    BusinessLocation,
    CostCenter,
    Department,
    JobPosition,
    Organization,
    Team,
)
from app.modules.procurement.models import (
    PURCHASE_ORDER,
    PURCHASE_REQUEST,
    GoodsReceipt,
    PurchaseOrder,
    PurchaseRequest,
    PurchaseReturn,
    QualityInspection,
    Rfq,
    Supplier,
    SupplierContact,
    SupplierInvoice,
    SupplierQuotation,
)
from app.modules.projects.enums import ProjectStatus
from app.modules.projects.models import Project, ProjectMember, ProjectMilestone, ProjectTask
from app.modules.sales.enums import RevisionStatus
from app.modules.sales.models import (
    QUOTATION,
    Quotation,
    QuotationLine,
    QuotationRevision,
    QuotationSection,
)
from app.modules.tenders.enums import DeadlineKind, TenderKind, TenderStatus
from app.modules.tenders.models import Tender, TenderDeadline
from app.modules.timesheets.models import TIMESHEET, ActivityCode
from app.modules.users.models import User
from app.modules.users.services.passwords import passwords_for
from app.shared.models.outbox import OutboxEvent
from app.shared.schemas.period import Period
from app.shared.services.encryption import secret_box_for
from app.shared.services.scope import DataScope, OrgScope
from tests.cli.conftest import ADMIN, ORGANIZATION, given

SEED_PASSWORD = "pewter-orchard-73-kite"
EXPECTED = {
    Organization: 1,
    Branch: 2,
    Department: 9,
    Team: 2,
    JobPosition: 13,
    BusinessLocation: 1,
    Employee: 14,
    EmploymentType: 3,
    EmploymentContract: 14,
    PersonalDetails: 14,
    EmergencyContact: 14,
    Skill: 5,
    EmployeeSkill: 7,
    Qualification: 4,
    Certification: 2,
    Experience: 3,
    WorkCalendar: 1,
    Shift: 3,
    WorkSchedule: 2,
    ScheduleAssignment: 2,
    LeaveType: 4,
    LeavePolicy: 4,
    LeavePolicyStep: 3,
    ActivityCode: 5,
    FormDefinition: 3,
    WorkflowDefinition: 12,
    RequestType: 12,
    EmployeeService: 3,
    Announcement: 1,
    CustomerSegment: 3,
    Customer: 4,
    CustomerContact: 4,
    Lead: 3,
    Opportunity: 7,
    CrmActivity: 5,
    Quotation: 3,
    QuotationRevision: 3,
    QuotationSection: 4,
    QuotationLine: 10,
    Tender: 3,
    TenderDeadline: 6,
    Contract: 1,
    ContractMilestone: 2,
    ContractGuarantee: 1,
    ContractVariation: 1,
    Project: 2,
    ProjectMember: 2,
    ProjectTask: 3,
    ProjectMilestone: 1,
    Manufacturer: 2,
    Product: 9,
    Warehouse: 2,
    StorageLocation: 5,
    StockOperation: 5,
    StockReservation: 1,
    StockAdjustment: 1,
    InventoryCount: 1,
    ReorderRule: 3,
    Supplier: 3,
    SupplierContact: 3,
    PurchaseRequest: 3,
    Rfq: 1,
    SupplierQuotation: 2,
    PurchaseOrder: 2,
    GoodsReceipt: 1,
    QualityInspection: 1,
    PurchaseReturn: 1,
    SupplierInvoice: 2,
    CostCenter: 5,
    Account: 39,
    AccountRoleMapping: len(AccountRole),
    Journal: 8,
    FiscalYear: 1,
}

LABELLED: tuple[Any, ...] = (
    *(CostCenter, BusinessLocation, Account, Journal, EmploymentType, Skill),
    *(Shift, WorkSchedule, LeaveType, ActivityCode, Manufacturer, Warehouse),
    *(FormDefinition, WorkflowDefinition, RequestType),
)


async def seeded(session: AsyncSession, model: type[object]) -> int:
    """Rows of the synthetic organization (the organization itself, by its code)."""
    column = model.code if model is Organization else model.organization_id  # type: ignore[attr-defined]
    target = "SYN-DEMO" if model is Organization else await demo_id(session)
    statement = select(func.count()).select_from(model).where(column == target)
    return int((await session.execute(statement)).scalar_one())


async def demo_id(session: AsyncSession) -> uuid.UUID:
    statement = select(Organization.id).where(Organization.code == "SYN-DEMO")
    found: uuid.UUID = (await session.execute(statement)).scalar_one()
    return found


async def demo_assignments(session: AsyncSession) -> Counter[str]:
    statement = (
        select(Role.code)
        .join(RoleAssignment, RoleAssignment.role_id == Role.id)
        .where(
            RoleAssignment.organization_id == await demo_id(session),
            RoleAssignment.revoked_at.is_(None),
        )
    )
    return Counter((await session.execute(statement)).scalars())


@pytest.fixture
async def bootstrapped(runtime: Runtime) -> None:
    await bootstrap_admin(runtime, given(**ADMIN, **ORGANIZATION))


async def test_refuses_in_production(runtime: Runtime) -> None:
    settings = runtime.settings.model_copy(update={"app_environment": Environment.PRODUCTION})
    production = Runtime(settings, runtime.session, runtime.registry)
    with pytest.raises(CliError, match="never runs in production"):
        await seed(production, given(EMS_SEED_PASSWORD=SEED_PASSWORD))


async def test_needs_a_super_admin(runtime: Runtime) -> None:
    with pytest.raises(CliError, match="Run bootstrap-admin first"):
        await seed(runtime, given(EMS_SEED_PASSWORD=SEED_PASSWORD))


@pytest.mark.usefixtures("bootstrapped")
async def test_builds_the_synthetic_organization(
    runtime: Runtime, db_session: AsyncSession
) -> None:
    message = await seed(runtime, given(EMS_SEED_PASSWORD=SEED_PASSWORD))

    assert message.startswith("Synthetic organization SYN-DEMO. Created: organizations 1, ")
    assert SEED_PASSWORD not in message
    for model, expected in EXPECTED.items():
        assert await seeded(db_session, model) == expected, model.__name__
    assert await demo_assignments(db_session) == Counter(
        {
            "general_manager": 1,
            "department_manager": 1,
            "warehouse_manager": 1,
            "warehouse_keeper": 1,
            "hr_manager": 1,
            "hr_officer": 1,
            "finance_manager": 1,
            "accountant": 1,
            "it_admin": 1,
            "sales_manager": 1,
            "sales_engineer": 1,
            "procurement_manager": 1,
            "purchasing_officer": 1,
            "project_manager": 1,
            # Over one project (D-139).
            "project_engineer": 1,
        }
    )
    accounts = (
        await db_session.execute(select(User).where(User.email.endswith(f"@{EMAIL_DOMAIN}")))
    ).scalars()
    by_email = {user.email: user for user in accounts}
    assert set(by_email) == {email_of(person) for person in PEOPLE}
    passwords = passwords_for(runtime.settings)
    for user in by_email.values():
        assert user.password_hash is not None
        assert await passwords.verify(user.password_hash, SEED_PASSWORD)
        assert not user.must_change_password


@pytest.mark.usefixtures("bootstrapped")
async def test_every_record_is_labelled_synthetic(
    runtime: Runtime, db_session: AsyncSession
) -> None:
    await seed(runtime, given(EMS_SEED_PASSWORD=SEED_PASSWORD))
    organization_id = await demo_id(db_session)

    named = (
        select(Branch.code, Branch.name_en).where(Branch.organization_id == organization_id),
        select(Department.code, Department.name_en).where(
            Department.organization_id == organization_id
        ),
        select(Team.code, Team.name_en).where(Team.organization_id == organization_id),
        select(JobPosition.code, JobPosition.title_en).where(
            JobPosition.organization_id == organization_id
        ),
        *(
            select(model.code, model.name_en).where(model.organization_id == organization_id)
            for model in LABELLED
        ),
    )
    calendars = select(WorkCalendar.name_en).where(WorkCalendar.organization_id == organization_id)
    assert list((await db_session.execute(calendars)).scalars()) == ["Synthetic working week"]
    for statement in named:
        for code, name in await db_session.execute(statement):
            # The codes of approvals are lower-case words.
            assert code.startswith(("SYN-", "synthetic_")), code
            assert name is not None
            assert "Synthetic" in name, name
    employees = (
        await db_session.execute(
            select(Employee.full_name_en, Employee.work_email).where(
                Employee.organization_id == organization_id
            )
        )
    ).all()
    for name, email in employees:
        assert name is not None
        assert "Synthetic" in name, name
        assert email is not None
        assert email.endswith(".example"), email
    for column in (
        EmergencyContact.name,
        *(CustomerSegment.name_en, Customer.name_en, CustomerContact.name),
        *(Lead.subject, Lead.contact_name, Opportunity.title, CrmActivity.subject),
        *(Quotation.title, QuotationSection.title, QuotationLine.description),
        *(QuotationRevision.payment_terms, QuotationRevision.delivery_terms),
        *(Tender.title, Tender.description),
        *(
            Contract.title,
            ContractMilestone.title,
            ContractGuarantee.issuer,
            ContractGuarantee.note,
        ),
        *(ContractVariation.title, ContractVariation.description),
        *(Project.name, ProjectMember.role, ProjectTask.title, ProjectMilestone.name),
        StockReservation.note,
        *(StockAdjustment.note, InventoryCount.note),
        *(Supplier.name_en, SupplierContact.name, PurchaseRequest.title, PurchaseRequest.reason),
        *(Rfq.title, PurchaseOrder.title, GoodsReceipt.note, PurchaseReturn.note),
    ):
        of_demo = select(column).where(column.class_.organization_id == organization_id)
        for name in (await db_session.execute(of_demo)).scalars():
            assert name is not None
            assert "Synthetic" in name, name
    # What a goods receipt or a return moved has no note: the document has it.
    moved = select(StockOperation.note).where(
        StockOperation.organization_id == organization_id, StockOperation.note.is_not(None)
    )
    notes = list((await db_session.execute(moved)).scalars())
    assert len(notes) == 3
    assert all("Synthetic" in note for note in notes if note)
    assert EMAIL_DOMAIN.endswith(".example")
    organization = await db_session.get(Organization, organization_id)
    assert organization is not None
    assert organization.legal_name_en is not None
    assert "synthetic" in organization.legal_name_en.lower()


@pytest.mark.usefixtures("bootstrapped")
async def test_the_working_week_has_no_holidays(runtime: Runtime, db_session: AsyncSession) -> None:
    """They are the organization's to enter (A-003): the seed invents none."""
    await seed(runtime, given(EMS_SEED_PASSWORD=SEED_PASSWORD))
    start, end = date(2027, 1, 1), date(2027, 12, 31)
    schedule = await work_schedule(db_session, await demo_id(db_session), None, start, end)
    assert schedule is not None
    assert (sorted(schedule.week), schedule.holidays) == ([1, 2, 3, 4, 7], ())


@pytest.mark.usefixtures("bootstrapped")
async def test_the_technician_works_a_rota_at_the_plant(
    runtime: Runtime, db_session: AsyncSession
) -> None:
    """A day, a night, and two days off. The others work the office week."""
    await seed(runtime, given(EMS_SEED_PASSWORD=SEED_PASSWORD))
    scope = OrgScope(await demo_id(db_session), DataScope.ORGANIZATION)
    codes = select(Employee.employee_code, Employee.id).where(
        Employee.organization_id == scope.organization_id
    )
    ids = {row[0]: row[1] for row in await db_session.execute(codes)}
    week = Period(date(2026, 1, 4), date(2026, 1, 10))

    async def days(code: str) -> list[Any]:
        return [each.work for each in (await work_days(db_session, scope, ids[code], week)).days]

    rota = await days("SYN-E008")
    nights = ["SYN-DAY", "SYN-NIGHT", None, None, "SYN-DAY", "SYN-NIGHT", None]
    assert [work and work.shift.code for work in rota] == nights
    assert rota[0].business_location.code == "SYN-PLANT"
    hybrid = await days("SYN-E004")
    assert [work and work.work_mode for work in hybrid] == [
        *([WorkMode.OFFICE] * 4),
        WorkMode.REMOTE,
        None,
        None,
    ]
    assert all(work.shift is None for work in (await days("SYN-E001"))[:5])


@pytest.mark.usefixtures("bootstrapped")
@pytest.mark.parametrize(
    "entity_type", [CORRECTION, OVERTIME, LEAVE_REQUEST, TIMESHEET, QUOTATION, CONTRACT, VARIATION]
)
async def test_what_employees_ask_for_has_somebody_to_approve_it(
    runtime: Runtime, db_session: AsyncSession, entity_type: str
) -> None:
    """Without a request type and a published workflow, nobody could ask for any of it."""
    await seed(runtime, given(EMS_SEED_PASSWORD=SEED_PASSWORD))
    anyone = Member(Principal(uuid.uuid7()), await demo_id(db_session))
    assert len(await available_types(db_session, runtime.registry, anyone, entity_type)) == 1


@pytest.mark.usefixtures("bootstrapped")
async def test_engineers_are_offered_one_service_more(
    runtime: Runtime, db_session: AsyncSession
) -> None:
    await seed(runtime, given(EMS_SEED_PASSWORD=SEED_PASSWORD))
    organization_id = await demo_id(db_session)

    async def offered(code: str) -> set[str | None]:
        account = select(Employee.user_id).where(
            Employee.organization_id == organization_id, Employee.employee_code == code
        )
        user_id = (await db_session.execute(account)).scalar_one()
        assert user_id is not None
        who = Member(Principal(user_id), organization_id)
        found = await available_types(db_session, runtime.registry, who, GENERIC_REQUEST)
        names = select(RequestType.name_en).where(RequestType.id.in_([each.id for each in found]))
        return set((await db_session.execute(names)).scalars())

    everybodys = {"Synthetic employment letter", "Synthetic equipment request"}
    assert await offered("SYN-E008") == everybodys
    # Automation is under Engineering.
    assert await offered("SYN-E004") == everybodys | {"Synthetic engineering software"}


@pytest.mark.usefixtures("bootstrapped")
async def test_the_sales_team_has_a_pipeline_of_its_own(
    runtime: Runtime, db_session: AsyncSession
) -> None:
    """Open deals in several stages, one won and one lost, and an activity that is late. Whoever
    follows a record up is one of the two, and isn't notified of what the seed made for them."""
    await seed(runtime, given(EMS_SEED_PASSWORD=SEED_PASSWORD))
    organization_id = await demo_id(db_session)

    async def rows_of(*columns: Any) -> list[Any]:
        model = columns[0].class_
        statement = select(*columns).where(model.organization_id == organization_id)
        return list(await db_session.execute(statement))

    deals = await rows_of(
        Opportunity.outcome, Opportunity.stage_id, Opportunity.closed_at, Opportunity.lost_reason_id
    )
    assert Counter(deal[0] for deal in deals) == {
        StageOutcome.OPEN: 5,
        StageOutcome.WON: 1,
        StageOutcome.LOST: 1,
    }
    assert len({stage for outcome, stage, *_ in deals if outcome == StageOutcome.OPEN}) == 5
    for outcome, _, closed_at, reason in deals:
        assert (closed_at is None) == (outcome == StageOutcome.OPEN)
        assert (reason is None) == (outcome != StageOutcome.LOST)

    now = datetime.now(UTC)
    activities = await rows_of(CrmActivity.status, CrmActivity.scheduled_at, CrmActivity.result)
    planned = [at for status, at, _ in activities if status == ActivityStatus.PLANNED]
    assert (len(planned), sum(at < now for at in planned)) == (4, 1)
    assert [bool(result) for status, _, result in activities if status == "done"] == [True]

    sales = {f"{name}@{EMAIL_DOMAIN}" for name in ("sales.manager", "sales.engineer")}
    for owner in (Customer, Lead, Opportunity, CrmActivity):
        names = select(User.email).join(owner, owner.owner_user_id == User.id)
        found = await db_session.execute(names.where(owner.organization_id == organization_id))
        assert set(found.scalars()) == sales, owner.__name__
    told = select(OutboxEvent.event_type).where(OutboxEvent.event_type.like("crm.%"))
    assert list((await db_session.execute(told)).scalars()) == []


@pytest.mark.usefixtures("bootstrapped")
async def test_the_sales_team_has_a_quotation_at_each_step(
    runtime: Runtime, db_session: AsyncSession
) -> None:
    """A draft, one with the sales manager's manager to approve, and one approved by them, sent,
    and accepted: never by its owner (SoD-07). Every line has its cost, and no tax is proposed."""
    await seed(runtime, given(EMS_SEED_PASSWORD=SEED_PASSWORD))
    organization_id = await demo_id(db_session)
    revisions = select(
        QuotationRevision.status,
        QuotationRevision.tax_percent,
        QuotationRevision.cost_total,
        QuotationRevision.total,
    ).where(QuotationRevision.organization_id == organization_id)
    found = list(await db_session.execute(revisions))
    assert Counter(status for status, *_ in found) == {
        RevisionStatus.DRAFT: 1,
        RevisionStatus.IN_REVIEW: 1,
        RevisionStatus.ACCEPTED: 1,
    }
    for _, tax, cost, total in found:
        assert tax is None
        assert 0 < cost < total
    uncosted = select(func.count()).where(
        QuotationLine.organization_id == organization_id, QuotationLine.unit_cost.is_(None)
    )
    assert (await db_session.execute(uncosted)).scalar_one() == 0
    approvers = (
        select(WorkflowTask.status, User.email)
        .join(User, User.id == WorkflowTask.assignee_user_id)
        .join(WorkflowInstance, WorkflowInstance.id == WorkflowTask.workflow_instance_id)
        .where(
            WorkflowInstance.organization_id == organization_id,
            WorkflowInstance.entity_type == QUOTATION,
        )
    )
    manager = f"general.manager@{EMAIL_DOMAIN}"
    assert sorted(await db_session.execute(approvers)) == [
        (TaskStatus.APPROVED, manager),
        (TaskStatus.PENDING, manager),
    ]


@pytest.mark.usefixtures("bootstrapped")
async def test_the_sales_team_has_tenders_to_prepare_and_one_handed_in(
    runtime: Runtime, db_session: AsyncSession
) -> None:
    """Two being prepared, one of them with its site visit, and one handed in with the accepted
    quotation, waiting for the issuer: every deadline still to come."""
    await seed(runtime, given(EMS_SEED_PASSWORD=SEED_PASSWORD))
    organization_id = await demo_id(db_session)
    tenders = select(
        Tender.kind, Tender.status, Tender.quotation_id.is_not(None), Tender.submitted_revision_no
    ).where(Tender.organization_id == organization_id)
    assert sorted(await db_session.execute(tenders)) == [
        (TenderKind.PUBLIC_TENDER, TenderStatus.OPEN, False, None),
        (TenderKind.RFP, TenderStatus.SUBMITTED, True, 1),
        (TenderKind.RFQ, TenderStatus.OPEN, True, None),
    ]
    deadlines = select(TenderDeadline.kind, TenderDeadline.due_at).where(
        TenderDeadline.organization_id == organization_id
    )
    found = list(await db_session.execute(deadlines))
    assert Counter(kind for kind, _ in found) == {
        DeadlineKind.SUBMISSION: 3,
        DeadlineKind.SITE_VISIT: 1,
        DeadlineKind.CLARIFICATIONS: 1,
        DeadlineKind.BID_OPENING: 1,
    }
    assert all(due_at > datetime.now(UTC) for _, due_at in found)


@pytest.mark.usefixtures("bootstrapped")
async def test_the_stock_waits_for_the_manager_and_a_count(
    runtime: Runtime, db_session: AsyncSession
) -> None:
    await seed(runtime, given(EMS_SEED_PASSWORD=SEED_PASSWORD))
    organization_id = await demo_id(db_session)
    await assert_reconciled(db_session, organization_id)
    asked = select(StockAdjustment.status, User.email).join(
        User, User.id == StockAdjustment.requested_by_id
    )
    assert list(await db_session.execute(asked)) == [("pending", f"automation.lead@{EMAIL_DOMAIN}")]
    lines = select(InventoryCountLine.counted_quantity).where(
        InventoryCountLine.organization_id == organization_id
    )
    # Everything in the main store, which the keeper's branch has: they can go on counting it.
    assert list((await db_session.execute(lines)).scalars()) == [None] * 8
    counted = (
        select(Warehouse.code, Branch.code)
        .join(InventoryCount, InventoryCount.warehouse_id == Warehouse.id)
        .join(Branch, Branch.id == Warehouse.branch_id)
        .where(InventoryCount.organization_id == organization_id)
    )
    assert list(await db_session.execute(counted)) == [("SYN-WH1", "SYN-HQ")]


@pytest.mark.usefixtures("bootstrapped")
async def test_the_purchases_wait_for_whoever_decides_on_them(
    runtime: Runtime, db_session: AsyncSession
) -> None:
    """One order was received in part, with a broken piece sent back, and billed twice: right, and
    for more than came. A request and an order wait for the manager of whoever made them."""
    await seed(runtime, given(EMS_SEED_PASSWORD=SEED_PASSWORD))
    organization_id = await demo_id(db_session)
    await assert_reconciled(db_session, organization_id)

    async def found(*columns: Any) -> list[Any]:
        statement = select(*columns).where(columns[0].class_.organization_id == organization_id)
        return sorted(tuple(row) for row in await db_session.execute(statement))

    assert await found(PurchaseRequest.status) == [("approved",), ("approved",), ("in_review",)]
    assert await found(PurchaseOrder.status) == [("in_review",), ("partially_received",)]
    assert await found(SupplierInvoice.supplier_invoice_no, SupplierInvoice.status) == [
        ("SYN-INV-NILE-1", "matched"),
        ("SYN-INV-NILE-2", "exception"),
    ]
    # No tax is made up.
    assert {tax for (tax,) in await found(SupplierInvoice.tax_total)} == {0}
    waiting = (
        select(WorkflowInstance.entity_type, User.email)
        .join(WorkflowTask, WorkflowTask.workflow_instance_id == WorkflowInstance.id)
        .join(User, User.id == WorkflowTask.assignee_user_id)
        .where(
            WorkflowInstance.organization_id == organization_id,
            WorkflowInstance.entity_type.in_([PURCHASE_REQUEST, PURCHASE_ORDER]),
            WorkflowTask.status == TaskStatus.PENDING,
        )
    )
    assert sorted(await db_session.execute(waiting)) == [
        (PURCHASE_ORDER, f"procurement.manager@{EMAIL_DOMAIN}"),
        (PURCHASE_REQUEST, f"engineering.manager@{EMAIL_DOMAIN}"),
    ]


@pytest.mark.usefixtures("bootstrapped")
async def test_the_catalogue_has_products_of_every_kind(
    runtime: Runtime, db_session: AsyncSession
) -> None:
    """Named and labelled as synthetic, with barcodes to scan that no real product has."""
    await seed(runtime, given(EMS_SEED_PASSWORD=SEED_PASSWORD))
    organization_id = await demo_id(db_session)
    statement = select(Product).where(Product.organization_id == organization_id)
    products = list((await db_session.execute(statement)).scalars())
    assert {product.kind for product in products} == set(ProductKind)
    assert {product.tracking for product in products} == set(Tracking)
    for product in products:
        assert product.name_en is not None
        assert product.name_en.startswith("Synthetic")
        assert product.barcode is None or product.barcode.startswith("2")
        assert (product.barcode is None) == (product.kind == ProductKind.SERVICE)
    values = (
        select(ProductSpecification.number_value, ProductSpecification.yes_no_value)
        .where(ProductSpecification.organization_id == organization_id)
        .where(ProductSpecification.label_en.in_(["Lowest temperature", "Shielded"]))
        .order_by(ProductSpecification.label_en)
    )
    assert list(await db_session.execute(values)) == [(-20, None), (None, True)]
    under = select(ProductCategory.code).where(
        ProductCategory.organization_id == organization_id, ProductCategory.parent_id.is_not(None)
    )
    assert set((await db_session.execute(under)).scalars()) == {"SYN-LEVEL", "SYN-CABLE"}


@pytest.mark.usefixtures("bootstrapped")
@pytest.mark.parametrize("with_key", [True, False])
async def test_sealed_numbers_need_a_key_that_outlives_the_run(
    runtime: Runtime, db_session: AsyncSession, *, with_key: bool
) -> None:
    """Sealed with the key of this process alone, the API could never open them."""
    key = SecretStr(f"synthetic:{'A' * 43}") if with_key else None
    settings = runtime.settings.model_copy(update={"data_encryption_keys": key})
    runtime = Runtime(settings, runtime.session, runtime.registry)
    await seed(runtime, given(EMS_SEED_PASSWORD=SEED_PASSWORD))
    assert "Nothing changed." in await seed(runtime, given())

    async def all_of(model: Any) -> Sequence[Any]:
        of_demo = model.organization_id == await demo_id(db_session)
        return (await db_session.execute(select(model).where(of_demo))).scalars().all()

    box = secret_box_for(settings)
    details, accounts = await all_of(PersonalDetails), await all_of(BankAccount)
    assert {record.has_national_id for record in details} == {with_key}
    assert len(accounts) == (len(PEOPLE) if with_key else 0)
    if with_key:
        ids = {NATIONAL_ID.open(box, each.employee_id, each.national_id_sealed) for each in details}
        assert ids == {f"SYN{n:07d}" for n in range(1, len(PEOPLE) + 1)}
        numbers = {ACCOUNT_NUMBER.open(box, each.id, each.number_sealed) for each in accounts}
        assert numbers == {f"SYN{n:010d}" for n in range(1, len(PEOPLE) + 1)}


@pytest.mark.usefixtures("bootstrapped")
async def test_a_leaver_gets_nothing_new(runtime: Runtime, db_session: AsyncSession) -> None:
    await seed(runtime, given(EMS_SEED_PASSWORD=SEED_PASSWORD))
    left = {"status": "left", "left_on": date(2026, 6, 30)}
    leaver = Employee.employee_code == PEOPLE[-1].code
    await db_session.execute(update(Employee).where(leaver).values(**left))
    employee_id = (await db_session.execute(select(Employee.id).where(leaver))).scalar_one()
    parts = (Qualification, Certification, Experience, EmployeeSkill, ScheduleAssignment)
    for model in (EmploymentContract, PersonalDetails, EmergencyContact, *parts):
        await db_session.execute(delete(model).where(model.employee_id == employee_id))

    message = await seed(runtime, given())

    assert message.startswith("Synthetic organization SYN-DEMO is complete. Nothing changed.")


@pytest.mark.usefixtures("bootstrapped")
async def test_a_second_run_changes_nothing_and_asks_for_no_password(
    runtime: Runtime, db_session: AsyncSession
) -> None:
    await seed(runtime, given(EMS_SEED_PASSWORD=SEED_PASSWORD))
    counts = [await seeded(db_session, model) for model in EXPECTED]

    message = await seed(runtime, given())

    assert message.startswith("Synthetic organization SYN-DEMO is complete. Nothing changed.")
    assert [await seeded(db_session, model) for model in EXPECTED] == counts
    assert sum((await demo_assignments(db_session)).values()) == 15


@pytest.mark.usefixtures("bootstrapped")
async def test_a_revoked_role_is_given_back(runtime: Runtime, db_session: AsyncSession) -> None:
    await seed(runtime, given(EMS_SEED_PASSWORD=SEED_PASSWORD))
    hr_officer = select(Role.id).where(Role.code == "hr_officer", Role.organization_id.is_(None))
    await db_session.execute(
        update(RoleAssignment)
        .where(RoleAssignment.role_id == hr_officer.scalar_subquery())
        .values(revoked_at=func.now())
    )

    message = await seed(runtime, given())

    assert "Created: role assignments 1." in message
    assert (await demo_assignments(db_session))["hr_officer"] == 1


@pytest.mark.usefixtures("bootstrapped")
async def test_the_people_get_their_roles_access(
    runtime: Runtime, db_session: AsyncSession
) -> None:
    await seed(runtime, given(EMS_SEED_PASSWORD=SEED_PASSWORD))
    organization_id = await demo_id(db_session)
    rows = await db_session.execute(select(User.email, User.id))
    ids = {row.email: row.id for row in rows}

    manager = ids[email_of(PEOPLE[0])]
    access = await effective_access(db_session, runtime.registry, manager, organization_id)
    assert access.mfa_enrollment_required  # general_manager requires MFA

    technician = ids[next(email_of(each) for each in PEOPLE if each.code == "SYN-E008")]
    access = await effective_access(db_session, runtime.registry, technician, organization_id)
    assert not access.mfa_enrollment_required
    # No role of their own: the employee template, over their organization.
    assert access.permissions == {
        "approvals.requests.create": DataScope.ORGANIZATION,
        "approvals.tasks.act": DataScope.ORGANIZATION,
        "calendar.view": DataScope.ORGANIZATION,
        "communication.announcements.view": DataScope.ORGANIZATION,
        "documents.view": DataScope.ORGANIZATION,
        "employees.directory.view": DataScope.ORGANIZATION,
        "organizations.view": DataScope.ORGANIZATION,
        "projects.view": DataScope.PROJECT,
    }


@pytest.mark.usefixtures("bootstrapped")
async def test_the_password_is_asked_for_once(runtime: Runtime) -> None:
    """Typed and confirmed once in a terminal, then used for every account."""
    prompts: list[str] = []

    def ask_hidden(label: str) -> str:
        prompts.append(label)
        return SEED_PASSWORD

    await seed(runtime, Inputs({}, interactive=True, ask_hidden=ask_hidden))

    assert prompts == [
        "Password for the synthetic accounts: ",
        "Password for the synthetic accounts again: ",
    ]


@pytest.mark.usefixtures("bootstrapped")
async def test_the_accepted_quotation_became_a_signed_contract(
    runtime: Runtime, db_session: AsyncSession
) -> None:
    """Approved by the owner's manager and signed, with milestones that come to its value, a bond,
    and a variation being drafted."""
    await seed(runtime, given(EMS_SEED_PASSWORD=SEED_PASSWORD))
    organization_id = await demo_id(db_session)
    contract = (
        await db_session.execute(
            select(Contract).where(Contract.organization_id == organization_id)
        )
    ).scalar_one()
    assert contract.status == ContractStatus.ACTIVE
    assert (contract.quotation_id is not None, contract.currency_code) == (True, "USD")
    milestones = select(ContractMilestone.amount).where(
        ContractMilestone.contract_id == contract.id
    )
    assert sum((await db_session.execute(milestones)).scalars()) == contract.value
    variation = select(ContractVariation.status).where(ContractVariation.contract_id == contract.id)
    assert (await db_session.execute(variation)).scalar_one() == VariationStatus.DRAFT


@pytest.mark.usefixtures("bootstrapped")
async def test_one_project_carries_out_the_contract_and_one_has_none(
    runtime: Runtime, db_session: AsyncSession
) -> None:
    """The first under way, the second in planning. The engineer has a role over the first alone."""
    await seed(runtime, given(EMS_SEED_PASSWORD=SEED_PASSWORD))
    organization_id = await demo_id(db_session)
    statement = select(Project).where(Project.organization_id == organization_id)
    projects = {each.status: each for each in (await db_session.scalars(statement)).all()}
    delivery, research = projects[ProjectStatus.ACTIVE], projects[ProjectStatus.PLANNING]
    assert (delivery.contract_id is not None, research.contract_id) == (True, None)
    over = select(RoleAssignment.scope_id).where(
        RoleAssignment.organization_id == organization_id, RoleAssignment.scope_type == "project"
    )
    assert (await db_session.scalars(over)).all() == [delivery.id]
