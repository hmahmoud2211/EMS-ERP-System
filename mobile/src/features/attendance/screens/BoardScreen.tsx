import { useTranslation } from 'react-i18next';

import { AppButton, ListScreen, PeriodSwitcher } from '@/components';

import { DayRow } from '../components/DayRow';
import { DepartmentPicker } from '../components/DepartmentPicker';
import { useBoardScreen } from '../hooks/useBoardScreen';

/** Who is in on a day, who was late, and who is missing. */
export function BoardScreen() {
  const { t } = useTranslation();
  const { day, today, backToToday, department, row, ...list } = useBoardScreen();
  return (
    <ListScreen
      {...list}
      title={t('attendance.board.title')}
      searchLabel={t('attendance.board.search')}
      header={
        <>
          <PeriodSwitcher
            {...day}
            previousLabel={t('attendance.board.previousDay')}
            nextLabel={t('attendance.board.nextDay')}
          />
          {backToToday && (
            <AppButton label={t('calendar.today')} onPress={backToToday} variant="tertiary" />
          )}
          <DepartmentPicker picker={department.picker} />
        </>
      }
      keyExtractor={(item) => item.employee.id}
      renderItem={(item) => {
        const each = row(item);
        return <DayRow day={each.day} today={today} title={each.title} onPress={each.open} />;
      }}
      empty={{ title: t('attendance.board.empty'), icon: 'account-clock-outline' }}
      twoLine
    />
  );
}
