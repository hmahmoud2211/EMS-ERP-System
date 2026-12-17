import { useTranslation } from 'react-i18next';

import { AppTabs, LifecycleBadge, ListItem, ListScreen } from '@/components';
import { DepartmentPicker } from '@/features/organizations';

import { useOrdersScreen } from '../hooks/useOrdersScreen';

/** What employees asked for and a department now does, by what is left to do. */
export function ServiceOrdersScreen() {
  const { t } = useTranslation();
  const { tabs, picker, empty, row, ...list } = useOrdersScreen();
  return (
    <ListScreen
      {...list}
      title={t('employeeServices.orders.title')}
      searchLabel={t('employeeServices.orders.search')}
      keyExtractor={(order) => order.id}
      renderItem={(order) => {
        const { status, ...item } = row(order);
        return <ListItem {...item} trailing={<LifecycleBadge status={status} />} />;
      }}
      header={
        <>
          <AppTabs {...tabs} />
          <DepartmentPicker picker={picker} />
        </>
      }
      empty={{ title: empty, icon: 'clipboard-check-outline' }}
      twoLine
    />
  );
}
