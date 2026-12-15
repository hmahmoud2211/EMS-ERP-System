import type { TFunction } from 'i18next';
import { z } from 'zod';

import { codeField, optionalText, orNull, requireOneName } from '@/validation/fields';

import type { AccountRead, AccountSubtype, AccountType } from '../api/structuresApi';
import { subtypesOf } from '../constants/accountTypes';

/** `AccountCreate` and `AccountUpdate`; an empty subtype or currency is none. */
export function createAccountSchema(t: TFunction) {
  return z
    .object({
      code: codeField(t),
      name_en: optionalText(t, 200),
      name_ar: optionalText(t, 200),
      account_type: z.string().refine((type) => type !== '', t('validation.required')),
      parent_id: z.string().nullable(),
      is_postable: z.boolean(),
      subtype: z.string(),
      currency_code: z.string(),
    })
    .superRefine(requireOneName(t, 'name_en', 'name_ar'))
    .superRefine(({ account_type, is_postable, subtype }, context) => {
      const fits = subtypesOf(account_type as AccountType).some((each) => each === subtype);
      if (fits || (!is_postable && subtype === '')) return;
      const message = t('validation.required');
      context.addIssue({ code: 'custom', path: ['subtype'], message });
    });
}
export type AccountValues = z.infer<ReturnType<typeof createAccountSchema>>;

export const EMPTY_ACCOUNT: AccountValues = {
  code: '',
  name_en: '',
  name_ar: '',
  account_type: '',
  parent_id: null,
  is_postable: true,
  subtype: '',
  currency_code: '',
};

export const toAccountValues = (account: AccountRead): AccountValues => ({
  code: account.code,
  name_en: account.name_en ?? '',
  name_ar: account.name_ar ?? '',
  account_type: account.account_type,
  parent_id: account.parent?.id ?? null,
  is_postable: account.is_postable,
  subtype: account.subtype ?? '',
  currency_code: account.currency_code ?? '',
});

export const toAccountBody = (values: AccountValues) => ({
  ...values,
  name_en: orNull(values.name_en),
  name_ar: orNull(values.name_ar),
  account_type: values.account_type as AccountType,
  subtype: orNull(values.subtype) as AccountSubtype | null,
  currency_code: orNull(values.currency_code),
});
