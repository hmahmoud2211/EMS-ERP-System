import { router } from 'expo-router';

import { wholeListQuery } from '@/api';
import { ContactsGroup } from '@/components';
import { ROUTES } from '@/config/routes';

import type { SupplierRead } from '../api/suppliersApi';
import { useSupplierContactsQuery } from '../hooks/useProcurementQueries';

/** The people to talk to at a supplier, for whoever may change it to add to. */
export function SupplierContacts({ supplier }: { supplier: SupplierRead }) {
  const query = useSupplierContactsQuery(supplier.id);
  const supplierId = supplier.id;
  const changes = supplier.can_manage
    ? {
        onAdd: () => router.push({ pathname: ROUTES.newSupplierContact, params: { supplierId } }),
        onEdit: (contactId: string) =>
          router.push({ pathname: ROUTES.supplierContact, params: { supplierId, contactId } }),
      }
    : {};
  return <ContactsGroup query={wholeListQuery(query, query.data ?? [])} {...changes} />;
}
