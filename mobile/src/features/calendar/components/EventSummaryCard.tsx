import { useTranslation } from 'react-i18next';

import { AppCard, AppText, DetailRow, LifecycleBadge } from '@/components';
import { useLocalizedName } from '@/localization';

import type { EventRead } from '../api/calendarApi';
import { useEventWhen } from '../hooks/useEventWhen';
import { useReminderLabel } from '../hooks/useReminderLabel';

/** What an event is, when and where, who planned it, and who sees it. */
export function EventSummaryCard({ event }: { event: EventRead }) {
  const { t } = useTranslation();
  const name = useLocalizedName();
  const when = useEventWhen();
  const reminder = useReminderLabel();
  const { department } = event;
  return (
    <AppCard>
      {event.status === 'cancelled' && <LifecycleBadge status={event.status} />}
      {event.description ? <AppText>{event.description}</AppText> : null}
      <DetailRow label={t('calendar.fields.when')} value={when(event)} />
      {event.location ? (
        <DetailRow label={t('calendar.fields.location')} value={event.location} />
      ) : null}
      <DetailRow
        label={t('calendar.fields.type')}
        value={t(`calendar.types.${event.event_type}`)}
      />
      <DetailRow
        label={t('calendar.fields.audience')}
        value={
          department
            ? name(department.name_en, department.name_ar)
            : t(`calendar.audiences.${event.visibility}`)
        }
      />
      <DetailRow label={t('calendar.fields.organizer')} value={event.organizer?.display_name} />
      <DetailRow
        label={t('calendar.fields.reminder')}
        value={reminder(event.remind_minutes_before)}
      />
    </AppCard>
  );
}
