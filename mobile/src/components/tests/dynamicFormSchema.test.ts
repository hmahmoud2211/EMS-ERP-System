import {
  dynamicApiFields,
  type DynamicFormDefinition,
  dynamicFormSchema,
  initialValues,
  parseFormDefinition,
  toRequestValues,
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

const FILE_FORM = parseFormDefinition({
  sections: [
    {
      key: 's',
      fields: [{ key: 'quotes', type: 'file', label_en: 'Quotes', required: true, max_files: 2 }],
    },
  ],
}) as DynamicFormDefinition;

describe('a file field', () => {
  const stored = [
    { id: 'f-1', file_name: 'one.pdf', size_bytes: 10 },
    { id: 'f-2', file_name: 'two.pdf', size_bytes: 20 },
  ];
  const sending = { key: 'k', fileId: null, name: 'new.pdf', size: 5, state: 'uploading' } as const;
  const message = (quotes: unknown, complete = false) =>
    dynamicFormSchema(t, FILE_FORM, { complete }).safeParse({ values: { quotes } }).error?.issues[0]
      ?.message;

  it('starts from the files the request has, and sends their ids', () => {
    const values = initialValues(FILE_FORM, { quotes: ['f-2'] }, stored);
    expect(values.quotes).toMatchObject([{ fileId: 'f-2', name: 'two.pdf', state: 'done' }]);
    expect(toRequestValues(FILE_FORM, values)).toEqual({ quotes: ['f-2'] });
    expect(toRequestValues(FILE_FORM, { quotes: [] })).toEqual({});
  });

  it('waits for its uploads, even for a draft', () => {
    expect(message([])).toBeUndefined();
    expect(message([], true)).toBe(t('validation.required'));
    expect(message([sending])).toBe(t('validation.uploading'));
    expect(message([{ ...sending, state: 'failed' }])).toBe(t('validation.uploadFailed'));
    const three = ['a', 'b', 'c'].map((id) => ({ ...sending, fileId: id, state: 'done' }));
    expect(message(three)).toBe(t('validation.tooManyFiles', { max: 2 }));
  });
});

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

  it('takes a help text as long as the API does', () => {
    const helped = (help_en: string) =>
      parseFormDefinition({
        sections: [{ key: 's', fields: [{ key: 'a', type: 'date', help_en }] }],
      });
    expect(helped('x'.repeat(500))).not.toBeNull();
    expect(helped('x'.repeat(501))).toBeNull();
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
