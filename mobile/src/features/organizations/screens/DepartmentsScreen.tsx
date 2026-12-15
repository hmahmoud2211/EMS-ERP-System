import { useTranslation } from 'react-i18next';

import { ListScreen } from '@/components';

import { DepartmentTreeRow } from '../components/DepartmentTreeRow';
import { useDepartmentsScreen } from '../hooks/useDepartmentsScreen';

/** The departments as an outline: each under its parent, collapsible. */
export function DepartmentsScreen() {
  const { t } = useTranslation();
  const screen = useDepartmentsScreen();
  return (
    <ListScreen
      title={t('organizations.departments.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={t('organizations.departments.search')}
      keyExtractor={(row) => row.department.id}
      renderItem={(row) => <DepartmentTreeRow {...screen.row(row)} />}
      empty={{ title: t('organizations.departments.empty'), icon: 'sitemap-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
