import { FormScreen } from '@/components';

import { CustomerFields } from '../components/CustomerFields';
import { useCustomerFormScreen } from '../hooks/useCustomerFormScreen';

/** A new customer, or a customer's details: the route says which (`/new` or `/edit`). */
export function CustomerFormScreen() {
  const { screen, fields } = useCustomerFormScreen();
  return (
    <FormScreen {...screen}>
      <CustomerFields {...fields} />
    </FormScreen>
  );
}
