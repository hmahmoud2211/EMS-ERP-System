"""Synthetic services to ask for (D-111): a letter that nobody has to approve, equipment that the
direct manager approves, and software for one department only. Examples, not rules."""

from dataclasses import dataclass
from functools import partial
from typing import Any, Final

from sqlalchemy import exists, select

from app.cli.seed.approvals import publish_workflow
from app.cli.seed.seeding import Seeding
from app.modules.approvals.interface import GENERIC_REQUEST
from app.modules.approvals.models import FormDefinition, RequestType, WorkflowDefinition
from app.modules.approvals.permissions import FORMS_MANAGE, REQUEST_TYPES_MANAGE
from app.modules.approvals.schemas.form_admin import FormDefinitionCreate
from app.modules.approvals.schemas.forms import FormSchema
from app.modules.approvals.schemas.request_types import RequestTypeCreate
from app.modules.approvals.schemas.workflows import WorkflowDefinitionCreate
from app.modules.approvals.services.forms import FormService
from app.modules.approvals.services.request_types import RequestTypeService
from app.modules.employee_services.enums import ServiceCategory
from app.modules.employee_services.models import EmployeeService
from app.modules.employee_services.permissions import CATALOGUE_MANAGE
from app.modules.employee_services.schemas.catalogue import EmployeeServiceCreate
from app.modules.employee_services.services.catalogue import CatalogueService


@dataclass(frozen=True)
class Offer:
    """The code is that of the form, the workflow, and the request type."""

    code: str
    name_en: str
    name_ar: str
    icon: str
    category: ServiceCategory
    department: str  # That does it.
    target_days: int
    fields: tuple[dict[str, Any], ...]
    approved: bool = True
    audience: str | None = None  # The department it is for, when not for everybody.


def _field(key: str, kind: str, label_en: str, label_ar: str, **more: Any) -> dict[str, Any]:
    return {"key": key, "type": kind, "label_en": label_en, "label_ar": label_ar} | more


OFFERS: Final = (
    Offer(
        code="synthetic_employment_letter",
        name_en="Synthetic employment letter",
        name_ar="خطاب عمل تجريبي",
        icon="file-document-outline",
        category=ServiceCategory.DOCUMENTS,
        department="SYN-HR",
        target_days=2,
        fields=(
            _field("addressed_to", "text", "Addressed to", "موجه إلى", required=True),
            _field(
                "language",
                "radio",
                "Language",
                "اللغة",
                required=True,
                options=[
                    {"value": "arabic", "label_en": "Arabic", "label_ar": "العربية"},
                    {"value": "english", "label_en": "English", "label_ar": "الإنجليزية"},
                ],
            ),
        ),
        approved=False,
    ),
    Offer(
        code="synthetic_equipment",
        name_en="Synthetic equipment request",
        name_ar="طلب معدات تجريبي",
        icon="monitor",
        category=ServiceCategory.EQUIPMENT,
        department="SYN-IT",
        target_days=7,
        fields=(
            _field("item", "text", "What you need", "ما تحتاجه", required=True),
            _field("needed_by", "date", "Needed by", "مطلوب قبل"),
            _field("reason", "text", "Reason", "السبب", required=True, multiline=True),
        ),
    ),
    Offer(
        code="synthetic_engineering_software",
        name_en="Synthetic engineering software",
        name_ar="برنامج هندسي تجريبي",
        icon="puzzle-outline",
        category=ServiceCategory.IT_SUPPORT,
        department="SYN-IT",
        target_days=3,
        fields=(_field("software", "text", "Software", "البرنامج", required=True),),
        audience="SYN-ENG",
    ),
)


async def seed_employee_services(seeding: Seeding) -> None:
    registry = seeding.runtime.registry
    types = RequestTypeService(seeding.session, seeding.access(REQUEST_TYPES_MANAGE), registry)
    for offer in OFFERS:
        form_id = await seeding.ensure(
            "request forms", offer.code, FormDefinition, partial(_form, seeding, offer)
        )
        workflow = WorkflowDefinitionCreate(
            code=offer.code,
            name_en=offer.name_en,
            name_ar=offer.name_ar,
            entity_type=GENERIC_REQUEST,
            cancellable_in_review=True,
        )
        publish = partial(publish_workflow, seeding, workflow, without_approval=not offer.approved)
        workflow_id = await seeding.ensure(
            "approval workflows", offer.code, WorkflowDefinition, publish
        )
        request_type = RequestTypeCreate(
            code=offer.code,
            name_en=offer.name_en,
            name_ar=offer.name_ar,
            form_definition_id=form_id,
            workflow_definition_id=workflow_id,
            department_id=None if offer.audience is None else seeding.ids[offer.audience],
            icon=offer.icon,
        )
        await seeding.ensure(
            "request types", offer.code, RequestType, partial(types.create, request_type)
        )
        await _offered(seeding, offer)


async def _form(seeding: Seeding, offer: Offer) -> FormDefinition:
    forms = FormService(seeding.session, seeding.access(FORMS_MANAGE))
    form = await forms.create(
        FormDefinitionCreate(code=offer.code, name_en=offer.name_en, name_ar=offer.name_ar)
    )
    form_id = form.id
    [draft] = await forms.versions_of(form_id)
    draft_id = draft.id
    details = {
        "key": "details",
        "title_en": "Details",
        "title_ar": "التفاصيل",
        "fields": offer.fields,
    }
    await forms.replace_sections(draft_id, FormSchema.model_validate({"sections": [details]}))
    await forms.publish(draft_id)
    return await forms.get(form_id)


async def _offered(seeding: Seeding, offer: Offer) -> None:
    """Unless its request type is a service already."""
    type_id = seeding.ids[offer.code]
    has_one = select(exists().where(EmployeeService.request_type_id == type_id))
    if (await seeding.session.execute(has_one)).scalar_one():
        return
    payload = EmployeeServiceCreate(
        request_type_id=type_id,
        category=offer.category,
        department_id=seeding.ids[offer.department],
        target_days=offer.target_days,
    )
    await CatalogueService(seeding.session, seeding.access(CATALOGUE_MANAGE)).create(payload)
    seeding.created["employee services"] += 1
