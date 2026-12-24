import { useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { type ActionHeaders } from '@/hooks/useActionKey';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordForm } from '@/hooks/useRecordForm';
import { goBack } from '@/navigation/goBack';
import {
  CONTACT_FIELDS,
  type ContactBody,
  createContactSchema,
  EMPTY_CONTACT,
  toContactBody,
  toContactValues,
} from '@/validation/contacts';

import { supplierContactsApi } from '../api/suppliersApi';
import { suppliers, MANAGE_SUPPLIERS, useSupplierContactQuery } from './useProcurementQueries';

const REFRESH = [suppliers.keys.all];

/** Somebody to talk to at a supplier: a new entry, or one's details, with deleting it. */
export function useSupplierContactFormScreen() {
  const { t } = useTranslation();
  const { supplierId = '' } = useLocalSearchParams<{ supplierId: string }>();
  const api = supplierContactsApi(supplierId);
  const form = useRecordForm({
    param: 'contactId',
    permissions: { create: MANAGE_SUPPLIERS, update: MANAGE_SUPPLIERS },
    useRecord: (id, enabled) => useSupplierContactQuery(supplierId, id, enabled),
    send: {
      // A new one works there.
      create: ({ active: _active, ...body }: ContactBody, headers?: ActionHeaders) =>
        api.create(body, headers),
      update: api.update,
    },
    refresh: REFRESH,
    schema: createContactSchema,
    empty: EMPTY_CONTACT,
    toValues: toContactValues,
    toBody: toContactBody,
    apiFields: CONTACT_FIELDS,
    titles: {
      create: 'contacts.new',
      update: 'contacts.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
  const actions = useDeleteAction({
    send: api.remove,
    refresh: REFRESH,
    record: form.record,
    name: form.record?.name ?? '',
    message: t('procurement.suppliers.contactDelete'),
    onDeleted: goBack,
  });
  return {
    screen: { ...form.screen, actions },
    control: form.form.control,
    editing: form.editing,
  };
}
