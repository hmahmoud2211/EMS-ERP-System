import { ContactFields, FormScreen } from '@/components';

import { useSupplierContactFormScreen } from '../hooks/useSupplierContactFormScreen';

/** Somebody to talk to at a supplier: the route says which, or a new one. */
export function SupplierContactFormScreen() {
  const { screen, control, editing } = useSupplierContactFormScreen();
  return (
    <FormScreen {...screen}>
      <ContactFields control={control} editing={editing} />
    </FormScreen>
  );
}
