import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordAction } from '@/hooks/useRecordAction';
import { goBack } from '@/navigation/goBack';
import { usePermissions } from '@/permissions';

import { type ProjectRead, projectsApi } from '../api/projectsApi';
import { OVER, STEP_LOOKS, stepsAfter } from '../constants/projectLooks';
import { AFTER_PROJECT_CHANGE } from './useProjectQueries';

/**
 * What the user may do with a project (D-135): change its details until it is over, move it on,
 * open the contract it carries out, and delete one still in planning. The API says which of them
 * are theirs (`can_update`, `can_delete`).
 */
export function useProjectActions(project: ProjectRead | undefined): ActionItem[] {
  const { t } = useTranslation();
  const { can, moduleOn } = usePermissions();
  const { run } = useRecordAction(
    ({ id, version }: { id: string; version: number }, headers) =>
      projectsApi.act(id, 'resume', { version }, headers),
    AFTER_PROJECT_CHANGE,
  );
  const removing = useDeleteAction({
    send: projectsApi.remove,
    refresh: AFTER_PROJECT_CHANGE,
    record: project?.can_delete ? project : null,
    name: project?.number ?? '',
    message: t('projects.deleteMessage'),
    onDeleted: () => goBack(ROUTES.projects),
  });
  if (!project) return [];
  const { id, version, status, contract } = project;
  const params = { projectId: id };
  const items: ActionItem[] = [];
  if (project.can_update && !OVER.includes(status)) {
    items.push({
      key: 'edit',
      label: t('projects.actions.edit'),
      icon: 'pencil-outline',
      onPress: () => router.push({ pathname: ROUTES.editProject, params }),
    });
  }
  if (project.can_update && status === 'on_hold') {
    items.push({
      key: 'resume',
      label: t('projects.actions.resume'),
      icon: 'play-circle-outline',
      onPress: () => void run({ send: { id, version }, done: t('projects.done.resumed') }),
    });
  }
  for (const step of project.can_update ? stepsAfter(status) : []) {
    items.push({
      key: step,
      label: t(STEP_LOOKS[step].label),
      icon: STEP_LOOKS[step].icon,
      destructive: step === 'cancel',
      onPress: () => router.push({ pathname: ROUTES.projectStep, params: { ...params, step } }),
    });
  }
  if (contract && moduleOn('contracts') && can('contracts.view')) {
    items.push({
      key: 'contract',
      label: t('projects.actions.contract'),
      icon: 'file-certificate-outline',
      onPress: () =>
        router.push({ pathname: ROUTES.customerContract, params: { contractId: contract.id } }),
    });
  }
  // What takes something away goes last.
  const last = (item: ActionItem) => Number(item.destructive === true);
  return [...items.sort((a, b) => last(a) - last(b)), ...removing];
}
