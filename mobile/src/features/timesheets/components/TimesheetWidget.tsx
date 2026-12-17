import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { KPICard, LifecycleBadge, MiniBars } from '@/components';
import { ROUTES } from '@/config/routes';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';
import { useToday } from '@/hooks/useToday';
import { useFormatters } from '@/localization';

import { useOwnWeek } from '../hooks/useOwnWeek';
import { useTimesheetText } from '../hooks/useTimesheetText';
import { daysOf, totalMinutes } from '../utils/weeks';

/** On Home: what the user's own week adds up to so far, also what isn't sent yet. */
export function TimesheetWidget() {
  const { t } = useTranslation();
  const format = useFormatters();
  const text = useTimesheetText();
  const label = useLifecycleLabel();
  const { week, query } = useOwnWeek(useToday(), true);
  const { fetchStatus, error, refetch } = query;
  const minutes = totalMinutes(week?.entries ?? []);
  const status = week?.sheet?.status;
  return (
    <KPICard
      label={t('timesheets.widget')}
      icon="clipboard-text-clock-outline"
      tone="accent"
      value={minutes === 0 ? t('timesheets.days.none') : format.duration(minutes)}
      detail={week ? text.week(week.startsOn, week.endsOn) : undefined}
      note={status && label(status)}
      onPress={() => router.push(ROUTES.timesheets)}
      query={{ data: week ?? undefined, fetchStatus, error, refetch }}
    >
      {week && minutes > 0 && (
        <MiniBars values={daysOf(week.startsOn, week.entries).map((day) => day.minutes)} />
      )}
      {status && <LifecycleBadge status={status} />}
    </KPICard>
  );
}
