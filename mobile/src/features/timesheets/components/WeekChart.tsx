import { useTranslation } from 'react-i18next';

import { BarChart } from '@/components';
import { useDayTitle } from '@/hooks/useDayTitle';
import { useFormatters } from '@/localization';
import { weekdayOf } from '@/utils/month';

import type { WeekDay } from '../utils/weeks';

/** A week's hours by day. */
export function WeekChart({ days }: { days: readonly WeekDay[] }) {
  const { t } = useTranslation();
  const format = useFormatters();
  const dayTitle = useDayTitle();
  return (
    <BarChart
      caption={t('timesheets.week.byDay')}
      bars={days.map(({ date, minutes }) => ({
        key: date,
        label: format.weekday(weekdayOf(date), 'short'),
        value: minutes === 0 ? null : minutes,
        detail: t('dashboard.statLabel', {
          label: dayTitle(date),
          value: minutes === 0 ? t('timesheets.days.none') : format.duration(minutes),
        }),
      }))}
    />
  );
}
