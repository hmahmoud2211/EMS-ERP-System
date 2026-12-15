import { useTranslation } from 'react-i18next';

import { ActionList, QueryState, ScreenContainer } from '@/components';

import { AttendeeList } from '../components/AttendeeList';
import { EventSummaryCard } from '../components/EventSummaryCard';
import { InvitationCard } from '../components/InvitationCard';
import { useEventScreen } from '../hooks/useEventScreen';

/** An event: the user's answer to it, what it is, who is invited, and what may be done. */
export function EventScreen() {
  const { t } = useTranslation();
  const { query, event, actions } = useEventScreen();
  if (!event) {
    return (
      <ScreenContainer title={t('calendar.event')}>
        <QueryState query={query} />
      </ScreenContainer>
    );
  }
  return (
    <ScreenContainer scroll title={event.title}>
      {actions.invitation && <InvitationCard {...actions.invitation} />}
      <EventSummaryCard event={event} />
      <AttendeeList attendees={event.attendees} />
      <ActionList title={t('actions.title')} items={actions.items} />
    </ScreenContainer>
  );
}
