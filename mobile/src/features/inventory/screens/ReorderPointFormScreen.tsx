import { FormScreen } from '@/components';

import { ReorderFields } from '../components/ReorderFields';
import { useReorderPointFormScreen } from '../hooks/useReorderPointFormScreen';

/** A new reorder point, or one: the route says which (`/new` or `/[ruleId]`). */
export function ReorderPointFormScreen() {
  const { screen, fields } = useReorderPointFormScreen();
  return (
    <FormScreen {...screen}>
      <ReorderFields {...fields} />
    </FormScreen>
  );
}
