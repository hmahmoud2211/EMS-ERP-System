import { storedUploads, uploadedIds } from '@/utils/uploads';
import { orNull } from '@/validation/fields';

import type { LeaveType } from '../api/setUpApi';
import type { LeavePreviewBody, LeaveRequestRead } from '../api/leaveApi';
import type { EntryValues, LeaveValues, SpanValues } from '../schemas/leaveSchemas';
import { halvesOf, partOf } from './leaveDays';

type HalfDayRule = Pick<LeaveType, 'id' | 'allows_half_days'>;

const NOTHING = {
  leave_type_id: null,
  starts_on: null,
  ends_on: null,
  day_part: 'full',
  starts_midday: false,
  ends_midday: false,
  documents: [],
  reason: '',
} satisfies Omit<LeaveValues, 'request_type_id'>;
export const EMPTY_LEAVE: LeaveValues = { ...NOTHING, request_type_id: null };
export const EMPTY_ENTRY: EntryValues = { ...NOTHING, employee_id: null };

/** A returned leave in the form's fields. */
export function toLeaveValues(request: LeaveRequestRead): LeaveValues {
  return {
    leave_type_id: request.leave_type.id,
    starts_on: request.starts_on,
    ends_on: request.ends_on,
    day_part: partOf(request) ?? 'full',
    starts_midday: request.starts_midday,
    ends_midday: request.ends_midday,
    documents: storedUploads(request.confidential?.files ?? []),
    reason: request.confidential?.reason ?? '',
    request_type_id: null,
  };
}

/**
 * Which leave, and when, as the API takes it; null until the form has that much. Half days count
 * only for a type that allows them, whatever was chosen for another type before.
 */
export function spanOf(values: SpanValues, halfDays: boolean) {
  const { leave_type_id: type, starts_on: start, ends_on: end } = values;
  if (!type || !start || !end || end < start) return null;
  const chosen = start === end ? halvesOf(values.day_part) : values;
  return {
    leave_type_id: type,
    starts_on: start,
    ends_on: end,
    starts_midday: halfDays && chosen.starts_midday,
    ends_midday: halfDays && chosen.ends_midday,
  };
}

export function toPreviewBody(
  values: SpanValues & Pick<LeaveValues, 'documents'>,
  halfDays: boolean,
  leaveRequestId: string | null,
): LeavePreviewBody | null {
  const span = spanOf(values, halfDays);
  return (
    span && {
      ...span,
      has_document: uploadedIds(values.documents).length > 0,
      leave_request_id: leaveRequestId,
    }
  );
}

/** A leave as it is sent; the form has checked that it has a type and its days. */
export function toLeaveBody(values: LeaveValues, types: readonly HalfDayRule[]) {
  return {
    ...sentSpan(values, types),
    ...papersOf(values),
    request_type_id: values.request_type_id,
  };
}
export type LeaveBody = ReturnType<typeof toLeaveBody>;

/** The same of somebody else, whom HR enters it for. */
export function toEntryBody(values: EntryValues, types: readonly HalfDayRule[]) {
  return {
    ...sentSpan(values, types),
    employee_id: values.employee_id ?? '',
    reason: values.reason,
    file_ids: uploadedIds(values.documents),
  };
}

export type EntryBody = ReturnType<typeof toEntryBody>;

function sentSpan(values: SpanValues, types: readonly HalfDayRule[]) {
  const type = types.find(({ id }) => id === values.leave_type_id);
  const span = spanOf(values, type?.allows_half_days ?? false);
  if (span === null) throw new Error('The form let an incomplete leave through');
  return span;
}

/** Why, and the documents. */
function papersOf(values: Pick<LeaveValues, 'documents' | 'reason'>) {
  return { reason: orNull(values.reason), file_ids: uploadedIds(values.documents) };
}
