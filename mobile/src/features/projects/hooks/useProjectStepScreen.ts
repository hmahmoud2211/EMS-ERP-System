import { useLocalSearchParams } from 'expo-router';

import { usePermissions } from '@/permissions';

import { projectsApi } from '../api/projectsApi';
import { PROJECT_STEPS, STEP_LOOKS, stepsAfter } from '../constants/projectLooks';
import { AFTER_PROJECT_CHANGE, projects, UPDATE } from './useProjectQueries';
import { useStepForm } from './useStepForm';

/** Moves a project on (D-135): the day it started, was completed, closed, or cancelled, and why
 * it is held or cancelled. */
export function useProjectStepScreen() {
  const { can } = usePermissions();
  const params = useLocalSearchParams<{ projectId: string; step?: string }>();
  const projectId = params.projectId ?? '';
  const step = PROJECT_STEPS.find((each) => each === params.step) ?? 'start';
  const query = projects.useOne(projectId, can(UPDATE));
  const project = query.data;
  return useStepForm({
    look: STEP_LOOKS[step],
    allowed: can(UPDATE) && project?.can_update !== false,
    loading: project ? null : query,
    version: project?.version,
    open: project !== undefined && stepsAfter(project.status).includes(step),
    send: (body, headers) => projectsApi.act(projectId, step, body, headers),
    refresh: AFTER_PROJECT_CHANGE,
    name: project ? `${project.number} · ${project.name}` : '',
    earliest: step === 'close' ? project?.completed_on : project?.started_on,
  });
}
