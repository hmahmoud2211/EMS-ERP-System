import { router } from 'expo-router';

import { wholeListQuery } from '@/api';
import { ContactsGroup } from '@/components';
import { ROUTES } from '@/config/routes';

import type { CustomerRead } from '../api/crmApi';
import { useContactsQuery } from '../hooks/useCrmQueries';

/** The people to talk to at a customer, for whoever may change it to add to. */
export function ContactsTab({ customer }: { customer: CustomerRead }) {
  const query = useContactsQuery(customer.id);
  const customerId = customer.id;
  const changes = customer.can_update
    ? {
        onAdd: () => router.push({ pathname: ROUTES.newCustomerContact, params: { customerId } }),
        onEdit: (contactId: string) =>
          router.push({ pathname: ROUTES.customerContact, params: { customerId, contactId } }),
      }
    : {};
  return <ContactsGroup query={wholeListQuery(query, query.data ?? [])} {...changes} />;
}
