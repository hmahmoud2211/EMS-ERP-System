import type { TFunction } from 'i18next';
import { z } from 'zod';

import type { DateRangeInput } from '@/components';
import { addDays, instantOf } from '@/utils/zonedTime';
import { orNull } from '@/validation/fields';

import type { DelegationRead } from '../api/approvalsApi';

export interface DelegationValues {
  delegator_user_id: string | null;
  delegate_user_id: string | null;
  days: DateRangeInput;
  /** Empty for every request. */
  request_type_id: string;
}

export const EMPTY_DELEGATION: DelegationValues = {
  delegator_user_id: null,
  delegate_user_id: null,
  days: { start: null, end: null },
  request_type_id: '',
};

/** A delegate and whole days, the last one included (`DelegationCreate`). */
export function createDelegationSchema(
  t: TFunction,
): z.ZodType<DelegationValues, DelegationValues> {
  const required = t('validation.required');
  const day = z.string().nullable();
  return z.object({
    delegator_user_id: z.string().nullable(),
    delegate_user_id: z
      .string()
      .nullable()
      .refine((id) => id !== null, required),
    days: z.object({ start: day, end: day }).superRefine(({ start, end }, context) => {
      if (start === null) context.addIssue({ code: 'custom', path: ['start'], message: required });
      else if (end === null) context.addIssue({ code: 'custom', path: ['end'], message: required });
      else if (end < start) {
        context.addIssue({ code: 'custom', path: ['end'], message: t('validation.dateOrder') });
      }
    }),
    request_type_id: z.string(),
  });
}

/** The days as instants in the user's time zone: from the first day's midnight to the last's. */
export function toDelegationBody(values: DelegationValues, timeZone: string) {
  const { start, end } = values.days;
  const midnight = (date: string) => instantOf({ date, time: '00:00' }, timeZone);
  return {
    delegator_user_id: values.delegator_user_id,
    // The schema has checked these three.
    delegate_user_id: values.delegate_user_id ?? '',
    starts_at: midnight(start ?? ''),
    ends_at: midnight(addDays(end ?? '', 1)),
    request_type_id: orNull(values.request_type_id),
  };
}

/** Where a delegation stands; a revoked one has ended. */
export function delegationStatus(delegation: DelegationRead, now: Date) {
  if (delegation.revoked_at !== null || new Date(delegation.ends_at) <= now) return 'ended';
  return new Date(delegation.starts_at) > now ? 'upcoming' : 'running';
}
