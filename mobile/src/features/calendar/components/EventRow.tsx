import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { LifecycleBadge, ListItem, StatusBadge } from '@/components';
import { ROUTES } from '@/config/routes';
import { useLifecycleLabel } from '@/hooks/useLifecycleLabel';

import type { EventListItem } from '../api/calendarApi';
import { useEventWhen } from '../hooks/useEventWhen';
import { isOver } from '../utils/eventDays';
import { EVENT_ICONS } from '../utils/eventLooks';
import { joinDetails } from '@/localization';

export interface EventRowProps {
  event: EventListItem;
  /** In a list under its day's name, which the row then leaves out. */
  day?: boolean;
}

/** An event in a list: what, when, where, and whether it still needs the user's answer. */
export function EventRow({ event, day }: EventRowProps) {
  const { t } = useTranslation();
  const when = useEventWhen();
  const lifecycle = useLifecycleLabel();
  const cancelled = event.status === 'cancelled';
  const asks = !cancelled && event.my_response === 'pending' && !isOver(event);
  const details = joinDetails([when(event, { day }), event.location]);
  const status = cancelled ? lifecycle(event.status) : asks && t('calendar.needsAnswer');
  return (
    <ListItem
      title={event.title}
      subtitle={details}
      icon={EVENT_ICONS[event.event_type]}
      trailing={
        cancelled ? (
          <LifecycleBadge status={event.status} />
        ) : (
          asks && <StatusBadge label={t('calendar.needsAnswer')} tone="warning" />
        )
      }
      accessibilityLabel={[event.title, details, status]
        .filter(Boolean)
        .join(t('app.listSeparator'))}
      onPress={() => router.push({ pathname: ROUTES.calendarEvent, params: { eventId: event.id } })}
    />
  );
}
