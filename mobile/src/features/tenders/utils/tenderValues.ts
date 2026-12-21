import { normalDecimal } from '@/components';
import { plainDecimal } from '@/utils/decimals';
import { instantOf, wallTimeOf } from '@/utils/zonedTime';
import { orNull, toWholeNumber } from '@/validation/fields';

import type { DeadlineRead, TenderRead } from '../api/tendersApi';
import type { DeadlineValues, TenderValues } from '../schemas/tenderSchemas';

/** A day reminder by default: a tender is prepared over days. */
export const EMPTY_TENDER: TenderValues = {
  kind: 'rfq',
  title: '',
  customer_id: null,
  opportunity_id: null,
  reference: '',
  currency_code: '',
  estimated_value: '',
  date: null,
  time: null,
  reminder: '1440',
  needs_technical_offer: true,
  needs_commercial_offer: true,
  owner_user_id: null,
  description: '',
};

/** A tender in the form's fields, its deadline on the user's clock. */
export function toTenderValues(tender: TenderRead, timeZone: string): TenderValues {
  const { date, time } = wallTimeOf(tender.submission_due_at, timeZone);
  return {
    kind: tender.kind,
    title: tender.title,
    customer_id: tender.customer.id,
    opportunity_id: tender.opportunity?.id ?? null,
    reference: tender.reference ?? '',
    currency_code: tender.currency_code,
    estimated_value: tender.estimated_value ? plainDecimal(tender.estimated_value.amount) : '',
    date,
    time,
    // The submission deadline's reminder changes with the deadline itself.
    reminder: '',
    needs_technical_offer: tender.needs_technical_offer,
    needs_commercial_offer: tender.needs_commercial_offer,
    owner_user_id: tender.owner?.id ?? null,
    description: tender.description ?? '',
  };
}

/** `customer_id` and the reminder are what only a new one takes: a tender keeps its issuer. The
 * form has checked that the day and the time are there. */
export function toTenderBody(values: TenderValues, timeZone: string) {
  const wall = { date: values.date ?? '', time: values.time ?? '' };
  return {
    customer_id: values.customer_id ?? '',
    reminder: toWholeNumber(values.reminder),
    fields: {
      kind: values.kind,
      title: values.title,
      opportunity_id: values.opportunity_id,
      reference: orNull(values.reference),
      currency_code: values.currency_code,
      estimated_value: values.estimated_value.trim() ? normalDecimal(values.estimated_value) : null,
      submission_due_at: instantOf(wall, timeZone),
      needs_technical_offer: values.needs_technical_offer,
      needs_commercial_offer: values.needs_commercial_offer,
      // Nobody chosen leaves it to the API: a new one is then its author's.
      ...(values.owner_user_id === null ? {} : { owner_user_id: values.owner_user_id }),
      description: orNull(values.description),
    },
  };
}
export type TenderBody = ReturnType<typeof toTenderBody>;

export const emptyDeadline = (): DeadlineValues => ({
  kind: 'site_visit',
  title: '',
  date: null,
  time: null,
  reminder: '1440',
});

export function toDeadlineValues(deadline: DeadlineRead, timeZone: string): DeadlineValues {
  const { date, time } = wallTimeOf(deadline.due_at, timeZone);
  const minutes = deadline.remind_minutes_before;
  return {
    kind: deadline.kind,
    title: deadline.title ?? '',
    date,
    time,
    reminder: minutes === null ? '' : String(minutes),
  };
}

export function toDeadlineBody(values: DeadlineValues, timeZone: string) {
  const wall = { date: values.date ?? '', time: values.time ?? '' };
  return {
    kind: values.kind,
    title: orNull(values.title),
    due_at: instantOf(wall, timeZone),
    remind_minutes_before: toWholeNumber(values.reminder),
  };
}
