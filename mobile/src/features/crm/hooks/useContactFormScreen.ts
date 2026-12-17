import { useLocalSearchParams } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { type ActionHeaders } from '@/hooks/useActionKey';
import { useDeleteAction } from '@/hooks/useDeleteAction';
import { useRecordForm } from '@/hooks/useRecordForm';
import { goBack } from '@/navigation/goBack';

import { contactsApi } from '../api/crmApi';
import { type ContactValues, createContactSchema } from '../schemas/customerSchemas';
import {
  type ContactBody,
  EMPTY_CONTACT,
  toContactBody,
  toContactValues,
} from '../utils/customerValues';
import { customers, UPDATE, useContactQuery } from './useCrmQueries';

const REFRESH = [customers.keys.all];

/** Somebody to talk to at a customer: a new entry, or one's details, with deleting it. */
export function useContactFormScreen() {
  const { t } = useTranslation();
  const { customerId = '' } = useLocalSearchParams<{ customerId: string }>();
  const api = contactsApi(customerId);
  const form = useRecordForm({
    param: 'contactId',
    permissions: { create: UPDATE, update: UPDATE },
    useRecord: (id, enabled) => useContactQuery(customerId, id, enabled),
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
    apiFields: Object.keys(EMPTY_CONTACT) as (keyof ContactValues)[],
    titles: {
      create: 'crm.contacts.new',
      update: 'crm.contacts.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
  });
  const actions = useDeleteAction({
    send: api.remove,
    refresh: REFRESH,
    record: form.record,
    name: form.record?.name ?? '',
    message: t('crm.contacts.deleteMessage'),
    onDeleted: goBack,
  });
  return {
    screen: { ...form.screen, actions },
    control: form.form.control,
    editing: form.editing,
  };
}
