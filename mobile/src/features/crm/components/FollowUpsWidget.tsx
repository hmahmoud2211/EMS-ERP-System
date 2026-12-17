import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { AppText, DashboardRow, DashboardWidget } from '@/components';
import { ROUTES } from '@/config/routes';
import { useSessionSummary } from '@/hooks/useSessionSummary';
import { joinDetails } from '@/localization';

import { useActivityText } from '../hooks/useActivityText';
import { activities } from '../hooks/useCrmQueries';

const SHOWN = 3;

/** On Home, for whoever works with customers: what they planned, what is due first. */
export function FollowUpsWidget() {
  const { t } = useTranslation();
  const describe = useActivityText();
  const userId = useSessionSummary()?.userId ?? '';
  const query = activities.useList('', userId !== '', {
    owner_user_id: userId,
    status: 'planned',
    sort: 'scheduled_at',
    limit: SHOWN,
  });
  return (
    <DashboardWidget
      title={t('crm.widgets.followUps')}
      icon="calendar-clock-outline"
      onPress={() => router.push(ROUTES.crmActivities)}
      query={query}
    >
      {query.items.length === 0 && (
        <AppText tone="secondary">{t('crm.widgets.nothingPlanned')}</AppText>
      )}
      {query.items.map((activity) => {
        const { title, with: about, when } = describe(activity);
        return (
          <DashboardRow
            key={activity.id}
            title={title}
            detail={joinDetails([about, when])}
            onPress={() =>
              router.push({ pathname: ROUTES.crmActivity, params: { activityId: activity.id } })
            }
          />
        );
      })}
    </DashboardWidget>
  );
}
