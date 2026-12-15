import type { Schema } from '@/api';

const STAMPS = { created_at: '2026-01-01T12:00:00Z', updated_at: '2026-01-01T12:00:00Z' };

/** Synthetic structure records (Rule §25), named after their ids. */
const label = (id: string) => `${id[0]?.toUpperCase()}${id.slice(1)} (synthetic)`;

export function syntheticOrganization(
  id: string,
  overrides: Partial<Schema<'OrganizationRead'>> = {},
): Schema<'OrganizationRead'> {
  return {
    id,
    code: id.toUpperCase(),
    status: 'active',
    version: 4,
    ...STAMPS,
    legal_name_en: label(id),
    legal_name_ar: null,
    trade_name_en: null,
    trade_name_ar: null,
    tax_registration_no: null,
    commercial_registration_no: null,
    country_code: 'EG',
    base_currency_code: 'EGP',
    timezone: 'Africa/Cairo',
    default_locale: 'en',
    fiscal_year_start_month: 7,
    parent_organization: null,
    ...overrides,
  };
}

export function syntheticBranch(
  id: string,
  overrides: Partial<Schema<'BranchRead'>> = {},
): Schema<'BranchRead'> {
  return {
    id,
    code: id.toUpperCase(),
    status: 'active',
    version: 2,
    ...STAMPS,
    name_en: label(id),
    name_ar: null,
    address_line: null,
    city: null,
    region: null,
    country_code: 'EG',
    phone: null,
    email: null,
    is_headquarters: false,
    ...overrides,
  };
}

export function syntheticDepartment(
  id: string,
  overrides: Partial<Schema<'DepartmentRead'>> = {},
): Schema<'DepartmentRead'> {
  return {
    id,
    code: id.toUpperCase(),
    status: 'active',
    version: 2,
    ...STAMPS,
    name_en: label(id),
    name_ar: null,
    branch: null,
    parent: null,
    cost_center: null,
    ...overrides,
  };
}

/** A department as other records name it (`DepartmentSummary`). */
export function departmentSummary(id: string) {
  return { id, code: id.toUpperCase(), name_en: label(id), name_ar: null };
}

export function syntheticCostCenter(
  id: string,
  overrides: Partial<Schema<'CostCenterRead'>> = {},
): Schema<'CostCenterRead'> {
  return {
    id,
    code: id.toUpperCase(),
    status: 'active',
    version: 3,
    ...STAMPS,
    name_en: label(id),
    name_ar: null,
    parent: null,
    ...overrides,
  };
}
