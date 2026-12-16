import { useTranslation } from 'react-i18next';

import { ListScreen, RecordRow } from '@/components';

import { useEmploymentTypesScreen } from '../hooks/useEmploymentTypeScreens';

/** The kinds of contracts the organization uses. */
export function EmploymentTypesScreen() {
  const { t } = useTranslation();
  const screen = useEmploymentTypesScreen();
  return (
    <ListScreen
      title={t('employees.types.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('employees.types.search')}
      keyExtractor={(item) => item.id}
      renderItem={(item) => <RecordRow {...screen.row(item)} />}
      empty={{ title: t('employees.types.empty'), icon: 'file-sign' }}
      create={screen.create}
      twoLine
    />
  );
}
