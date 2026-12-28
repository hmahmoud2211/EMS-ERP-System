import type { TFunction } from 'i18next';
import { useLocalSearchParams } from 'expo-router';
import { useCallback } from 'react';
import { useTranslation } from 'react-i18next';

import { useToast } from '@/components';
import { isStepUpCancelled } from '@/hooks/useStepUp';
import { useStepUpMutation } from '@/hooks/useStepUpMutation';
import { useToday } from '@/hooks/useToday';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';
import { useApiForm } from '@/validation/useApiForm';

import { projectsApi } from '../api/projectsApi';
import { PROJECT_STEPS, STEP_LOOKS, stepsAfter } from '../constants/projectLooks';
import { createStepSchema, type StepValues } from '../schemas/projectSchemas';
import { AFTER_PROJECT_CHANGE, projects, UPDATE } from './useProjectQueries';

/**
 * Moves a project on (D-135): the day it started, was completed, closed, or cancelled, and why it
 * is held or cancelled. Days default to today, can't be after it, and follow the step before.
 */
export function useProjectStepScreen() {
  const { t } = useTranslation();
  const toast = useToast();
  const today = useToday();
  const { can } = usePermissions();
  const params = useLocalSearchParams<{ projectId: string; step?: string }>();
  const projectId = params.projectId ?? '';
  const step = PROJECT_STEPS.find((each) => each === params.step) ?? 'start';
  const look = STEP_LOOKS[step];
  const query = projects.useOne(projectId, can(UPDATE));
  const project = query.data;
  const mutation = useStepUpMutation(
    (body: { version: number }, headers) => projectsApi.act(projectId, step, body, headers),
    AFTER_PROJECT_CHANGE,
  );
  const { form, formError, submitWith, unsaved } = useApiForm<StepValues>({
    schema: useCallback((tr: TFunction) => createStepSchema(tr, step), [step]),
    defaultValues: { on: today, reason: '' },
    apiFields: ['on', 'reason'],
  });
  const save = submitWith(async ({ on, reason }) => {
    if (!project) return;
    await mutation.mutateAsync({
      version: project.version,
      ...(look.day ? { on } : {}),
      ...(look.reason ? { reason: reason.trim() } : {}),
    });
    toast(t(look.done));
    goBack();
  }, isStepUpCancelled);
  return {
    screen: {
      title: t(look.label),
      allowed: can(UPDATE) && project?.can_update !== false,
      loading: project ? null : query,
      // Only while the step is still open: the page offers it just then.
      readOnly: project !== undefined && !stepsAfter(project.status).includes(step),
      onSave: () => void save(),
      saveLabel: t(look.label),
      saving: mutation.isPending,
      unsaved,
      formError,
    },
    control: form.control,
    step,
    look,
    name: project ? `${project.number} · ${project.name}` : '',
    earliest: (step === 'close' ? project?.completed_on : project?.started_on) ?? undefined,
    today,
  };
}
