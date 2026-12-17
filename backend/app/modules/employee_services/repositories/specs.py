"""List-endpoint specifications of the employee services module (API_CONVENTIONS §6)."""

from typing import Final

from app.modules.employee_services.enums import OrderStatus, ServiceCategory
from app.modules.employee_services.models import EmployeeService, ServiceOrder
from app.shared.services.query import FieldType, FilterField, QuerySpec, SortField

SERVICE_SPEC: Final = QuerySpec(
    tiebreaker=EmployeeService.id,
    default_sort=("category",),
    filters=(
        FilterField("active", EmployeeService.active, FieldType.BOOLEAN),
        FilterField(
            "category", EmployeeService.category, FieldType.CHOICE, choices=tuple(ServiceCategory)
        ),
        FilterField("department_id", EmployeeService.department_id, FieldType.UUID),
        FilterField("request_type_id", EmployeeService.request_type_id, FieldType.UUID),
    ),
    sorts=(
        SortField("category", EmployeeService.category, FieldType.STRING),
        SortField("created_at", EmployeeService.created_at, FieldType.DATETIME),
    ),
)

_ORDER_FILTERS: Final = (
    FilterField("status", ServiceOrder.status, FieldType.CHOICE, choices=tuple(OrderStatus)),
    FilterField("generic_request_id", ServiceOrder.generic_request_id, FieldType.UUID),
)
_ORDER_SORTS: Final = (
    SortField("created_at", ServiceOrder.created_at, FieldType.DATETIME),
    SortField("due_on", ServiceOrder.due_on, FieldType.DATE, nullable=True),
)

# What departments have to do, the longest waiting first.
ORDER_SPEC: Final = QuerySpec(
    tiebreaker=ServiceOrder.id,
    default_sort=("created_at",),
    filters=(
        *_ORDER_FILTERS,
        FilterField("employee_service_id", ServiceOrder.employee_service_id, FieldType.UUID),
        FilterField("department_id", ServiceOrder.department_id, FieldType.UUID),
        FilterField(
            "assignee_user_id", ServiceOrder.assignee_user_id, FieldType.UUID, nullable=True
        ),
        FilterField("due_on", ServiceOrder.due_on, FieldType.DATE, nullable=True),
    ),
    sorts=_ORDER_SORTS,
    search_columns=(ServiceOrder.number,),
)

# What became of one's own, newest first.
OWN_ORDER_SPEC: Final = QuerySpec(
    tiebreaker=ServiceOrder.id,
    default_sort=("-created_at",),
    filters=_ORDER_FILTERS,
    sorts=_ORDER_SORTS,
)
