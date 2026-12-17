import { useTranslation } from 'react-i18next';

import {
  FilterBar,
  LifecycleBadge,
  ListItem,
  ListScreen,
  PeriodSwitcher,
  StatusBadge,
} from '@/components';
import { DepartmentPicker } from '@/features/organizations';

import { useBoardScreen } from '../hooks/useBoardScreen';

/** Who sent the sheet of a week, and who didn't. */
export function BoardScreen() {
  const { t } = useTranslation();
  const { week, department, missing, row, ...list } = useBoardScreen();
  return (
    <ListScreen
      {...list}
      title={t('timesheets.board.title')}
      searchLabel={t('timesheets.board.search')}
      header={
        <>
          <PeriodSwitcher
            {...week}
            previousLabel={t('timesheets.week.previous')}
            nextLabel={t('timesheets.week.next')}
          />
          <DepartmentPicker picker={department.picker} />
          <FilterBar {...missing} />
        </>
      }
      keyExtractor={(item) => item.employee.id}
      renderItem={(item) => {
        const { status, ...texts } = row(item);
        return (
          <ListItem
            {...texts}
            person
            trailing={
              status ? (
                <LifecycleBadge status={status} />
              ) : (
                <StatusBadge label={t('timesheets.board.notSent')} tone="neutral" />
              )
            }
          />
        );
      }}
      empty={{ title: t('timesheets.board.empty'), icon: 'clipboard-text-clock-outline' }}
      twoLine
    />
  );
}
