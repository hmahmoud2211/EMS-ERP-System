import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import type { ActionItem } from '@/components';
import { ROUTES } from '@/config/routes';
import { useRecordAction } from '@/hooks/useRecordAction';

import { type EventRead, eventsApi } from '../api/calendarApi';
import { isOver } from '../utils/eventDays';
import { events } from './useCalendarQueries';

export type EventAnswer = 'accepted' | 'declined';
type Change = { name: 'respond'; response: EventAnswer } | { name: 'cancel'; version: number };

/** Answering an invitation, and changing or cancelling the event for whoever may. */
export function useEventActions(event: EventRead | undefined) {
  const { t } = useTranslation();
  const action = useRecordAction(
    ({ id, change }: { id: string; change: Change }, headers) => {
      const { name, ...body } = change;
      return eventsApi.act(id, name, body, headers);
    },
    [events.keys.all],
  );
  if (!event) return { items: [], invitation: null };
  const { id, version } = event;
  const cancel = () =>
    action.run({
      send: { id, change: { name: 'cancel', version } },
      confirm: {
        title: t('calendar.cancel.title'),
        message: t('calendar.cancel.message'),
        confirmLabel: t('calendar.cancel.action'),
        destructive: true,
      },
      done: t('calendar.cancel.done'),
    });
  const answer = (response: EventAnswer) =>
    action.run({
      send: { id, change: { name: 'respond', response } },
      done: t(`calendar.answered.${response}`),
    });
  const scheduled = event.status === 'scheduled';
  const items: ActionItem[] = [];
  if (scheduled && event.can_update) {
    items.push({
      key: 'edit',
      label: t('actions.edit'),
      icon: 'pencil-outline',
      onPress: () => router.push({ pathname: ROUTES.editCalendarEvent, params: { eventId: id } }),
    });
    if (!isOver(event)) {
      items.push({
        key: 'cancel',
        label: t('calendar.cancel.action'),
        icon: 'calendar-remove-outline',
        destructive: true,
        onPress: () => void cancel(),
      });
    }
  }
  return {
    items,
    /** The user's own invitation, until the event is cancelled or over. */
    invitation:
      scheduled && !isOver(event) && event.my_response !== null
        ? {
            response: event.my_response,
            sending: action.sending,
            answer: (response: EventAnswer) => void answer(response),
          }
        : null,
  };
}
