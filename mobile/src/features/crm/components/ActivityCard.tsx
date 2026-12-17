import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow, LifecycleBadge } from '@/components';
import { useReminderLabel } from '@/features/calendar';
import { useFormatters } from '@/localization';

import type { ActivityRead } from '../api/crmApi';
import { useActivityText } from '../hooks/useActivityText';

/** What an activity is, when, and with whom, then what was written before and after it. */
export function ActivityCard({ activity }: { activity: ActivityRead }) {
  const { t } = useTranslation();
  const format = useFormatters();
  const reminder = useReminderLabel();
  const { kind, status } = useActivityText()(activity);
  const minutes = activity.remind_minutes_before;
  return (
    <>
      <AppCard>
        <AppText variant="title" accessibilityRole="header">
          {activity.subject}
        </AppText>
        <LifecycleBadge status={status} />
        <DetailRow label={t('crm.activities.fields.kind')} value={kind} />
        <DetailRow
          label={t('crm.activities.fields.when')}
          value={format.dateTime(activity.scheduled_at)}
        />
        {activity.contact && (
          <DetailRow label={t('crm.opportunities.fields.contact')} value={activity.contact.name} />
        )}
        <DetailRow label={t('crm.activities.fields.owner')} value={activity.owner?.display_name} />
        {minutes !== null && (
          <DetailRow label={t('crm.activities.fields.reminder')} value={reminder(minutes)} />
        )}
      </AppCard>
      {activity.notes ? (
        <AppCard title={t('crm.customers.fields.notes')}>
          <AppText>{activity.notes}</AppText>
        </AppCard>
      ) : null}
      {activity.result ? (
        <AppCard title={t('crm.activities.fields.result')}>
          <AppText>{activity.result}</AppText>
        </AppCard>
      ) : null}
    </>
  );
}
