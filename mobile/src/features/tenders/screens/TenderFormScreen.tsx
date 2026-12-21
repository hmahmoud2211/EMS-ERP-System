import { FormScreen } from '@/components';

import { TenderFields } from '../components/TenderFields';
import { useTenderFormScreen } from '../hooks/useTenderFormScreen';

/** A new tender, or one that is still open: the route says which (`/new` or `/edit`). */
export function TenderFormScreen() {
  const { screen, fields } = useTenderFormScreen();
  return (
    <FormScreen {...screen}>
      <TenderFields {...fields} />
    </FormScreen>
  );
}
