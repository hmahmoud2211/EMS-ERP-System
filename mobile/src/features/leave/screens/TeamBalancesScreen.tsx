import { useTranslation } from 'react-i18next';

import { ListItem, ListScreen } from '@/components';
import { DepartmentPicker } from '@/features/organizations';

import { useTeamBalancesScreen } from '../hooks/useTeamBalancesScreen';

/** The leave balances of everybody the user may see. */
export function TeamBalancesScreen() {
  const { t } = useTranslation();
  const { department, row, ...list } = useTeamBalancesScreen();
  return (
    <ListScreen
      {...list}
      title={t('leave.balances.team')}
      searchLabel={t('leave.balances.search')}
      header={<DepartmentPicker picker={department.picker} />}
      keyExtractor={(item) => item.employee.id}
      renderItem={(item) => <ListItem {...row(item)} person />}
      empty={{ title: t('leave.balances.nobody'), icon: 'scale-balance' }}
      twoLine
    />
  );
}
