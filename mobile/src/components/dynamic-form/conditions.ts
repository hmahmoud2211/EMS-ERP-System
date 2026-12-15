import { compareDecimals } from './decimals';
import type { Condition, DynamicField, FieldType } from './definition';

/**
 * The form conditions, `visible_when` and `required_when`, as the server evaluates them
 * (`app/modules/approvals/services/conditions.py`): three-valued, so a comparison with a field
 * that has no value yet is unknown, and unknown neither shows nor requires a field.
 */
export type Truth = boolean | null;
export type FactKind = 'string' | 'decimal' | 'choice' | 'boolean' | 'uuid';

// The field types a condition may test; the others can't be compared.
const FACT_KINDS: Partial<Record<FieldType, FactKind>> = {
  text: 'string',
  email: 'string',
  phone: 'string',
  number: 'decimal',
  select: 'choice',
  radio: 'choice',
  checkbox: 'boolean',
  switch: 'boolean',
  employee: 'uuid',
  department: 'uuid',
};

export function factKindOf(field: DynamicField): FactKind | undefined {
  return FACT_KINDS[field.type];
}

/** Known facts: each tested field's value, as the server stores it, with its kind. */
export type Facts = Map<string, { kind: FactKind; value: string | boolean }>;

export function evaluate(condition: Condition, facts: Facts): Truth {
  if ('all' in condition) {
    const results = condition.all.map((item) => evaluate(item, facts));
    return results.includes(false) ? false : results.includes(null) ? null : true;
  }
  if ('any' in condition) {
    const results = condition.any.map((item) => evaluate(item, facts));
    return results.includes(true) ? true : results.includes(null) ? null : false;
  }
  if ('not' in condition) {
    const inner = evaluate(condition.not, facts);
    return inner === null ? null : !inner;
  }
  const fact = facts.get(condition.field);
  if (fact === undefined || condition.field === 'amount') return null;
  const actual = normal(fact.value, fact.kind);
  if (condition.op === 'in' || condition.op === 'not_in') {
    const values = Array.isArray(condition.value) ? condition.value : [condition.value];
    const found = values.some((item) => compare(actual, normal(item, fact.kind), fact.kind) === 0);
    return condition.op === 'in' ? found : !found;
  }
  const ordered = fact.kind === 'decimal';
  if (Array.isArray(condition.value) || (!ordered && !['eq', 'ne'].includes(condition.op))) {
    return null;
  }
  const order = compare(actual, normal(condition.value, fact.kind), fact.kind);
  if (order === null) return null;
  switch (condition.op) {
    case 'eq':
      return order === 0;
    case 'ne':
      return order !== 0;
    case 'gt':
      return order > 0;
    case 'gte':
      return order >= 0;
    case 'lt':
      return order < 0;
    case 'lte':
      return order <= 0;
    default:
      return null;
  }
}

function normal(value: string | boolean, kind: FactKind): string | boolean {
  if (kind === 'boolean') return value === true;
  if (kind === 'uuid') return String(value).toLowerCase();
  return typeof value === 'string' ? value : String(value);
}

/** The order of two decimals; for other kinds, 0 when equal, else 1 (they aren't ordered). */
function compare(a: string | boolean, b: string | boolean, kind: FactKind): number | null {
  if (kind === 'decimal') return compareDecimals(String(a), String(b));
  return a === b ? 0 : 1;
}
