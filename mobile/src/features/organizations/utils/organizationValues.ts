import type { Schema } from '@/api';
import { orNull } from '@/validation/fields';

import type { OrganizationRead } from '../api/structureApi';
import { MONTHS, type OrganizationValues } from '../schemas/organizationSchema';

// The form's values and the API's bodies (`OrganizationCreate`, `OrganizationUpdate`).
export type OrganizationBody = Omit<Schema<'OrganizationCreate'>, 'base_currency_code'> & {
  base_currency_code?: string;
};

export const EMPTY_ORGANIZATION: OrganizationValues = {
  code: '',
  legal_name_en: '',
  legal_name_ar: '',
  trade_name_en: '',
  trade_name_ar: '',
  tax_registration_no: '',
  commercial_registration_no: '',
  country_code: '',
  base_currency_code: '',
  timezone: '',
  default_locale: 'en',
  fiscal_year_start_month: '1',
  parent_organization_id: null,
};

export function toOrganizationValues(organization: OrganizationRead): OrganizationValues {
  const text = (value: string | null) => value ?? '';
  return {
    code: organization.code,
    legal_name_en: text(organization.legal_name_en),
    legal_name_ar: text(organization.legal_name_ar),
    trade_name_en: text(organization.trade_name_en),
    trade_name_ar: text(organization.trade_name_ar),
    tax_registration_no: text(organization.tax_registration_no),
    commercial_registration_no: text(organization.commercial_registration_no),
    country_code: organization.country_code,
    base_currency_code: organization.base_currency_code,
    timezone: organization.timezone,
    default_locale: organization.default_locale,
    fiscal_year_start_month: MONTHS[organization.fiscal_year_start_month - 1] ?? '1',
    parent_organization_id: organization.parent_organization?.id ?? null,
  };
}

export function toOrganizationBody(
  values: OrganizationValues,
  organization: OrganizationRead | undefined,
): OrganizationBody {
  const { base_currency_code: currency, fiscal_year_start_month: month, ...rest } = values;
  return {
    ...rest,
    legal_name_en: orNull(rest.legal_name_en),
    legal_name_ar: orNull(rest.legal_name_ar),
    trade_name_en: orNull(rest.trade_name_en),
    trade_name_ar: orNull(rest.trade_name_ar),
    tax_registration_no: orNull(rest.tax_registration_no),
    commercial_registration_no: orNull(rest.commercial_registration_no),
    country_code: rest.country_code.toUpperCase(),
    fiscal_year_start_month: Number(month),
    // The base currency is set once (ACCOUNTING_RULES): an update never sends it.
    ...(organization ? {} : { base_currency_code: currency.toUpperCase() }),
  };
}
