import { useTranslation } from 'react-i18next';

import { ListItem, ListScreen, PeriodSwitcher } from '@/components';
import { DepartmentPicker } from '@/features/organizations';

import { useReportScreen } from '../hooks/useReportScreen';

/** What a month came to for each employee: their days, hours, lateness, and overtime. */
export function ReportScreen() {
  const { t } = useTranslation();
  const { month, department, row, ...list } = useReportScreen();
  return (
    <ListScreen
      {...list}
      title={t('attendance.report.title')}
      searchLabel={t('attendance.board.search')}
      header={
        <>
          <PeriodSwitcher
            {...month}
            previousLabel={t('calendar.previousMonth')}
            nextLabel={t('calendar.nextMonth')}
          />
          <DepartmentPicker picker={department.picker} />
        </>
      }
      keyExtractor={(item) => item.employee.id}
      renderItem={(item) => <ListItem {...row(item)} person />}
      empty={{ title: t('attendance.board.empty'), icon: 'chart-box-outline' }}
      twoLine
    />
  );
}
