import { FormScreen } from '@/components';

import { PriceFields } from '../components/PriceFields';
import { useSupplierPriceFormScreen } from '../hooks/useSupplierPriceFormScreen';

/** A new price of a supplier, or one: the route says which (`/new` or `/[priceId]`). */
export function SupplierPriceFormScreen() {
  const { screen, fields } = useSupplierPriceFormScreen();
  return (
    <FormScreen {...screen}>
      <PriceFields {...fields} />
    </FormScreen>
  );
}
