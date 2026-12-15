import {
  type Condition,
  type ConditionFact,
  type FieldType,
  toCondition,
  toConditionValues,
  normalDecimal,
} from '@/components';
import { orNull, toWholeNumber } from '@/validation/fields';

import type { FormFieldData } from '../api/formsApi';
import { EMPTY_FIELD, type FieldValues } from '../schemas/fieldSchema';
import { newKey } from './sections';

const text = (value: string | number | null | undefined) => (value == null ? '' : String(value));

/** A stored field as its form's values, with its type's own settings. */
export function toFieldValues(field: FormFieldData, facts: readonly ConditionFact[]): FieldValues {
  const values: FieldValues = {
    ...EMPTY_FIELD,
    type: field.type,
    label_en: text(field.label_en),
    label_ar: text(field.label_ar),
    help_en: text(field.help_en),
    help_ar: text(field.help_ar),
    required: field.required ?? false,
    visible_when: toConditionValues(field.visible_when as Condition | null, facts),
    required_when: toConditionValues(field.required_when as Condition | null, facts),
  };
  switch (field.type) {
    case 'text':
      return {
        ...values,
        max_length: text(field.max_length ?? 200),
        multiline: field.multiline ?? false,
      };
    case 'number':
      return {
        ...values,
        min: text(field.min),
        max: text(field.max),
        decimals: text(field.decimals ?? 0),
      };
    case 'currency':
      return {
        ...values,
        min: text(field.min),
        max: text(field.max),
        currencies: field.currencies,
        is_amount: field.is_amount ?? false,
      };
    case 'select':
    case 'multi_select':
    case 'radio':
      return {
        ...values,
        options: field.options.map((option) => ({
          value: option.value,
          label_en: text(option.label_en),
          label_ar: text(option.label_ar),
        })),
        searchable: field.type === 'select' && (field.searchable ?? false),
        max_items: field.type === 'multi_select' ? text(field.max_items) : '',
      };
    case 'file':
      return { ...values, max_files: text(field.max_files ?? 1) };
    default:
      return values;
  }
}

/** Each option with the key its choice is stored by: its own, or a new one from its label. */
function options(values: FieldValues) {
  const taken = values.options.flatMap((option) => (option.value ? [option.value] : []));
  return values.options.map((option) => {
    const value = option.value ?? newKey(option.label_en, 'option', taken);
    taken.push(value);
    return { value, label_en: orNull(option.label_en), label_ar: orNull(option.label_ar) };
  });
}

/** What only this type takes; the API refuses another type's settings. */
function settings(type: FieldType, values: FieldValues): Record<string, unknown> {
  const decimal = (typed: string) => (typed.trim() === '' ? null : normalDecimal(typed));
  const bounds = { min: decimal(values.min), max: decimal(values.max) };
  switch (type) {
    case 'text':
      return { max_length: toWholeNumber(values.max_length), multiline: values.multiline };
    case 'number':
      return { ...bounds, decimals: toWholeNumber(values.decimals) };
    case 'currency':
      return { ...bounds, currencies: values.currencies, is_amount: values.is_amount };
    case 'select':
      return { options: options(values), searchable: values.searchable };
    case 'multi_select':
      return { options: options(values), max_items: toWholeNumber(values.max_items) };
    case 'radio':
      return { options: options(values) };
    case 'file':
      return { max_files: toWholeNumber(values.max_files) };
    default:
      return {};
  }
}

/** The form's values as the API's field. */
export function toField(
  key: string,
  values: FieldValues,
  facts: readonly ConditionFact[],
): FormFieldData {
  const type = values.type as FieldType;
  return {
    key,
    type,
    label_en: orNull(values.label_en),
    label_ar: orNull(values.label_ar),
    help_en: orNull(values.help_en),
    help_ar: orNull(values.help_ar),
    required: values.required,
    visible_when: toCondition(values.visible_when, facts),
    // A field that is always required needs no condition for it.
    required_when: values.required ? null : toCondition(values.required_when, facts),
    ...settings(type, values),
  } as FormFieldData;
}
