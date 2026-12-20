import { useCallback, useMemo, useState } from 'react';
import { useWatch } from 'react-hook-form';

import { useReminderOptions } from '@/features/calendar';
import { type ActionHeaders } from '@/hooks/useActionKey';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useTimeZone } from '@/localization';
import { wallTimeOf } from '@/utils/zonedTime';

import { activitiesApi, type ActivityRead } from '../api/crmApi';
import { type ActivityValues, createActivitySchema } from '../schemas/activitySchema';
import {
  type ActivityBody,
  EMPTY_ACTIVITY,
  isPast,
  toActivityBody,
  toActivityValues,
} from '../utils/activityValues';
import { ACTIVITY_ICONS, ACTIVITY_KINDS } from '../utils/looks';
import { useContactOptions } from './useContactOptions';
import { activities, PLAN } from './useCrmQueries';
import { useCustomerSource } from './useCrmSources';
import { useCrmText } from './useCrmText';
import { useOwnerChoice } from './useOwnerChoice';
import { useStartedFrom } from './useStartedFrom';

const FIELDS = Object.keys(EMPTY_ACTIVITY) as (keyof ActivityValues)[];

/** Plans a call, a meeting, or a follow-up, or writes down one that took place. */
export function useActivityFormScreen() {
  const text = useCrmText();
  const timeZone = useTimeZone();
  const from = useStartedFrom();
  const [now] = useState(() => wallTimeOf(new Date().toISOString(), timeZone));
  const started = from !== null;
  const { form, record, editing, screen } = useRecordForm({
    param: 'activityId',
    permissions: { create: PLAN, update: PLAN },
    useRecord: activities.useOne,
    send: {
      create: ({ customer_id: customer, done, fields }: ActivityBody, headers?: ActionHeaders) => {
        const about = from?.body ?? { customer_id: customer };
        return activitiesApi.create({ ...fields, done, ...about }, headers);
      },
      // What it is about stays.
      update: (id, { fields, version }: ActivityBody & { version: number }) =>
        activitiesApi.update(id, { ...fields, version }),
    },
    refresh: [activities.keys.all],
    schema: createActivitySchema,
    empty: useMemo(() => ({ ...EMPTY_ACTIVITY, ...now, has_record: started }), [now, started]),
    toValues: useCallback(
      (activity: ActivityRead) => toActivityValues(activity, timeZone),
      [timeZone],
    ),
    toBody: (values: ActivityValues) => toActivityBody(values, timeZone),
    apiFields: FIELDS,
    titles: {
      create: 'crm.activities.new',
      update: 'crm.activities.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
  const { control } = form;
  const [kind, done, customer, contact] = useWatch({
    control,
    name: ['kind', 'done', 'customer_id', 'contact_id'],
  });
  const about = record
    ? (record.opportunity?.title ?? record.lead?.subject ?? text.named(record.customer))
    : from?.name;
  return {
    screen,
    fields: {
      control,
      kinds: ACTIVITY_KINDS.map((value) => ({
        value,
        label: text.kind(value),
        icon: ACTIVITY_ICONS[value],
      })),
      /** Started from a record, or written down already: what it is about. */
      about: editing || started ? (about ?? '') : null,
      customers: useCustomerSource(),
      /** A contact belongs to one customer. */
      onCustomer: () => form.setValue('contact_id', ''),
      contacts: useContactOptions(from?.customerId ?? customer, contact),
      /** Whether it took place is asked of a new one only: later it is completed, or reopened. */
      asksDone: !editing && kind !== 'note',
      past: isPast({ kind, done }),
      reminders: useReminderOptions(record?.remind_minutes_before),
      owner: useOwnerChoice(PLAN, record?.owner),
    },
  };
}
export type ActivityFieldsProps = ReturnType<typeof useActivityFormScreen>['fields'];
