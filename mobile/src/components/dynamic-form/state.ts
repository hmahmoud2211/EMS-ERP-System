import { isUploadList, storedUploads, uploadedIds } from '@/utils/uploads';

import { evaluate, type Facts, factKindOf } from './conditions';
import { normalDecimal } from './decimals';
import { allFields, type DynamicField, type DynamicFormDefinition } from './definition';

/**
 * A dynamic form's values as the form holds them, by field key: text, numbers, and amounts as
 * typed strings; `{ amount, currency }`; `{ start, end }` calendar dates; option values; booleans;
 * record ids; and files as `UploadItem`s. `toRequestValues` turns them into what the API stores
 * (D-090).
 */
export type FormValues = Record<string, unknown>;
export interface MoneyValue {
  amount: string;
  currency: string;
}
export interface RangeValue {
  start: string | null;
  end: string | null;
}

export interface FieldState {
  field: DynamicField;
  visible: boolean;
  required: boolean;
}

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);

/** Whether the field holds nothing yet. An unchecked box counts as empty when it is required. */
export function isEmpty(field: DynamicField, value: unknown): boolean {
  if (value === null || value === undefined) return true;
  if (typeof value === 'string') return value.trim() === '';
  if (Array.isArray(value)) return value.length === 0;
  if (field.type === 'currency') return isRecord(value) && String(value.amount ?? '').trim() === '';
  if (field.type === 'date_range') return isRecord(value) && !value.start && !value.end;
  return value === false;
}

/** The fact a condition tests, from a field's value, if it has one. */
function factOf(field: DynamicField, value: unknown): string | boolean | undefined {
  if (factKindOf(field) === undefined) return undefined;
  if (typeof value === 'boolean') return value;
  return typeof value === 'string' && value.trim() !== '' ? value.trim() : undefined;
}

/**
 * Each field in the form's order: whether it shows, and whether it must be filled in. As on the
 * server, a field shows only when `visible_when` is true, and a hidden field's value is no fact.
 */
export function walkFields(form: DynamicFormDefinition, values: FormValues): FieldState[] {
  const facts: Facts = new Map();
  return allFields(form).map((field) => {
    const holds = (condition: DynamicField['visible_when']) =>
      condition !== null && condition !== undefined && evaluate(condition, facts) === true;
    const visible = field.visible_when == null || holds(field.visible_when);
    const required = visible && (field.required || holds(field.required_when));
    const kind = factKindOf(field);
    const fact = visible ? factOf(field, values[field.key]) : undefined;
    if (kind !== undefined && fact !== undefined) facts.set(field.key, { kind, value: fact });
    return { field, visible, required };
  });
}

export type StoredFile = Parameters<typeof storedUploads>[0][number];

/** The form's starting values: a stored request's, with its files, else each type's empty value. */
export function initialValues(
  form: DynamicFormDefinition,
  stored: FormValues = {},
  files: readonly StoredFile[] = [],
): FormValues {
  return Object.fromEntries(
    allFields(form).map((field) => [field.key, initialValue(field, stored[field.key], files)]),
  );
}

function initialValue(field: DynamicField, value: unknown, files: readonly StoredFile[]): unknown {
  switch (field.type) {
    case 'file': {
      const ids: unknown[] = Array.isArray(value) ? value : [];
      return storedUploads(files.filter((file) => ids.includes(file.id)));
    }
    case 'currency': {
      const money = isRecord(value) ? value : {};
      const currency = typeof money.currency === 'string' ? money.currency : field.currencies?.[0];
      return { amount: String(money.amount ?? ''), currency: currency ?? '' };
    }
    case 'date_range': {
      const range = isRecord(value) ? value : {};
      return { start: range.start ?? null, end: range.end ?? null };
    }
    case 'multi_select':
      return Array.isArray(value) ? value : [];
    case 'checkbox':
    case 'switch':
      return value === true;
    case 'text':
    case 'email':
    case 'phone':
    case 'number':
      return typeof value === 'string' ? value : '';
    default:
      return typeof value === 'string' ? value : null;
  }
}

/** The values to send: visible fields only, trimmed, without the empty ones but off switches. */
export function toRequestValues(form: DynamicFormDefinition, values: FormValues): FormValues {
  const sent: FormValues = {};
  for (const { field, visible } of walkFields(form, values)) {
    const value = values[field.key];
    if (!visible) continue;
    if (field.type === 'checkbox' || field.type === 'switch') {
      sent[field.key] = value === true;
    } else if (!isEmpty(field, value)) {
      sent[field.key] = sendable(field, value);
    }
  }
  return sent;
}

function sendable(field: DynamicField, value: unknown): unknown {
  if (field.type === 'file') return isUploadList(value) ? uploadedIds(value) : [];
  if (field.type === 'number' && typeof value === 'string') return normalDecimal(value);
  if (typeof value === 'string') return value.trim();
  if (field.type === 'currency' && isRecord(value)) {
    return { amount: normalDecimal(String(value.amount ?? '')), currency: value.currency };
  }
  return value;
}
