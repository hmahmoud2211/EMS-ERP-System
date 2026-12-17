import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { type SelectOption, useToast } from '@/components';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { useTimeZone } from '@/localization';
import { withRenamedFields } from '@/validation/renameApiFields';
import { useApiForm } from '@/validation/useApiForm';

import type { AttendanceDay } from '../api/attendanceApi';
import type { CorrectedStay, CorrectionRead } from '../api/requestsApi';
import {
  CORRECTION_API_NAMES,
  correctionField,
  type CorrectionValues,
  createCorrectionSchema,
} from '../schemas/requestSchemas';
import { toCorrectedStays } from '../utils/requestValues';
import { AFTER_REQUEST_CHANGE } from './useAttendanceQueries';

export interface CorrectionBody {
  stays: CorrectedStay[];
  reason: string;
  request_type_id: string | null;
}

export interface CorrectionFormOptions {
  /** Translated, as is `date`. */
  title: string;
  date: string;
  day: AttendanceDay;
  today: string;
  /** Whose day it is, when it isn't one's own. */
  employee: string | null;
  initial: CorrectionValues;
  types: readonly SelectOption[];
  send: (body: CorrectionBody, headers: ActionHeaders) => Promise<CorrectionRead>;
  /** Translated: what it says once it is sent, such as "Sent for approval". */
  sent: string;
  onSent: (saved: CorrectionRead) => void;
}

/** Sending what a day should have: a new correction, a returned one again, or HR's own entry. */
export function useCorrectionForm(options: CorrectionFormOptions) {
  const { t } = useTranslation();
  const toast = useToast();
  const timeZone = useTimeZone();
  // What it began with. A refresh in between doesn't take the place of what they typed.
  const [initial] = useState(options.initial);
  const mutation = useStepUpMutation(options.send, AFTER_REQUEST_CHANGE);
  const { form, formError, submitWith, unsaved } = useApiForm<CorrectionValues>({
    schema: createCorrectionSchema,
    defaultValues: initial,
    apiFields: CORRECTION_API_NAMES,
  });
  const submit = submitWith(async ({ stays, reason, request_type_id }) => {
    const body = { stays: toCorrectedStays(stays, options.day, timeZone), reason, request_type_id };
    // Of a time the API only says that it is out of range: here what that means.
    const saved = await withRenamedFields(
      mutation.mutateAsync(body),
      correctionField,
      ({ code, field, message }) =>
        code === 'out_of_range' && field.startsWith('stays.')
          ? t('attendance.corrections.outOfRange')
          : message,
    );
    toast(options.sent);
    options.onSent(saved);
  }, isStepUpCancelled);
  return {
    control: form.control,
    setValue: form.setValue,
    screen: {
      title: options.title,
      allowed: true,
      onSave: () => void submit(),
      saveLabel: options.employee === null ? t('approvals.records.send') : undefined,
      saving: mutation.isPending,
      unsaved,
      formError,
    },
  };
}
