import { router } from 'expo-router';
import { useMemo } from 'react';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import type { SelectOption } from '@/components';
import { ROUTES } from '@/config/routes';
import {
  useContactOptions,
  useCustomerSource,
  useOpportunitySource,
  useOwnerChoice,
} from '@/features/crm';
import { useCurrencyOptions } from '@/features/settings';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { useRecordForm } from '@/hooks/useRecordForm';
import { usePermissions } from '@/permissions';

import { quotationsApi, type QuotationRead } from '../api/salesApi';
import { createQuotationSchema, type QuotationValues } from '../schemas/salesSchemas';
import {
  EMPTY_QUOTATION,
  type QuotationBody,
  toQuotationBody,
  toQuotationValues,
} from '../utils/salesValues';
import { AFTER_QUOTATION_CHANGE, CREATE, quotations, UPDATE } from './useSalesQueries';
import { useSalesText } from './useSalesText';

const FIELDS = (Object.keys(EMPTY_QUOTATION) as (keyof QuotationValues)[]).filter(
  (field) => field !== 'discount',
);

const send = {
  create: ({ customer_id: customer, fields }: QuotationBody, headers?: ActionHeaders) =>
    quotationsApi.create({ customer_id: customer, ...fields }, headers),
  update: (id: string, { fields, version }: QuotationBody & { version: number }) =>
    quotationsApi.update(id, { ...fields, version }),
};

/** A new quotation opens in the form's place, to build its bill; an edited one is under it. */
function afterSave(quotation: QuotationRead, created: boolean) {
  if (!created && router.canGoBack()) router.back();
  else router.replace({ pathname: ROUTES.quotation, params: { quotationId: quotation.id } });
}

/** A new quotation for a customer, or the terms of its current revision while it may change. */
export function useQuotationFormScreen() {
  const { t } = useTranslation();
  const text = useSalesText();
  const { can } = usePermissions();
  const { form, record, editing, screen } = useRecordForm({
    param: 'quotationId',
    permissions: { create: CREATE, update: UPDATE },
    useRecord: quotations.useOne,
    send,
    refresh: AFTER_QUOTATION_CHANGE,
    schema: createQuotationSchema,
    empty: EMPTY_QUOTATION,
    toValues: toQuotationValues,
    toBody: toQuotationBody,
    apiFields: FIELDS,
    titles: {
      create: 'sales.new',
      update: 'sales.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: afterSave,
  });
  const { control } = form;
  const [customer, contact, discount] = useWatch({
    control,
    name: ['customer_id', 'contact_id', 'discount'],
  });
  const opportunities = useOpportunitySource(customer);
  const currencies = useCurrencyOptions(screen.allowed);
  const chosenCurrency = record?.revision.currency_code;
  return {
    screen,
    fields: {
      control,
      editing,
      discount,
      customers: useCustomerSource(),
      customerLabel: record ? text.customer(record.customer) : undefined,
      /** A contact and an opportunity belong to one customer. */
      onCustomer: () => {
        form.setValue('contact_id', '');
        form.setValue('opportunity_id', null);
      },
      contacts: useContactOptions(customer, contact),
      // Whoever sees no pipeline links none: the API would not show it to them.
      opportunities: customer && can('crm.view') ? opportunities : null,
      opportunityLabel: record?.opportunity?.title ?? null,
      currencies: useMemo((): SelectOption[] => {
        const options = currencies ?? [];
        const kept = !chosenCurrency || options.some(({ value }) => value === chosenCurrency);
        return kept ? options : [{ value: chosenCurrency, label: chosenCurrency }, ...options];
      }, [currencies, chosenCurrency]),
      discounts: [
        { value: 'none', label: t('sales.discounts.none') },
        { value: 'percent', label: t('sales.discounts.percent') },
        { value: 'amount', label: t('sales.discounts.amount') },
      ],
      owner: useOwnerChoice(editing ? UPDATE : CREATE, record?.owner),
    },
  };
}
export type QuotationFieldsProps = ReturnType<typeof useQuotationFormScreen>['fields'];
