import {
  dynamicApiFields,
  type DynamicFormDefinition,
  dynamicFormSchema,
  initialValues,
  parseFormDefinition,
} from '@/components/dynamic-form';
import { createI18n } from '@/localization/i18n';

const { t } = createI18n('en');

const FORM = parseFormDefinition({
  sections: [
    {
      key: 'details',
      title_en: 'Details',
      fields: [
        { key: 'purpose', type: 'text', label_en: 'Purpose', required: true, max_length: 10 },
        { key: 'contact', type: 'email', label_en: 'Contact' },
        { key: 'nights', type: 'number', label_en: 'Nights', min: '1', max: 30, decimals: 0 },
        {
          key: 'budget',
          type: 'currency',
          label_en: 'Budget',
          currencies: ['EGP'],
          min: '100',
          required: true,
        },
        { key: 'stay', type: 'date_range', label_en: 'Stay', required: true },
        {
          key: 'extras',
          type: 'multi_select',
          label_en: 'Extras',
          options: [{ value: 'a' }, { value: 'b' }],
          max_items: 1,
        },
        { key: 'agree', type: 'checkbox', label_en: 'I agree', required: true },
      ],
    },
  ],
}) as DynamicFormDefinition;

const problems = (values: Record<string, unknown>, complete: boolean) => {
  const result = dynamicFormSchema(t, FORM, { complete }).safeParse({
    values: { ...initialValues(FORM), ...values },
  });
  return Object.fromEntries(
    (result.error?.issues ?? []).map((issue) => [issue.path.join('.'), issue.message]),
  );
};

describe('a form definition from the server', () => {
  it('keeps the allowlisted fields and leaves out unknown types', () => {
    const form = parseFormDefinition({
      sections: [
        {
          key: 's',
          fields: [
            { key: 'kept', type: 'text', label_en: 'Kept' },
            { key: 'secret', type: 'password', label_en: 'Never rendered' },
            { key: 'code', type: 'javascript', label_en: 'Never run' },
          ],
        },
      ],
    });
    expect(form?.sections[0]?.fields.map((field) => field.key)).toEqual(['kept']);
  });

  it('is refused whole when it does not fit the form language', () => {
    expect(parseFormDefinition({ sections: [{ key: 'Bad Key', fields: [] }] })).toBeNull();
    expect(parseFormDefinition({ sections: 'none' })).toBeNull();
    const badCondition = { field: 'x', op: 'matches', value: '.*' };
    const field = { key: 'x', type: 'text', label_en: 'X', visible_when: badCondition };
    expect(parseFormDefinition({ sections: [{ key: 's', fields: [field] }] })).toBeNull();
  });
});

describe('the dynamic form schema', () => {
  it('lets a draft stay incomplete, but not malformed', () => {
    expect(problems({}, false)).toEqual({});
    expect(problems({ contact: 'not-an-email', nights: '1.5' }, false)).toEqual({
      'values.contact': 'Enter an email address, such as name@example.com.',
      'values.nights': 'Use at most 0 decimal places.',
    });
  });

  it('needs every required field to submit, each part where it belongs', () => {
    expect(problems({}, true)).toEqual({
      'values.purpose': 'Fill in this field.',
      'values.budget.amount': 'Fill in this field.',
      'values.stay.start': 'Fill in this field.',
      'values.agree': 'Tick this box to go on.',
    });
  });

  it('checks each type’s values as the server does', () => {
    const values = {
      purpose: 'Far too long',
      nights: '31',
      budget: { amount: '99.5', currency: 'EGP' },
      stay: { start: '2026-03-02', end: '2026-03-01' },
      extras: ['a', 'b'],
      agree: true,
    };
    expect(problems(values, true)).toEqual({
      'values.purpose': 'Use at most 10 characters.',
      'values.nights': 'Enter 30 or less.',
      'values.budget.amount': 'Enter 100 or more.',
      'values.stay.end': "The end can't be before the start.",
      'values.extras': 'Choose at most 1.',
    });
    const wrong = { budget: { amount: 'lots', currency: 'USD' }, stay: { start: '2026-03-02' } };
    expect(problems(wrong, false)).toEqual({
      'values.budget.currency': 'Choose one of the options.',
      'values.stay.end': 'Fill in this field.',
    });
  });

  it('names every field error the API may send', () => {
    expect(dynamicApiFields(FORM)).toEqual([
      'values.purpose',
      'values.contact',
      'values.nights',
      'values.budget',
      'values.budget.amount',
      'values.budget.currency',
      'values.stay',
      'values.stay.start',
      'values.stay.end',
      'values.extras',
      'values.agree',
    ]);
  });
});
