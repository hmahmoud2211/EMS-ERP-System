import { useTranslation } from 'react-i18next';

import { AppCard, DetailRow } from '@/components';
import { joinDetails, useFormatters, useLocalizedName } from '@/localization';

import type { AttendanceDay } from '../api/attendanceApi';
import { useDayText } from '../hooks/useDayText';
import { ALL_FIGURES, dayFigures, dayStatus } from '../utils/dayStatus';
import { DayStatusBadge } from './DayStatusBadge';

export interface DayCardProps {
  day: AttendanceDay;
  today: string;
  /** Translated; the day's date where a screen shows more than the day. */
  title?: string;
}

/** What was planned for a day, and what it came to. */
export function DayCard({ day, today, title }: DayCardProps) {
  const { t } = useTranslation();
  const format = useFormatters();
  const name = useLocalizedName();
  const text = useDayText();
  const { work } = day;
  const place = work?.business_location;
  return (
    <AppCard title={title}>
      <DayStatusBadge status={dayStatus(day, today)} />
      <DetailRow label={t('attendance.fields.plan')} value={text.plan(day)} />
      {work && (
        <DetailRow
          label={t('attendance.fields.where')}
          value={joinDetails([
            t(`attendance.modes.${work.work_mode}`),
            place && name(place.name_en, place.name_ar),
          ])}
        />
      )}
      {work && work.break_minutes > 0 && (
        <DetailRow
          label={t('attendance.fields.break')}
          value={format.duration(work.break_minutes)}
        />
      )}
      {dayFigures(day, ALL_FIGURES).map(({ figure, minutes }) => (
        <DetailRow
          key={figure}
          label={t(`attendance.figures.${figure}`)}
          value={format.duration(minutes)}
        />
      ))}
    </AppCard>
  );
}
