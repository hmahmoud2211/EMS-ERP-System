import { useTranslation } from 'react-i18next';

import { useListSearch } from '@/hooks/useListSearch';
import { useViewFilter } from '@/hooks/useViewFilter';
import { usePermissions } from '@/permissions';

import { OPEN } from '../constants/taskLooks';
import { ownTasks } from './usePlanQueries';
import { VIEW } from './useProjectQueries';

/** The tasks given to the user, over all their projects: what is left to do, the first due
 * first. */
export function useOwnTasksScreen() {
  const { t } = useTranslation();
  const { can } = usePermissions();
  const allowed = can(VIEW);
  const search = useListSearch();
  const view = useViewFilter(
    t('projects.list.show'),
    [
      { value: 'open', label: t('projects.tasks.open'), filters: { status: OPEN } },
      { value: 'done', label: t('lifecycle.done'), filters: { status: 'done' } },
    ],
    'open',
  );
  return {
    allowed,
    search,
    filter: view.filter,
    filtered: search.filtered || view.filtered,
    clear: () => {
      search.clear();
      view.clear();
    },
    query: ownTasks.useList(search.term, allowed, view.filters),
  };
}
