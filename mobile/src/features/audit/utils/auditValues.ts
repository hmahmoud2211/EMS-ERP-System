import { NOT_AVAILABLE } from '@/localization';

export interface ValueRow {
  key: string;
  label: string;
  value: string;
}

/** A recorded value as text: redacted ones stay `[REDACTED]`, as the API sends them. */
export function formatValue(value: unknown): string {
  if (value === null || value === undefined || value === '') return NOT_AVAILABLE;
  if (typeof value === 'string') return value;
  if (typeof value === 'number' || typeof value === 'boolean') return String(value);
  return JSON.stringify(value);
}

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);

/** Each entry of a recorded object, such as an event's details. */
export function valueRows(values: Record<string, unknown> | null | undefined): ValueRow[] {
  return Object.entries(values ?? {}).map(([key, value]) => ({
    key,
    label: key,
    value: formatValue(value),
  }));
}

/**
 * An event's changes (DATABASE_SCHEMA §6: `before`, `after`, or both), field by field as
 * "before → after"; anything else, entry by entry.
 */
export function changeRows(changes: Record<string, unknown> | null | undefined): ValueRow[] {
  if (!changes) return [];
  const before = isRecord(changes.before) ? changes.before : null;
  const after = isRecord(changes.after) ? changes.after : null;
  if (!before && !after) return valueRows(changes);
  const fields = [...new Set([...Object.keys(before ?? {}), ...Object.keys(after ?? {})])];
  return fields.map((field) => {
    const sides = [before && formatValue(before[field]), after && formatValue(after[field])];
    return { key: field, label: field, value: sides.filter((side) => side !== null).join(' → ') };
  });
}
