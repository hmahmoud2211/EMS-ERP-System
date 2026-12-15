import { useTranslation } from 'react-i18next';

import { ListGroup, ListItem, StatusBadge } from '@/components';

import type { AttendeeRead } from '../api/calendarApi';
import { RESPONSE_LOOKS } from '../utils/eventLooks';

/** The people invited to an event, each with their answer. */
export function AttendeeList({ attendees }: { attendees: readonly AttendeeRead[] }) {
  const { t } = useTranslation();
  return (
    <ListGroup title={t('calendar.fields.attendees')}>
      {attendees.map(({ user, response }, index) => (
        <ListItem
          key={user?.id ?? index}
          title={user?.display_name ?? t('calendar.someone')}
          trailing={
            <StatusBadge
              label={t(`calendar.responses.${response}`)}
              {...RESPONSE_LOOKS[response]}
            />
          }
        />
      ))}
    </ListGroup>
  );
}
