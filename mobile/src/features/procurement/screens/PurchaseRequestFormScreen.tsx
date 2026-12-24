import { FormScreen } from '@/components';

import { RequestFields } from '../components/RequestFields';
import { RequestLines } from '../components/RequestLines';
import { usePurchaseRequestFormScreen } from '../hooks/usePurchaseRequestFormScreen';

/** A new purchase request, or one that may still change: the route says which. */
export function PurchaseRequestFormScreen() {
  const { screen, fields } = usePurchaseRequestFormScreen();
  return (
    <FormScreen {...screen}>
      <RequestFields {...fields} />
      <RequestLines {...fields} />
    </FormScreen>
  );
}
