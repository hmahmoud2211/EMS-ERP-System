import type { TFunction } from 'i18next';
import type { QueryKey } from '@tanstack/react-query';
import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import { type FormScreenProps, useToast } from '@/components';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { useToday } from '@/hooks/useToday';
import { goBack } from '@/navigation/goBack';
import { useApiForm } from '@/validation/useApiForm';

import type { StepLook } from '../constants/projectLooks';
import { createStepSchema, type StepValues } from '../schemas/projectSchemas';

export interface StepFormOptions {
  look: StepLook;
  allowed: boolean;
  /** The record's own query, while it loads. */
  loading: FormScreenProps['loading'];
  /** The version of the record, once it is there. */
  version: number | undefined;
  /** Whether the record may still take the step: its page offers it just then. */
  open: boolean;
  send: (body: { version: number }, headers?: ActionHeaders) => Promise<unknown>;
  refresh: readonly QueryKey[];
  /** What it is a step of: its number and name. */
  name: string;
  /** The first day it may be on: that of the step before. */
  earliest: string | null | undefined;
}

/** A step of a project or a task: the day it happened, today unless another is chosen and never
 * after it, and the reason, as `look` says (D-135, D-136). Shown by `StepFields`. */
export function useStepForm({ look, version, open, refresh, send, ...options }: StepFormOptions) {
  const { t } = useTranslation();
  const toast = useToast();
  const today = useToday();
  const mutation = useStepUpMutation(send, refresh);
  const { form, formError, submitWith, unsaved } = useApiForm<StepValues>({
    schema: useCallback((tr: TFunction) => createStepSchema(tr, look), [look]),
    defaultValues: { on: today, reason: '' },
    apiFields: ['on', 'reason'],
  });
  const save = submitWith(async ({ on, reason }) => {
    if (version === undefined) return;
    await mutation.mutateAsync({
      version,
      ...(look.day ? { on } : {}),
      ...(look.reason ? { reason: reason.trim() } : {}),
    });
    toast(t(look.done));
    goBack();
  }, isStepUpCancelled);
  return {
    screen: {
      title: t(look.label),
      allowed: options.allowed,
      loading: options.loading,
      readOnly: version !== undefined && !open,
      onSave: () => void save(),
      saveLabel: t(look.label),
      saving: mutation.isPending,
      unsaved,
      formError,
    },
    fields: {
      control: form.control,
      look,
      name: options.name,
      earliest: options.earliest ?? undefined,
      today,
    },
  };
}
export type StepFieldsProps = ReturnType<typeof useStepForm>['fields'];
