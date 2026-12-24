"""The categories an organization sorts its suppliers by (D-166)."""

from collections.abc import Mapping
from typing import ClassVar

from app.modules.procurement.models import SupplierCategory
from app.shared.services.catalogs import CatalogService


class SupplierCategoryService(CatalogService[SupplierCategory]):
    model = SupplierCategory
    constraints: ClassVar[Mapping[str, str]] = {
        "uq_supplier_categories_organization_id_code": "code"
    }
