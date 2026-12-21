import { useLocalSearchParams } from 'expo-router';
import { useCallback } from 'react';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import { useReminderOptions } from '@/features/calendar';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useTimeZone } from '@/localization';
import { goBack } from '@/navigation/goBack';

import { type DeadlineRead, tendersApi } from '../api/tendersApi';
import { ADDED_KINDS, DEADLINE_LOOKS } from '../constants/tenderLooks';
import { createDeadlineSchema, type DeadlineValues } from '../schemas/tenderSchemas';
import { emptyDeadline, toDeadlineBody, toDeadlineValues } from '../utils/tenderValues';
import { AFTER_TENDER_CHANGE, UPDATE, useDeadlineQuery } from './useTenderQueries';

type Body = ReturnType<typeof toDeadlineBody>;
const FIELDS: (keyof DeadlineValues)[] = ['kind', 'title', 'date', 'time', 'reminder'];

/** A date the tender is held to, or one of its deadlines: the submission deadline keeps its kind
 * and stays, and moves the tender's. */
export function useDeadlineFormScreen() {
  const { t } = useTranslation();
  const timeZone = useTimeZone();
  const { tenderId = '' } = useLocalSearchParams<{ tenderId: string }>();
  const { form, record, screen } = useRecordForm({
    param: 'deadlineId',
    permissions: { create: UPDATE, update: UPDATE },
    useRecord: (id, enabled) => useDeadlineQuery(tenderId, id, enabled),
    send: {
      create: (body: Body) => tendersApi.addDeadline(tenderId, body),
      update: (id: string, body: Body & { version: number }) =>
        tendersApi.changeDeadline(tenderId, id, body),
    },
    refresh: AFTER_TENDER_CHANGE,
    schema: createDeadlineSchema,
    empty: emptyDeadline(),
    toValues: useCallback(
      (deadline: DeadlineRead) => toDeadlineValues(deadline, timeZone),
      [timeZone],
    ),
    toBody: (values: DeadlineValues) => toDeadlineBody(values, timeZone),
    apiFields: FIELDS,
    titles: {
      create: 'tenders.deadlines.new',
      update: 'tenders.deadlines.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
  const submission = record?.kind === 'submission';
  const actions = useDeleteAction({
    send: (id) => tendersApi.removeDeadline(tenderId, id),
    refresh: AFTER_TENDER_CHANGE,
    record: submission ? null : record,
    name: record ? (record.title ?? t(DEADLINE_LOOKS[record.kind].label)) : '',
    message: t('tenders.deadlines.deleteMessage'),
    onDeleted: () => goBack(),
  });
  return {
    screen: { ...screen, actions },
    control: form.control,
    kind: useWatch({ control: form.control, name: 'kind' }),
    /** The submission deadline is named by its kind alone. */
    kindLabel: submission ? t(DEADLINE_LOOKS.submission.label) : null,
    kinds: ADDED_KINDS.map((kind) => ({ value: kind, label: t(DEADLINE_LOOKS[kind].label) })),
    reminders: useReminderOptions(record?.remind_minutes_before),
  };
}
