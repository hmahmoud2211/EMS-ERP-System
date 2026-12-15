import { useTranslation } from 'react-i18next';

import { AppText, DataList, SectionHeader } from '@/components';
import { useFormatters, useLocalizedName } from '@/localization';

import { useMonth } from '../hooks/useMonth';
import { EventRow } from './EventRow';
import { MonthGrid } from './MonthGrid';

export interface MonthViewProps {
  /** The chosen day, which a new event starts from. */
  day: string;
  onDay: (day: string) => void;
}

/** A month, and under it the events of the day chosen in it. */
export function MonthView({ day, onDay }: MonthViewProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const grid = useMonth(day, onDay);
  const kind = grid.kinds.get(day);
  const { holiday } = kind ?? {};
  const note = holiday
    ? t(kind?.kind === 'half_holiday' ? 'calendar.halfHoliday' : 'calendar.holiday', {
        name: name(holiday.name_en, holiday.name_ar),
      })
    : kind?.kind === 'day_off' && t('calendar.dayOff');
  return (
    <DataList
      query={grid.dayList}
      keyExtractor={(event) => event.id}
      renderItem={(event) => <EventRow event={event} day />}
      header={
        <>
          <MonthGrid grid={grid} day={day} />
          <SectionHeader
            title={format.calendarDate(day, 'long')}
            action={
              day === grid.today
                ? undefined
                : { label: t('calendar.today'), onPress: () => grid.choose(grid.today) }
            }
          />
          {note && <AppText tone="secondary">{note}</AppText>}
        </>
      }
      empty={{ title: t('calendar.nothingPlanned'), icon: 'calendar' }}
      twoLine
    />
  );
}
