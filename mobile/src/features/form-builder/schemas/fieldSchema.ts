import type { TFunction } from 'i18next';
import { z } from 'zod';

import {
  type ConditionFact,
  conditionField,
  type FieldType,
  NO_CONDITION,
  compareDecimals,
  normalDecimal,
} from '@/components';
import { optionalText, requireOneName, wholeNumber } from '@/validation/fields';

const MAX_OPTIONS = 50;
const MAX_RADIO_OPTIONS = 10;
const CHOICE_TYPES: readonly string[] = ['select', 'multi_select', 'radio'] satisfies FieldType[];

/** Whether a type of field has choices to name. */
export const isChoice = (type: string) => CHOICE_TYPES.includes(type);

const option = (t: TFunction) =>
  z.object({
    /** The key its choice is stored by; none yet for a new one. */
    value: z.string().nullable(),
    label_en: optionalText(t, 200),
    label_ar: optionalText(t, 200),
  });

/** An amount or a number that may stay empty. */
const bound = (t: TFunction) =>
  z
    .string()
    .refine(
      (text) => text.trim() === '' || compareDecimals(normalDecimal(text), '0') !== null,
      t('validation.number'),
    );

/** A form's field, with the settings of every type side by side; only its own type's count. */
export const createFieldSchema = (facts: readonly ConditionFact[]) => (t: TFunction) =>
  z
    .object({
      /** For the first field of a new section. */
      title_en: optionalText(t, 200),
      title_ar: optionalText(t, 200),
      type: z.string().refine((type) => type !== '', t('validation.required')),
      label_en: optionalText(t, 200),
      label_ar: optionalText(t, 200),
      help_en: optionalText(t, 500),
      help_ar: optionalText(t, 500),
      required: z.boolean(),
      max_length: wholeNumber(t, 1, 2000),
      multiline: z.boolean(),
      min: bound(t),
      max: bound(t),
      decimals: wholeNumber(t, 0, 6),
      currencies: z.array(z.string()),
      is_amount: z.boolean(),
      options: z.array(option(t)),
      searchable: z.boolean(),
      max_items: wholeNumber(t, 1, MAX_OPTIONS, { optional: true }),
      max_files: wholeNumber(t, 1, 10),
      visible_when: conditionField(t, facts),
      required_when: conditionField(t, facts),
    })
    .superRefine(requireOneName(t, 'label_en', 'label_ar'))
    .superRefine((values, context) => {
      const issue = (path: string, message: string) =>
        context.addIssue({ code: 'custom', path: [path], message });
      const measured = values.type === 'number' || values.type === 'currency';
      if (measured && values.min !== '' && values.max !== '') {
        const order = compareDecimals(normalDecimal(values.min), normalDecimal(values.max));
        if (order !== null && order > 0) issue('max', t('formBuilder.bounds'));
      }
      if (values.type === 'currency' && values.currencies.length === 0) {
        issue('currencies', t('validation.required'));
      }
      if (!isChoice(values.type)) return;
      values.options.forEach(({ label_en, label_ar }, index) => {
        if (label_en || label_ar) return;
        context.addIssue({
          code: 'custom',
          path: ['options', index, 'label_en'],
          message: t('validation.oneName'),
        });
      });
    });
export type FieldValues = z.infer<ReturnType<ReturnType<typeof createFieldSchema>>>;

/** How many choices a type may have. */
export const maxOptions = (type: string) => (type === 'radio' ? MAX_RADIO_OPTIONS : MAX_OPTIONS);

export const EMPTY_OPTION = { value: null, label_en: '', label_ar: '' };
export const EMPTY_FIELD: FieldValues = {
  title_en: '',
  title_ar: '',
  type: '',
  label_en: '',
  label_ar: '',
  help_en: '',
  help_ar: '',
  required: false,
  max_length: '200',
  multiline: false,
  min: '',
  max: '',
  decimals: '0',
  currencies: [],
  is_amount: false,
  options: [],
  searchable: false,
  max_items: '',
  max_files: '1',
  visible_when: NO_CONDITION,
  required_when: NO_CONDITION,
};
