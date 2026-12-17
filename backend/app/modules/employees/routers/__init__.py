"""The module's routers, registered separately so the kernel can check each route's access rule."""

from fastapi import APIRouter

from app.modules.employees.routers import (
    bank_accounts,
    certifications,
    contracts,
    directory,
    emergency_contacts,
    employee_skills,
    employees,
    employment,
    employment_types,
    experiences,
    imports,
    onboarding,
    own_profile,
    personal_details,
    qualifications,
    skills,
)

ROUTERS: tuple[APIRouter, ...] = (
    employees.router,
    employment.router,
    directory.router,
    onboarding.router,
    imports.router,
    employment_types.router,
    contracts.router,
    personal_details.router,
    emergency_contacts.router,
    bank_accounts.router,
    qualifications.router,
    certifications.router,
    experiences.router,
    skills.router,
    employee_skills.router,
    own_profile.router,
)
