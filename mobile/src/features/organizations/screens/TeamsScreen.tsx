import { useTranslation } from 'react-i18next';

import { AppText, ListScreen } from '@/components';

import { StructureRow } from '../components/StructureRow';
import { useTeamsScreen } from '../hooks/useTeamsScreen';

/** One department's teams, under its name. */
export function TeamsScreen() {
  const { t } = useTranslation();
  const screen = useTeamsScreen();
  return (
    <ListScreen
      title={t('organizations.teams.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('organizations.teams.search')}
      keyExtractor={(item) => item.id}
      renderItem={(item) => <StructureRow {...screen.row(item)} />}
      empty={{ title: t('organizations.teams.empty'), icon: 'account-group-outline' }}
      create={screen.create}
      header={
        screen.department ? <AppText tone="secondary">{screen.department}</AppText> : undefined
      }
      twoLine
    />
  );
}
