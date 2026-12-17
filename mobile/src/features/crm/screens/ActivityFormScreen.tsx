import { FormScreen } from '@/components';

import { ActivityFields } from '../components/ActivityFields';
import { useActivityFormScreen } from '../hooks/useActivityFormScreen';

/** A new activity, or an activity's details: the route says which (`/new` or `/edit`). */
export function ActivityFormScreen() {
  const { screen, fields } = useActivityFormScreen();
  return (
    <FormScreen {...screen}>
      <ActivityFields {...fields} />
    </FormScreen>
  );
}
