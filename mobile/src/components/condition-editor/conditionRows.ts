import { compareDecimals, normalDecimal } from '../dynamic-form/decimals';
import type { FactKind } from '../dynamic-form/conditions';
import type { Condition } from '../dynamic-form/definition';
import type { SelectOption } from '../SelectField';

/** Something a condition may test: a request's amount, or an earlier field of a form. */
export interface ConditionFact {
  /** As the condition names it. */
  name: string;
  /** Translated. */
  label: string;
  kind: FactKind;
  /** What it may be, to tick; without them its value is typed. */
  options?: readonly SelectOption[];
  /** For an amount: the currencies it may be compared in. */
  currencies?: readonly SelectOption[];
}

/** How a row compares: the API's operators, and `on` or `off` for a yes-or-no fact. */
export const CONDITION_OPS = [
  'gte',
  'gt',
  'lte',
  'lt',
  'eq',
  'ne',
  'in',
  'not_in',
  'on',
  'off',
] as const;
export type ConditionOp = (typeof CONDITION_OPS)[number];

/** One comparison as the form holds it; which of `text` and `values` counts depends on the fact. */
export interface ConditionRow {
  fact: string | null;
  op: string | null;
  text: string;
  currency: string | null;
  values: string[];
}

/** `other`: a condition the rows can't show, such as one within another, kept as it is. */
export type ConditionMatch = 'always' | 'all' | 'any' | 'other';

export interface ConditionValues {
  match: ConditionMatch;
  /** Never empty, so choosing `all` or `any` shows a row to fill in. */
  rows: ConditionRow[];
  other: Condition | null;
}

export const MAX_CONDITION_ROWS = 10;
export const EMPTY_ROW: ConditionRow = {
  fact: null,
  op: null,
  text: '',
  currency: null,
  values: [],
};
export const NO_CONDITION: ConditionValues = { match: 'always', rows: [EMPTY_ROW], other: null };

/** The comparisons that fit a fact; none when it can't be chosen here. */
export function opsOf(fact: ConditionFact): readonly ConditionOp[] {
  if (fact.kind === 'boolean') return ['on', 'off'];
  if (fact.options) return ['in', 'not_in'];
  if (fact.kind === 'decimal') return ['gte', 'gt', 'lte', 'lt', 'eq', 'ne'];
  return fact.kind === 'string' ? ['eq', 'ne'] : [];
}

const LISTED: Partial<Record<string, ConditionOp>> = {
  eq: 'in',
  in: 'in',
  ne: 'not_in',
  not_in: 'not_in',
};

/** A comparison as a row, or null when this editor can't show it without losing something. */
function toRow(condition: Condition, facts: readonly ConditionFact[]): ConditionRow | null {
  if (!('field' in condition)) return null;
  const fact = facts.find((each) => each.name === condition.field);
  if (!fact) return null;
  const { op, value } = condition;
  const row = { ...EMPTY_ROW, fact: fact.name };
  if (fact.kind === 'boolean') {
    return typeof value === 'boolean' && op === 'eq' ? { ...row, op: value ? 'on' : 'off' } : null;
  }
  if (typeof value === 'boolean') return null;
  if (fact.options) {
    const { options } = fact;
    const values = typeof value === 'string' ? [value] : value;
    const known = values.every((each) => options.some((option) => option.value === each));
    const listed = LISTED[op];
    return known && listed ? { ...row, op: listed, values } : null;
  }
  if (typeof value !== 'string' || !opsOf(fact).some((each) => each === op)) return null;
  return { ...row, op, text: value, currency: condition.currency ?? null };
}

/** A stored condition as the form's values. */
export function toConditionValues(
  condition: Condition | null | undefined,
  facts: readonly ConditionFact[],
): ConditionValues {
  if (!condition) return NO_CONDITION;
  const [match, parts] =
    'all' in condition
      ? (['all', condition.all] as const)
      : 'any' in condition
        ? (['any', condition.any] as const)
        : (['all', [condition]] as const);
  const rows = parts.map((part) => toRow(part, facts));
  const shown = rows.filter((row) => row !== null);
  if (shown.length < rows.length) return { match: 'other', rows: [EMPTY_ROW], other: condition };
  return { match, rows: shown, other: null };
}

function toComparison(row: ConditionRow, facts: readonly ConditionFact[]): Condition {
  const fact = facts.find((each) => each.name === row.fact);
  const field = row.fact ?? '';
  const op = row.op ?? '';
  if (fact?.kind === 'boolean') return { field, op: 'eq', value: op === 'on' };
  if (fact?.options) return { field, op, value: row.values };
  const value = fact?.kind === 'decimal' ? normalDecimal(row.text) : row.text.trim();
  return { field, op, value, ...(fact?.currencies && { currency: row.currency }) };
}

/** The form's values as the API's condition, or null for always. */
export function toCondition(
  { match, rows, other }: ConditionValues,
  facts: readonly ConditionFact[],
): Condition | null {
  if (match === 'always') return null;
  if (match === 'other') return other;
  const parts = rows.map((row) => toComparison(row, facts));
  const [only] = parts;
  if (parts.length === 1 && only) return only;
  return match === 'all' ? { all: parts } : { any: parts };
}

export type ConditionPart = 'fact' | 'op' | 'text' | 'currency' | 'values';
export interface ConditionProblem {
  row: number;
  part: ConditionPart;
  /** Nothing there, or a number that isn't one. */
  reason: 'missing' | 'number';
}

/** What is left to fill in, or to correct. */
export function conditionProblems(
  { match, rows }: ConditionValues,
  facts: readonly ConditionFact[],
): ConditionProblem[] {
  if (match !== 'all' && match !== 'any') return [];
  return rows.flatMap((row, index): ConditionProblem[] => {
    const missing = (part: ConditionPart) => ({ row: index, part, reason: 'missing' as const });
    const fact = facts.find((each) => each.name === row.fact);
    if (!fact) return [missing('fact')];
    const found: ConditionProblem[] = [];
    if (!opsOf(fact).some((op) => op === row.op)) found.push(missing('op'));
    if (fact.kind === 'boolean') return found;
    if (fact.options) return row.values.length > 0 ? found : [...found, missing('values')];
    if (row.text.trim() === '') found.push(missing('text'));
    else if (fact.kind === 'decimal' && compareDecimals(normalDecimal(row.text), '0') === null) {
      found.push({ row: index, part: 'text', reason: 'number' });
    }
    if (fact.currencies && !row.currency) found.push(missing('currency'));
    return found;
  });
}
