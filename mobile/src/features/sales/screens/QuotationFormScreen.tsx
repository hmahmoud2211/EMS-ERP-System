import { FormScreen } from '@/components';

import { QuotationFields } from '../components/QuotationFields';
import { useQuotationFormScreen } from '../hooks/useQuotationFormScreen';

/** A new quotation, or the terms of its current revision: the route says which (`/new` or
 * `/edit`). */
export function QuotationFormScreen() {
  const { screen, fields } = useQuotationFormScreen();
  return (
    <FormScreen {...screen}>
      <QuotationFields {...fields} />
    </FormScreen>
  );
}
