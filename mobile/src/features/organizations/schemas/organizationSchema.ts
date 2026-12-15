import type { TFunction } from 'i18next';
import { z } from 'zod';

import { codeField, optionalText, requiredText, requireOneName } from '@/validation/fields';

export const MONTHS = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11', '12'] as const;

/**
 * `OrganizationCreate`, or `OrganizationUpdate` when editing: then the base currency, which
 * never changes, is neither checked nor sent.
 */
function createOrganizationSchema(mode: 'new' | 'edit') {
  return (t: TFunction) =>
    z
      .object({
        code: codeField(t),
        legal_name_en: optionalText(t, 200),
        legal_name_ar: optionalText(t, 200),
        trade_name_en: optionalText(t, 200),
        trade_name_ar: optionalText(t, 200),
        tax_registration_no: optionalText(t, 50),
        commercial_registration_no: optionalText(t, 50),
        country_code: z
          .string()
          .trim()
          .regex(/^[A-Za-z]{2}$/, t('organizations.organizations.countryInvalid')),
        base_currency_code:
          mode === 'new'
            ? z
                .string()
                .trim()
                .regex(/^[A-Za-z]{3}$/, t('organizations.organizations.currencyInvalid'))
            : z.string(),
        timezone: requiredText(t, 64),
        default_locale: z.enum(['en', 'ar']),
        fiscal_year_start_month: z.enum(MONTHS),
        parent_organization_id: z.string().nullable(),
      })
      .superRefine(requireOneName(t, 'legal_name_en', 'legal_name_ar'));
}

export const NEW_ORGANIZATION_SCHEMA = createOrganizationSchema('new');
export const EDIT_ORGANIZATION_SCHEMA = createOrganizationSchema('edit');

export type OrganizationValues = z.infer<ReturnType<typeof NEW_ORGANIZATION_SCHEMA>>;
