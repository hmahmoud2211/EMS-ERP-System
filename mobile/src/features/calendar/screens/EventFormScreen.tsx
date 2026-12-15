import { FormScreen } from '@/components';

import { EventFields } from '../components/EventFields';
import { useEventFormScreen } from '../hooks/useEventFormScreen';

/** A new event, or an event's changes. */
export function EventFormScreen() {
  const { screen, fields } = useEventFormScreen();
  return (
    <FormScreen {...screen}>
      <EventFields {...fields} />
    </FormScreen>
  );
}
