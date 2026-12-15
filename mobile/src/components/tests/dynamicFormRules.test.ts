import {
  compareDecimals,
  type Condition,
  type DynamicFormDefinition,
  evaluate,
  initialValues,
  normalDecimal,
  parseFormDefinition,
  toRequestValues,
  walkFields,
} from '@/components/dynamic-form';
import type { Facts } from '@/components/dynamic-form/conditions';

const facts: Facts = new Map([
  ['nights', { kind: 'decimal', value: '12.50' }],
  ['trip', { kind: 'choice', value: 'abroad' }],
  ['visa', { kind: 'boolean', value: false }],
  ['backup', { kind: 'uuid', value: '0190A1B2-0000-7000-8000-000000000001' }],
]);
const is = (field: string, op: string, value: string | boolean | string[]): Condition => ({
  field,
  op,
  value,
});

describe('form conditions', () => {
  it('compare each kind as the server does', () => {
    expect(evaluate(is('nights', 'gt', '12.5'), facts)).toBe(false);
    expect(evaluate(is('nights', 'gte', '12.5'), facts)).toBe(true);
    expect(evaluate(is('nights', 'lt', '100'), facts)).toBe(true);
    expect(evaluate(is('trip', 'eq', 'abroad'), facts)).toBe(true);
    expect(evaluate(is('trip', 'ne', 'abroad'), facts)).toBe(false);
    expect(evaluate(is('trip', 'in', ['domestic', 'abroad']), facts)).toBe(true);
    expect(evaluate(is('trip', 'not_in', ['abroad']), facts)).toBe(false);
    expect(evaluate(is('visa', 'eq', false), facts)).toBe(true);
    expect(evaluate(is('backup', 'eq', '0190a1b2-0000-7000-8000-000000000001'), facts)).toBe(true);
  });

  it('are unknown for a field without a value, or an order of what is not a number', () => {
    expect(evaluate(is('purpose', 'eq', 'x'), facts)).toBeNull();
    expect(evaluate(is('trip', 'gt', 'a'), facts)).toBeNull();
    expect(evaluate(is('amount', 'gt', '1'), facts)).toBeNull();
  });

  it('combine with three-valued logic', () => {
    const yes = is('trip', 'eq', 'abroad');
    const no = is('visa', 'eq', true);
    const unknown = is('purpose', 'eq', 'x');
    expect(evaluate({ all: [yes, unknown] }, facts)).toBeNull();
    expect(evaluate({ all: [no, unknown] }, facts)).toBe(false);
    expect(evaluate({ any: [yes, unknown] }, facts)).toBe(true);
    expect(evaluate({ any: [no, unknown] }, facts)).toBeNull();
    expect(evaluate({ not: unknown }, facts)).toBeNull();
    expect(evaluate({ not: no }, facts)).toBe(true);
  });
});

describe('decimals', () => {
  it('are ordered exactly, never as floats', () => {
    expect(compareDecimals('0.1', '0.10')).toBe(0);
    expect(compareDecimals('-0', '0')).toBe(0);
    expect(compareDecimals('9007199254740993', '9007199254740992')).toBe(1);
    expect(compareDecimals('-2.5', '-2.45')).toBe(-1);
    expect(compareDecimals('010', '9.99')).toBe(1);
    expect(compareDecimals('1e3', '1')).toBeNull();
  });

  it('take Arabic-Indic digits and the Arabic decimal separator', () => {
    expect(normalDecimal(' ١٢٫٥ ')).toBe('12.5');
  });
});

const TRIP = parseFormDefinition({
  sections: [
    {
      key: 'trip',
      fields: [
        { key: 'destination', type: 'text', label_en: 'Destination', required: true },
        {
          key: 'trip',
          type: 'radio',
          label_en: 'Trip',
          options: [{ value: 'domestic' }, { value: 'abroad' }],
        },
        {
          key: 'passport',
          type: 'text',
          label_en: 'Passport',
          visible_when: { field: 'trip', op: 'eq', value: 'abroad' },
        },
        { key: 'insured', type: 'switch', label_en: 'Insured' },
        {
          key: 'insurer',
          type: 'text',
          label_en: 'Insurer',
          required_when: { field: 'insured', op: 'eq', value: true },
        },
        { key: 'nights', type: 'number', label_en: 'Nights', decimals: 1 },
        { key: 'budget', type: 'currency', label_en: 'Budget', currencies: ['EGP', 'USD'] },
        { key: 'stay', type: 'date_range', label_en: 'Stay' },
        { key: 'extras', type: 'multi_select', label_en: 'Extras', options: [{ value: 'a' }] },
      ],
    },
  ],
}) as DynamicFormDefinition;

const states = (values: Record<string, unknown>) =>
  Object.fromEntries(
    walkFields(TRIP, values).map(({ field, visible, required }) => [
      field.key,
      [visible, required],
    ]),
  );

describe('the form state', () => {
  it('shows and requires fields as their conditions say', () => {
    const empty = states(initialValues(TRIP));
    expect(empty.passport).toEqual([false, false]);
    expect(empty.insurer).toEqual([true, false]);
    const filled = states({ trip: 'abroad', insured: true });
    expect(filled.passport).toEqual([true, false]);
    expect(filled.insurer).toEqual([true, true]);
    expect(filled.destination).toEqual([true, true]);
  });

  it('starts from each type’s empty value, or a stored request’s', () => {
    expect(initialValues(TRIP)).toEqual({
      destination: '',
      trip: null,
      passport: '',
      insured: false,
      insurer: '',
      nights: '',
      budget: { amount: '', currency: 'EGP' },
      stay: { start: null, end: null },
      extras: [],
    });
    const stored = initialValues(TRIP, { budget: { amount: '10.50', currency: 'USD' } });
    expect(stored.budget).toEqual({ amount: '10.50', currency: 'USD' });
  });

  it('sends visible values only, trimmed and with Western digits', () => {
    const values = {
      ...initialValues(TRIP),
      destination: '  Aswan ',
      trip: 'domestic',
      passport: 'Hidden, never sent',
      nights: '٣٫٥',
      budget: { amount: ' 2500 ', currency: 'USD' },
    };
    expect(toRequestValues(TRIP, values)).toEqual({
      destination: 'Aswan',
      trip: 'domestic',
      insured: false,
      nights: '3.5',
      budget: { amount: '2500', currency: 'USD' },
    });
  });
});
