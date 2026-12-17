import { useTranslation } from 'react-i18next';

import { ListItem } from '@/components';

import type { AttendanceDay } from '../api/attendanceApi';
import { useDayText } from '../hooks/useDayText';
import { dayStatus } from '../utils/dayStatus';
import { DayStatusBadge } from './DayStatusBadge';

export interface DayRowProps {
  day: AttendanceDay;
  today: string;
  /** Whose day it is, on a list of people; the date otherwise. */
  title?: string;
  onPress: () => void;
}

/** One day of somebody: what was recorded or planned, and where it stands. */
export function DayRow({ day, today, title, onPress }: DayRowProps) {
  const { t } = useTranslation();
  const text = useDayText();
  const status = dayStatus(day, today);
  const heading = title ?? text.date(day.date);
  const summary = text.summary(day);
  return (
    <ListItem
      title={heading}
      subtitle={summary}
      person={title !== undefined}
      trailing={<DayStatusBadge status={status} />}
      accessibilityLabel={[heading, summary, t(`attendance.status.${status}`)].join(
        t('app.listSeparator'),
      )}
      onPress={onPress}
    />
  );
}
