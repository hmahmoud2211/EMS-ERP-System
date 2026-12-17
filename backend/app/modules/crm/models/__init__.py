"""CRM tables (DATABASE_SCHEMA §17, D-121, D-122)."""

from app.modules.crm.models.activities import ACTIVITY, CrmActivity
from app.modules.crm.models.catalogs import (
    CatalogEntry,
    CustomerSegment,
    LeadSource,
    LostReason,
    PipelineStage,
)
from app.modules.crm.models.customers import CUSTOMER, Customer, CustomerContact, CustomerRating
from app.modules.crm.models.leads import LEAD, Lead
from app.modules.crm.models.opportunities import (
    OPPORTUNITY,
    Opportunity,
    OpportunityStageChange,
)

__all__ = [
    "ACTIVITY",
    "CUSTOMER",
    "LEAD",
    "OPPORTUNITY",
    "CatalogEntry",
    "CrmActivity",
    "Customer",
    "CustomerContact",
    "CustomerRating",
    "CustomerSegment",
    "Lead",
    "LeadSource",
    "LostReason",
    "Opportunity",
    "OpportunityStageChange",
    "PipelineStage",
]
