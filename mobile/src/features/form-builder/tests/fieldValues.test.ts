import { type ConditionFact, NO_CONDITION } from '@/components';
import { createI18n } from '@/localization/i18n';

import type { FormFieldData } from '../api/formsApi';
import { createFieldSchema, EMPTY_FIELD, EMPTY_OPTION } from '../schemas/fieldSchema';
import { fieldErrorName, withFieldValues } from '../utils/fieldChange';
import { toField, toFieldValues } from '../utils/fieldValues';
import { SECTIONS } from './formFixtures';

const { t } = createI18n('en');
const FACTS: ConditionFact[] = [{ name: 'days', label: 'Days', kind: 'decimal' }];
const NAMES = { label_en: 'Synthetic', label_ar: null, help_en: 'Help', help_ar: null };
const CONDITION = { field: 'days', op: 'gt', value: '3' } as const;
const COMMON = { ...NAMES, required: false, visible_when: CONDITION, required_when: null };
const OPTIONS = [
  { value: 'one', label_en: 'One', label_ar: 'واحد' },
  { value: 'two', label_en: 'Two', label_ar: null },
];
const problems = (values: object) => {
  const result = createFieldSchema(FACTS)(t).safeParse({ ...EMPTY_FIELD, ...values });
  return result.success ? [] : result.error.issues.map((issue) => issue.path.join('.'));
};

describe('a form’s field', () => {
  it.each<FormFieldData>([
    { key: 'a', type: 'text', ...COMMON, max_length: 500, multiline: true },
    { key: 'a', type: 'number', ...COMMON, min: '1', max: '9.5', decimals: 1 },
    {
      key: 'a',
      type: 'currency',
      ...COMMON,
      min: null,
      max: '5000',
      currencies: ['EGP'],
      is_amount: true,
    },
    { key: 'a', type: 'select', ...COMMON, options: OPTIONS, searchable: true },
    { key: 'a', type: 'multi_select', ...COMMON, options: OPTIONS, max_items: 2 },
    { key: 'a', type: 'radio', ...COMMON, options: OPTIONS },
    { key: 'a', type: 'file', ...COMMON, max_files: 3 },
    { key: 'a', type: 'date', ...COMMON },
    { key: 'a', type: 'department', ...COMMON },
  ])('of type $type is sent back as it was', (field) => {
    const values = toFieldValues(field, FACTS);
    expect(problems(values)).toEqual([]);
    expect(toField(field.key, values, FACTS)).toEqual(field);
  });

  it('gives each new choice a key of its own, and keeps the others’', () => {
    const options = [
      { value: 'one', label_en: 'First', label_ar: '' },
      { value: null, label_en: 'One', label_ar: '' },
      { value: null, label_en: '', label_ar: 'ثلاثة' },
    ];
    const values = { ...EMPTY_FIELD, type: 'radio', label_en: 'Pick', options };
    expect(toField('pick', values, FACTS)).toMatchObject({
      options: [{ value: 'one' }, { value: 'one_2' }, { value: 'option_1' }],
    });
  });

  it('takes no key that every request already has, nor another field’s', () => {
    const add = (label_en: string) => {
      const values = { ...EMPTY_FIELD, type: 'date', label_en };
      return withFieldValues(SECTIONS, values, { field: undefined, into: 'travel', facts: [] }).key;
    };
    expect(['Amount', 'Currency code', 'Fare', 'Day'].map(add)).toEqual([
      'amount_2',
      'currency_code_2',
      'fare_2',
      'day',
    ]);
  });

  it('that is always required has no condition for it', () => {
    const condition = { ...NO_CONDITION, match: 'other' as const, other: CONDITION };
    const values = { ...EMPTY_FIELD, type: 'date', required: true, required_when: condition };
    expect(toField('day', values, FACTS)).toMatchObject({ required: true, required_when: null });
  });

  it('needs a type, a label, and only what its type takes', () => {
    expect(problems({})).toEqual(['type', 'label_en']);
    const named = { label_en: 'Synthetic', options: [EMPTY_OPTION] };
    expect(problems({ ...named, type: 'text' })).toEqual([]);
    expect(problems({ ...named, type: 'radio' })).toEqual(['options.0.label_en']);
    expect(problems({ ...named, type: 'currency' })).toEqual(['currencies']);
    expect(problems({ ...named, type: 'number', min: '10', max: '٩' })).toEqual(['max']);
    expect(problems({ ...named, type: 'number', min: 'ten' })).toEqual(['min']);
    // A leftover from a type chosen before doesn't count.
    expect(problems({ ...named, type: 'text', min: '10', max: '9' })).toEqual([]);
  });
});

describe('the API’s errors', () => {
  it('land on the field that is edited, and no other', () => {
    const name = fieldErrorName(SECTIONS, 'fare');
    expect(name('sections.1.fields.0.max')).toBe('max');
    expect(name('sections.1.fields.0.options.2.label_en')).toBe('options.2.label_en');
    expect(name('sections.1.fields.0.visible_when.field')).toBe('visible_when.match');
    expect(name('sections.0.fields.0.max')).toBe('sections.0.fields.0.max');
  });
});
