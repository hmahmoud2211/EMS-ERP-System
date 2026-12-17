import { useTranslation } from 'react-i18next';

import { MonthList } from '@/components';

import { useMonth } from '../hooks/useMonth';
import { EventRow } from './EventRow';

export interface MonthViewProps {
  /** The chosen day, which a new event starts from. */
  day: string;
  onDay: (day: string) => void;
}

/** A month, and under it the events of the day chosen in it. */
export function MonthView({ day, onDay }: MonthViewProps) {
  const { t } = useTranslation();
  return (
    <MonthList
      {...useMonth(day, onDay)}
      day={day}
      keyExtractor={(event) => event.id}
      renderItem={(event) => <EventRow event={event} day />}
      empty={{ title: t('calendar.nothingPlanned'), icon: 'calendar' }}
    />
  );
}
