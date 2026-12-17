import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow, LifecycleBadge } from '@/components';

import { useTimesheetText } from '../hooks/useTimesheetText';
import type { WeekDay } from '../utils/weeks';
import { WeekChart } from './WeekChart';

export interface WeekSummaryProps {
  /** Translated: "This week", or nothing under the week's own heading. */
  title?: string;
  minutes: number;
  /** All seven. */
  days: readonly WeekDay[];
  /** None while the week has no sheet. */
  status?: string;
  number?: string | null;
  /** Whose, and which week, where the screen doesn't say so already. */
  employee?: string;
  week?: string;
}

/** A week at a glance: where it stands, and what it adds up to. */
export function WeekSummary({
  title,
  minutes,
  days,
  status,
  number,
  employee,
  week,
}: WeekSummaryProps) {
  const { t } = useTranslation();
  const text = useTimesheetText();
  return (
    <AppCard title={title}>
      {status && <LifecycleBadge status={status} />}
      {employee && <DetailRow label={t('timesheets.fields.employee')} value={employee} />}
      {week && <DetailRow label={t('timesheets.fields.week')} value={week} />}
      <AppText variant="metric" accessibilityLiveRegion="polite">
        {text.total(minutes)}
      </AppText>
      {minutes > 0 && <WeekChart days={days} />}
      {number && <DetailRow label={t('timesheets.fields.number')} value={number} ltr />}
    </AppCard>
  );
}
