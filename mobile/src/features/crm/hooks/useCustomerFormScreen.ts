import { router } from 'expo-router';
import { useTranslation } from 'react-i18next';

import { ROUTES } from '@/config/routes';
import { useCurrencyOptions } from '@/features/settings';
import { type ActionHeaders } from '@/hooks/useActionKey';
import { useRecordForm } from '@/hooks/useRecordForm';

import { type CustomerRead, customersApi } from '../api/crmApi';
import { createCustomerSchema, type CustomerValues } from '../schemas/customerSchemas';
import {
  type CustomerBody,
  EMPTY_CUSTOMER,
  toCustomerBody,
  toCustomerValues,
} from '../utils/customerValues';
import { CREATE, customers, UPDATE } from './useCrmQueries';
import { useCrmText } from './useCrmText';
import { useOwnerChoice } from './useOwnerChoice';
import { useSameCustomer } from './useSameCustomer';
import { useEntrySource } from './useSetUpQueries';

const FIELDS = Object.keys(EMPTY_CUSTOMER) as (keyof CustomerValues)[];

/** A new customer opens in the form's place; an edited one is under it already. */
function afterSave(customer: CustomerRead, created: boolean) {
  if (!created && router.canGoBack()) router.back();
  else router.replace({ pathname: ROUTES.customer, params: { customerId: customer.id } });
}

/** A new customer, or one's details. Another of the same name is asked about first (D-121). */
export function useCustomerFormScreen() {
  const { t } = useTranslation();
  const text = useCrmText();
  const keep = useSameCustomer();
  const form = useRecordForm({
    param: 'customerId',
    permissions: { create: CREATE, update: UPDATE },
    useRecord: customers.useOne,
    send: {
      create: (body: CustomerBody, headers?: ActionHeaders) =>
        keep((allow, keys) => customersApi.create({ ...body, ...allow }, keys), headers),
      update: (id, body: CustomerBody & { version: number }) =>
        keep((allow) => customersApi.update(id, { ...body, ...allow })),
    },
    refresh: [customers.keys.all],
    schema: createCustomerSchema,
    empty: EMPTY_CUSTOMER,
    toValues: toCustomerValues,
    toBody: toCustomerBody,
    apiFields: FIELDS,
    titles: {
      create: 'crm.customers.new',
      update: 'crm.customers.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: afterSave,
  });
  const { record } = form;
  const currencies = useCurrencyOptions(form.screen.allowed) ?? [];
  return {
    screen: form.screen,
    fields: {
      control: form.form.control,
      kinds: (['company', 'individual'] as const).map((value) => ({
        value,
        label: t(`crm.customers.kinds.${value}`),
      })),
      segments: useEntrySource('segments'),
      segmentLabel: text.named(record?.segment),
      currencies: [{ value: '', label: t('crm.customers.baseCurrency') }, ...currencies],
      owner: useOwnerChoice(form.editing ? UPDATE : CREATE, record?.owner),
    },
  };
}
export type CustomerFieldsProps = ReturnType<typeof useCustomerFormScreen>['fields'];
