import { useTranslation } from 'react-i18next';

import { FilterBar, LifecycleBadge, ListGroup, ListItem, ListScreen } from '@/components';

import { useProjectsScreen } from '../hooks/useProjectsScreen';

/** Projects, found by number or name: in planning, under way, completed, or over. */
export function ProjectsScreen() {
  const { t } = useTranslation();
  const screen = useProjectsScreen();
  return (
    <ListScreen
      title={t('projects.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('projects.list.search')}
      sort={screen.sort}
      filtered={screen.filtered}
      onClearFilters={screen.clear}
      header={
        <>
          <ListGroup>
            <ListItem {...screen.ownTasks} icon="clipboard-check-outline" />
          </ListGroup>
          <FilterBar {...screen.filter} />
        </>
      }
      keyExtractor={(project) => project.id}
      renderItem={(project) => {
        const { status, ...row } = screen.row(project);
        return (
          <ListItem
            {...row}
            icon="clipboard-flow-outline"
            trailing={<LifecycleBadge status={status} />}
          />
        );
      }}
      empty={{ title: t('projects.list.empty'), icon: 'clipboard-flow-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
