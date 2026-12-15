import type { Path } from 'react-hook-form';

import type { ConditionFact } from '@/components';
import { orNull } from '@/validation/fields';

import type { FormFieldData, FormSectionData } from '../api/formsApi';
import type { FieldValues } from '../schemas/fieldSchema';
import { toField } from './fieldValues';
import { addField, fieldsOf, newKey, replaceField } from './sections';

/** The form's fields the API may name in its errors, once `fieldErrorName` has renamed them. */
export const FIELD_API_NAMES: Path<FieldValues>[] = [
  'label_en',
  'label_ar',
  'help_en',
  'help_ar',
  'max_length',
  'min',
  'max',
  'currencies',
  'is_amount',
  'max_items',
  'visible_when.match',
  'required_when.match',
];

// The names of the facts every request has, which no field may take.
const RESERVED = ['amount', 'currency_code'];

export interface FieldPlace {
  /** The stored field, when it is edited. */
  field: FormFieldData | undefined;
  /** The section a new one goes in; empty to start a section of its own. */
  into: string;
  facts: readonly ConditionFact[];
}

/** The whole form with a field's values put in their place, and the field's key. */
export function withFieldValues(
  sections: readonly FormSectionData[],
  values: FieldValues,
  { field, into, facts }: FieldPlace,
): { key: string; next: FormSectionData[] } {
  const taken = [...RESERVED, ...fieldsOf(sections).map((each) => each.key)];
  const key = field?.key ?? newKey(values.label_en, 'field', taken);
  const data = toField(key, values, facts);
  if (field) return { key, next: replaceField(sections, data) };
  const keys = sections.map((section) => section.key);
  const started = {
    key: newKey(values.title_en, 'section', keys),
    title_en: orNull(values.title_en),
    title_ar: orNull(values.title_ar),
  };
  return { key, next: addField(sections, data, into || started) };
}

/** The form's field for an error the API names by the field's place in the form. */
export function fieldErrorName(sections: readonly FormSectionData[], key: string) {
  const at = sections.findIndex((section) => section.fields.some((field) => field.key === key));
  const index = sections[at]?.fields.findIndex((field) => field.key === key);
  const prefix = `sections.${at}.fields.${index}.`;
  return (name: string): string => {
    if (!name.startsWith(prefix)) return name;
    const own = name.slice(prefix.length);
    const [first = ''] = own.split('.');
    if (first === 'visible_when' || first === 'required_when') return `${first}.match`;
    return first === 'options' ? own : first;
  };
}
