"""Synthetic records for the Phase 4 gate's walk-through, made through the API by gate_server.py.

Gives the sales engineer one lead for each pass, so that each pass qualifies its own."""

import json

from common import WORK

PASSES = ("en-light", "en-dark", "ar-light", "ar-dark")
COMPANIES = {
    "en-light": "Synthetic Clinic North",
    "en-dark": "Synthetic Clinic South",
    "ar-light": "عيادة الشمال التجريبية",
    "ar-dark": "عيادة الجنوب التجريبية",
}


def lead_for(name, company, suffix=""):
    arabic = name.startswith("ar")
    return {
        "subject": "نظام إدارة مبنى تجريبي" if arabic else "Synthetic building management system",
        "company_name": company,
        "contact_name": "مهندس تجريبي" if arabic else "Synthetic Facility Engineer",
        "email": f"facility.{name}{suffix}@clinic.example",
    }


def run(api, as_user):
    engineer = as_user("sales.engineer")
    leads = {name: engineer("POST", "/leads", lead_for(name, COMPANIES[name]))["id"] for name in PASSES}
    (WORK / "leads.json").write_text(json.dumps(leads))
    print("leads", leads, flush=True)
