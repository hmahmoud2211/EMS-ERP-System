import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { AppText, DashboardWidget, LifecycleBadge } from '@/components';
import { ROUTES } from '@/config/routes';
import { useToday } from '@/hooks/useToday';
import { useFormatters } from '@/localization';

import { useOwnWeek } from '../hooks/useOwnWeek';
import { useTimesheetText } from '../hooks/useTimesheetText';
import { totalMinutes } from '../utils/weeks';

/** On Home: what the user's own week adds up to so far, also what isn't sent yet. */
export function TimesheetWidget() {
  const { t } = useTranslation();
  const format = useFormatters();
  const text = useTimesheetText();
  const own = useOwnWeek(useToday(), true);
  const { week } = own;
  const { fetchStatus, error, refetch } = own.query;
  const query = { data: week ?? undefined, fetchStatus, error, refetch };
  return (
    <DashboardWidget
      title={t('timesheets.widget')}
      icon="clipboard-text-clock-outline"
      onPress={() => router.push(ROUTES.timesheets)}
      query={query}
    >
      {week && (
        <>
          {week.sheet && <LifecycleBadge status={week.sheet.status} />}
          <AppText variant="title">
            {t('timesheets.week.total', {
              duration: format.duration(totalMinutes(week.entries)),
            })}
          </AppText>
          <AppText tone="secondary">{text.week(week.startsOn, week.endsOn)}</AppText>
        </>
      )}
    </DashboardWidget>
  );
}
