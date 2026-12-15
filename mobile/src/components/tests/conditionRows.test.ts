import type { Condition } from '../dynamic-form';
import {
  type ConditionFact,
  conditionProblems,
  EMPTY_ROW,
  NO_CONDITION,
  opsOf,
  toCondition,
  toConditionValues,
} from '../condition-editor/conditionRows';

const EGP = { value: 'EGP', label: 'EGP' };
const FACTS: ConditionFact[] = [
  { name: 'amount', label: 'Amount', kind: 'decimal', currencies: [EGP] },
  { name: 'days', label: 'Days', kind: 'decimal' },
  { name: 'city', label: 'City', kind: 'string' },
  { name: 'abroad', label: 'Abroad', kind: 'boolean' },
  {
    name: 'department',
    label: 'Department',
    kind: 'uuid',
    options: [
      { value: 'd1', label: 'Engineering' },
      { value: 'd2', label: 'Finance' },
    ],
  },
  { name: 'person', label: 'Person', kind: 'uuid' },
];
const AMOUNT: Condition = { field: 'amount', op: 'gte', value: '50000', currency: 'EGP' };

describe('condition rows', () => {
  it.each<[string, Condition]>([
    ['one comparison', AMOUNT],
    ['all of several', { all: [AMOUNT, { field: 'abroad', op: 'eq', value: true }] }],
    [
      'any of several',
      {
        any: [
          { field: 'city', op: 'ne', value: 'Cairo' },
          { field: 'department', op: 'in', value: ['d1', 'd2'] },
          { field: 'days', op: 'lt', value: '3' },
        ],
      },
    ],
  ])('show and send back %s unchanged', (_name, condition) => {
    const values = toConditionValues(condition, FACTS);
    expect(values.match).not.toBe('other');
    expect(conditionProblems(values, FACTS)).toEqual([]);
    expect(toCondition(values, FACTS)).toEqual(condition);
  });

  it('tick what one value of a listed fact says', () => {
    const is = toConditionValues({ field: 'department', op: 'eq', value: 'd1' }, FACTS);
    expect(is.rows[0]).toMatchObject({ op: 'in', values: ['d1'] });
    const isNot = toConditionValues({ field: 'department', op: 'ne', value: 'd1' }, FACTS);
    expect(isNot.rows[0]).toMatchObject({ op: 'not_in', values: ['d1'] });
  });

  it.each<[string, Condition]>([
    ['one within another', { all: [AMOUNT, { any: [AMOUNT] }] }],
    ['a negation', { not: AMOUNT }],
    ['an unknown fact', { field: 'weight', op: 'eq', value: '1' }],
    ['a value that is gone', { field: 'department', op: 'in', value: ['d1', 'closed'] }],
    ['a list of typed texts', { field: 'city', op: 'in', value: ['Cairo', 'Giza'] }],
    ['a fact that can only be picked', { field: 'person', op: 'eq', value: 'p1' }],
  ])('keep %s as it is', (_name, condition) => {
    const values = toConditionValues(condition, FACTS);
    expect(values).toMatchObject({ match: 'other', other: condition });
    expect(conditionProblems(values, FACTS)).toEqual([]);
    expect(toCondition(values, FACTS)).toBe(condition);
  });

  it('mean nothing while there is no condition', () => {
    expect(toConditionValues(null, FACTS)).toEqual(NO_CONDITION);
    expect(toCondition(NO_CONDITION, FACTS)).toBeNull();
    expect(conditionProblems(NO_CONDITION, FACTS)).toEqual([]);
  });

  it('send a number in Western digits, and a fixed yes or no', () => {
    const rows = [
      { ...EMPTY_ROW, fact: 'amount', op: 'gt', text: ' ٥٠٠٫٥ ', currency: 'EGP' },
      { ...EMPTY_ROW, fact: 'abroad', op: 'off' },
    ];
    expect(toCondition({ match: 'all', rows, other: null }, FACTS)).toEqual({
      all: [
        { field: 'amount', op: 'gt', value: '500.5', currency: 'EGP' },
        { field: 'abroad', op: 'eq', value: false },
      ],
    });
  });

  it('say what is left to fill in, whatever was typed for another fact', () => {
    const problems = (row: object) =>
      conditionProblems({ match: 'any', rows: [{ ...EMPTY_ROW, ...row }], other: null }, FACTS).map(
        ({ part, reason }) => `${part}: ${reason}`,
      );
    expect(problems({})).toEqual(['fact: missing']);
    expect(problems({ fact: 'amount' })).toEqual([
      'op: missing',
      'text: missing',
      'currency: missing',
    ]);
    expect(problems({ fact: 'days', op: 'lt', text: 'three' })).toEqual(['text: number']);
    // An operator chosen for a number doesn't fit a listed fact.
    expect(problems({ fact: 'department', op: 'lt' })).toEqual(['op: missing', 'values: missing']);
    expect(problems({ fact: 'abroad', op: 'on' })).toEqual([]);
  });

  it('offer no comparison for a fact that can only be picked', () => {
    expect(FACTS.filter((fact) => opsOf(fact).length === 0).map(({ name }) => name)).toEqual([
      'person',
    ]);
  });
});
