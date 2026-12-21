import { router } from 'expo-router';
import { useCallback, useMemo } from 'react';
import { useWatch } from 'react-hook-form';
import { useTranslation } from 'react-i18next';

import type { SelectOption } from '@/components';
import { ROUTES } from '@/config/routes';
import { useReminderOptions } from '@/features/calendar';
import { useCustomerSource, useOpportunitySource, useOwnerChoice } from '@/features/crm';
import { useCurrencyOptions } from '@/features/settings';
import type { ActionHeaders } from '@/hooks/useActionKey';
import { useRecordForm } from '@/hooks/useRecordForm';
import { useTimeZone } from '@/localization';
import { usePermissions } from '@/permissions';

import { type TenderRead, tendersApi } from '../api/tendersApi';
import { KIND_LABELS, TENDER_KINDS } from '../constants/tenderLooks';
import { createTenderSchema, type TenderValues } from '../schemas/tenderSchemas';
import { EMPTY_TENDER, type TenderBody, toTenderBody, toTenderValues } from '../utils/tenderValues';
import { AFTER_TENDER_CHANGE, CREATE, tenders, UPDATE } from './useTenderQueries';
import { useTenderText } from './useTenderText';

const FIELDS = Object.keys(EMPTY_TENDER) as (keyof TenderValues)[];

const send = {
  create: ({ customer_id: customer, reminder, fields }: TenderBody, headers?: ActionHeaders) =>
    tendersApi.create(
      { customer_id: customer, submission_remind_minutes_before: reminder, ...fields },
      headers,
    ),
  update: (id: string, { fields, version }: TenderBody & { version: number }) =>
    tendersApi.update(id, { ...fields, version }),
};

/** A new tender opens in the form's place; an edited one is under it. */
function afterSave(tender: TenderRead, created: boolean) {
  if (!created && router.canGoBack()) router.back();
  else router.replace({ pathname: ROUTES.tender, params: { tenderId: tender.id } });
}

/** A new tender for an issuer, with its submission deadline, or one that is still open. */
export function useTenderFormScreen() {
  const { t } = useTranslation();
  const text = useTenderText();
  const timeZone = useTimeZone();
  const { can } = usePermissions();
  const { form, record, editing, screen } = useRecordForm({
    param: 'tenderId',
    permissions: { create: CREATE, update: UPDATE },
    useRecord: tenders.useOne,
    send,
    refresh: AFTER_TENDER_CHANGE,
    schema: createTenderSchema,
    empty: EMPTY_TENDER,
    toValues: useCallback((tender: TenderRead) => toTenderValues(tender, timeZone), [timeZone]),
    toBody: (values: TenderValues) => toTenderBody(values, timeZone),
    apiFields: FIELDS,
    titles: {
      create: 'tenders.new',
      update: 'tenders.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: afterSave,
  });
  const { control } = form;
  const customer = useWatch({ control, name: 'customer_id' });
  const opportunities = useOpportunitySource(customer);
  const currencies = useCurrencyOptions(screen.allowed);
  const chosenCurrency = record?.currency_code;
  return {
    screen,
    fields: {
      control,
      editing,
      kinds: TENDER_KINDS.map((kind) => ({ value: kind, label: t(KIND_LABELS[kind]) })),
      customers: useCustomerSource(),
      customerLabel: record ? text.customer(record) : undefined,
      /** An opportunity belongs to one customer. */
      onCustomer: () => form.setValue('opportunity_id', null),
      // Whoever sees no pipeline links none: the API would not show it to them.
      opportunities: customer && can('crm.view') ? opportunities : null,
      opportunityLabel: record?.opportunity?.title ?? null,
      currencies: useMemo((): SelectOption[] => {
        const options = currencies ?? [];
        const kept = !chosenCurrency || options.some(({ value }) => value === chosenCurrency);
        return kept ? options : [{ value: chosenCurrency, label: chosenCurrency }, ...options];
      }, [currencies, chosenCurrency]),
      reminders: useReminderOptions(null),
      owner: useOwnerChoice(editing ? UPDATE : CREATE, record?.owner),
    },
  };
}
export type TenderFieldsProps = ReturnType<typeof useTenderFormScreen>['fields'];
