import { FormScreen } from '@/components';

import { SupplierFields } from '../components/SupplierFields';
import { useSupplierFormScreen } from '../hooks/useSupplierFormScreen';

/** A new supplier, or a supplier's details: the route says which (`/new` or `/edit`). */
export function SupplierFormScreen() {
  const { screen, fields } = useSupplierFormScreen();
  return (
    <FormScreen {...screen}>
      <SupplierFields {...fields} />
    </FormScreen>
  );
}
