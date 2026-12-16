import { useTranslation } from 'react-i18next';

import { AppTabs, DataList, PeriodSwitcher } from '@/components';

import type { useDayList } from '../hooks/useDayList';
import { DayRow } from './DayRow';

export interface DayListProps {
  days: ReturnType<typeof useDayList>;
  open: (date: string) => void;
}

/** What was recorded, month by month, beside what is planned. */
export function DayList({ days, open }: DayListProps) {
  const { t } = useTranslation();
  const { month } = days;
  return (
    <DataList
      query={days.list}
      header={
        <>
          <AppTabs {...days.tabs} />
          {month && (
            <PeriodSwitcher
              {...month}
              previousLabel={t('calendar.previousMonth')}
              nextLabel={t('calendar.nextMonth')}
            />
          )}
        </>
      }
      keyExtractor={(day) => day.date}
      renderItem={(day) => <DayRow day={day} today={days.today} onPress={() => open(day.date)} />}
      empty={{ title: t('attendance.days.empty'), icon: 'calendar-check-outline' }}
      twoLine
    />
  );
}
