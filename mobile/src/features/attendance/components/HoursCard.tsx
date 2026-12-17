import { useState } from 'react';
import { useTranslation } from 'react-i18next';

import { AppCard, AppTabs, QueryState } from '@/components';
import { useFormatters } from '@/localization';

import { useWorkedHours } from '../hooks/useWorkedHours';
import { HoursChart } from './HoursChart';

const SPANS = ['7', '14', '30'] as const;

/** The user's own hours at work, over as many days as they choose. */
export function HoursCard() {
  const { t } = useTranslation();
  const format = useFormatters();
  const [span, setSpan] = useState<(typeof SPANS)[number]>('7');
  const hours = useWorkedHours(Number(span));
  return (
    <AppCard title={t('attendance.hoursChart.title')}>
      <AppTabs
        tabs={SPANS.map((value) => ({ value, label: format.days(value) }))}
        value={span}
        onChange={setSpan}
      />
      {hours.query.data ? <HoursChart hours={hours} /> : <QueryState query={hours.query} />}
    </AppCard>
  );
}
