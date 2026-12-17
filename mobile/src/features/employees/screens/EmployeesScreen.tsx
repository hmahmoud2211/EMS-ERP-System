import { useTranslation } from 'react-i18next';

import { ListItem, ListScreen } from '@/components';

import { EmployeeStatusBadge } from '../components/EmployeeStatusBadge';
import { useEmployeesScreen } from '../hooks/useEmployeesScreen';

/** The employees, by name: HR sees codes and status, everyone else the directory. */
export function EmployeesScreen() {
  const { t } = useTranslation();
  const screen = useEmployeesScreen();
  return (
    <ListScreen
      title={t('modules.employees.title')}
      allowed={screen.allowed}
      query={screen.query}
      search={screen.search}
      searchLabel={screen.searchLabel}
      sort={screen.sort}
      keyExtractor={(row) => row.id}
      renderItem={(row) => (
        <ListItem
          title={row.title}
          subtitle={row.subtitle}
          person
          trailing={row.status && <EmployeeStatusBadge status={row.status} />}
          accessibilityLabel={[
            row.title,
            row.subtitle,
            row.status && t(`employees.status.${row.status}`),
          ]
            .filter(Boolean)
            .join(', ')}
          onPress={row.open}
        />
      )}
      empty={{ title: t('employees.empty'), icon: 'badge-account-horizontal-outline' }}
      create={screen.create}
      twoLine
    />
  );
}
