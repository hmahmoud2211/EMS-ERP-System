import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useListSearch } from '@/hooks/useListSearch';
import { useListSort } from '@/hooks/useListSort';
import { useSessionSummary } from '@/hooks/useSessionSummary';
import { useViewFilter } from '@/hooks/useViewFilter';
import { joinDetails } from '@/localization';
import { usePermissions } from '@/permissions';

import type { ProjectListItem } from '../api/projectsApi';
import { CREATE, projects, VIEW } from './useProjectQueries';
import { useProjectText } from './useProjectText';

/** The projects that the user sees (D-135): everybody's, or those they manage or work on. The
 * newest first. */
export function useProjectsScreen() {
  const { t } = useTranslation();
  const text = useProjectText();
  const { can } = usePermissions();
  const userId = useSessionSummary()?.userId ?? '';
  const allowed = can(VIEW);
  const search = useListSearch();
  const view = useViewFilter(t('projects.list.show'), [
    { value: 'mine', label: t('projects.list.mine'), filters: { manager_user_id: userId } },
    { value: 'planning', label: t('lifecycle.planning'), filters: { status: 'planning' } },
    {
      value: 'under_way',
      label: t('projects.list.underWay'),
      filters: { status: ['active', 'on_hold'] },
    },
    { value: 'completed', label: t('lifecycle.completed'), filters: { status: 'completed' } },
    {
      value: 'over',
      label: t('projects.list.over'),
      filters: { status: ['closed', 'cancelled'] },
    },
  ]);
  const { sort, filters } = useListSort([
    { key: 'newest', label: 'sort.newest' },
    { key: 'name', label: 'sort.name', sort: 'name' },
    { key: 'number', label: 'sort.number', sort: '-number' },
    { key: 'due', label: 'sort.due', sort: 'due_on' },
  ]);
  const due = (project: ProjectListItem) => {
    const day = text.day(project.due_on);
    if (!day) return null;
    return t(project.overdue ? 'projects.list.late' : 'projects.list.due', { day });
  };
  return {
    allowed,
    search,
    filter: view.filter,
    filtered: search.filtered || view.filtered,
    clear: () => {
      search.clear();
      view.clear();
    },
    sort,
    query: projects.useList(search.term, allowed, { ...view.filters, ...filters }),
    row: (project: ProjectListItem) => ({
      title: project.name,
      subtitle: joinDetails([project.number, text.customer(project.customer)]),
      meta: joinDetails([
        t('projects.list.progress', { percent: text.percent(project.completion_percent) }),
        due(project),
      ]),
      status: project.status,
      onPress: () => router.push({ pathname: ROUTES.project, params: { projectId: project.id } }),
    }),
    ownTasks: {
      title: t('projects.tasks.mine'),
      onPress: () => router.push(ROUTES.ownProjectTasks),
    },
    create: can(CREATE)
      ? { label: t('projects.new'), onPress: () => router.push(ROUTES.newProject) }
      : null,
  };
}
