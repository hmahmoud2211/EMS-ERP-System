import { FormScreen } from '@/components';

import { RfqFields } from '../components/RfqFields';
import { useRfqFormScreen } from '../hooks/useRfqFormScreen';

/** A new request for quotation, or one that may still change: the route says which. */
export function RfqFormScreen() {
  const { screen, fields } = useRfqFormScreen();
  return (
    <FormScreen {...screen}>
      <RfqFields {...fields} />
    </FormScreen>
  );
}
