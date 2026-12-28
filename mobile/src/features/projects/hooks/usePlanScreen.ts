import { useQueryClient } from '@tanstack/react-query';
import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { usePermissions } from '@/permissions';

import { OVER } from '../constants/projectLooks';
import { AFTER_TASK_CHANGE } from './usePlanQueries';
import { projects, VIEW } from './useProjectQueries';

const TABS = ['list', 'board', 'timeline', 'milestones'] as const;
type PlanTab = (typeof TABS)[number];

/** A project's plan (D-136), four ways: its tasks in a list, on a board by status, and over time;
 * and its milestones. */
export function usePlanScreen() {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const queryClient = useQueryClient();
  const { projectId = '' } = useLocalSearchParams<{ projectId: string }>();
  const [tab, setTab] = useState<PlanTab>('list');
  const [status, setStatus] = useState<string | null>(null);
  const allowed = can(VIEW);
  const query = projects.useOne(projectId, allowed);
  const project = query.data;
  const plans = project?.can_plan === true && !OVER.includes(project.status);
  const adds =
    tab === 'milestones'
      ? { label: t('projects.milestones.new'), pathname: ROUTES.newProjectMilestone }
      : { label: t('projects.tasks.new'), pathname: ROUTES.newProjectTask };
  return {
    allowed,
    query,
    project,
    plans,
    tab,
    tabs: {
      tabs: TABS.map((value) => ({ value, label: t(`projects.plans.tabs.${value}`) })),
      value: tab,
      onChange: setTab,
    },
    status: { value: status, onChange: setStatus },
    /** The board shows a status's first ones, and the list all of them. */
    showStatus: (value: string) => {
      setStatus(value);
      setTab('list');
    },
    refresh: () =>
      Promise.all(AFTER_TASK_CHANGE.map((queryKey) => queryClient.invalidateQueries({ queryKey }))),
    create: plans && {
      label: adds.label,
      onPress: () => router.push({ pathname: adds.pathname, params: { projectId } }),
    },
  };
}
