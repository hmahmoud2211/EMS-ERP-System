import { useTranslation } from 'react-i18next';

import { ListScreen, RecordRow } from '@/components';

import { useSkillsScreen } from '../hooks/useSkillScreens';

/** The skills and specializations HR records choose from. */
export function SkillsScreen() {
  const { t } = useTranslation();
  const screen = useSkillsScreen();
  return (
    <ListScreen
      title={t('employees.skillList.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('employees.types.search')}
      keyExtractor={(item) => item.id}
      renderItem={(item) => <RecordRow {...screen.row(item)} />}
      empty={{ title: t('employees.skillList.empty'), icon: 'star-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
