import type { TFunction } from 'i18next';
import { z } from 'zod';

import { plainNumber } from '@/utils/plainNumber';

import { currencyField } from './codes';
import { optionalText, orNull, requiredText } from './fields';

/** What a bank account's number is (`AccountNumberType`). */
export const NUMBER_TYPES = ['iban', 'local'] as const;

const ACCOUNT = /^[A-Za-z0-9]{5,34}$/;
const SWIFT = /^[A-Za-z]{6}[A-Za-z0-9]{2}([A-Za-z0-9]{3})?$/;

/** An employee's or a supplier's bank account; only a new one takes its number here. */
export function createBankDetailsSchema(t: TFunction) {
  return z
    .object({
      is_new: z.boolean(),
      bank_name: requiredText(t, 200),
      holder_name: requiredText(t, 200),
      number_type: z.enum(NUMBER_TYPES),
      number: z.string(),
      swift_code: optionalText(t, 11).refine(
        (value) => value === '' || SWIFT.test(value),
        t('bank.swiftInvalid'),
      ),
      currency_code: currencyField(t, { required: false }),
    })
    .superRefine(({ is_new, number }, context) => {
      if (!is_new || ACCOUNT.test(plainNumber(number))) return;
      const missing = number.trim() === '';
      const message = t(missing ? 'validation.required' : 'bank.numberInvalid');
      context.addIssue({ code: 'custom', path: ['number'], message });
    });
}
export type BankDetailsValues = z.infer<ReturnType<typeof createBankDetailsSchema>>;

export const EMPTY_BANK_DETAILS: BankDetailsValues = {
  is_new: true,
  bank_name: '',
  holder_name: '',
  number_type: 'iban',
  number: '',
  swift_code: '',
  currency_code: '',
};

export const toBankDetailsBody = (values: BankDetailsValues) => ({
  bank_name: values.bank_name,
  holder_name: values.holder_name,
  number_type: values.number_type,
  number: plainNumber(values.number),
  swift_code: orNull(values.swift_code),
  currency_code: orNull(values.currency_code),
});
