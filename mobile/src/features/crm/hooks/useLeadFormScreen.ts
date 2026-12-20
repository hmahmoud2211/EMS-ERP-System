import { router, useLocalSearchParams } from 'expo-router';
import { useMemo } from 'react';
import { useWatch } from 'react-hook-form';

import { ROUTES } from '@/config/routes';
import { useRecordForm } from '@/hooks/useRecordForm';

import { type LeadRead, leadsApi } from '../api/crmApi';
import { createLeadSchema, type LeadValues } from '../schemas/pipelineSchemas';
import { EMPTY_LEAD, toLeadBody, toLeadValues } from '../utils/pipelineValues';
import { CREATE, customers, leads, UPDATE } from './useCrmQueries';
import { useCustomerSource } from './useCrmSources';
import { useCrmText } from './useCrmText';
import { useCurrencyCodes } from './useCurrencyCodes';
import { useOwnerChoice } from './useOwnerChoice';
import { useEntrySource } from './useSetUpQueries';

const FIELDS = (Object.keys(EMPTY_LEAD) as (keyof LeadValues)[]).filter((f) => f !== 'value');

/** A new lead opens in the form's place; an edited one is under it already. */
function afterSave(lead: LeadRead, created: boolean) {
  if (!created && router.canGoBack()) router.back();
  else router.replace({ pathname: ROUTES.lead, params: { leadId: lead.id } });
}

/** A new lead, of a customer where it was started from one's page, or a lead's details. */
export function useLeadFormScreen() {
  const text = useCrmText();
  const { customerId } = useLocalSearchParams<{ customerId?: string }>();
  const form = useRecordForm({
    param: 'leadId',
    permissions: { create: CREATE, update: UPDATE },
    useRecord: leads.useOne,
    send: { create: leadsApi.create, update: leadsApi.update },
    refresh: [leads.keys.all],
    schema: createLeadSchema,
    empty: useMemo(() => ({ ...EMPTY_LEAD, customer_id: customerId ?? null }), [customerId]),
    toValues: toLeadValues,
    toBody: toLeadBody,
    apiFields: FIELDS,
    titles: {
      create: 'crm.leads.new',
      update: 'crm.leads.edit',
      created: 'records.done.created',
      saved: 'records.done.saved',
    },
    onSaved: afterSave,
  });
  const { record } = form;
  const { control } = form.form;
  const known = useWatch({ control, name: 'customer_id' }) !== null;
  const startedFrom = customers.useOne(customerId).data;
  return {
    screen: form.screen,
    fields: {
      control,
      /** Of a customer that is kept already: its name is no question. */
      known,
      customers: useCustomerSource(),
      customerLabel: text.named(record ? record.customer : startedFrom),
      sources: useEntrySource('sources'),
      sourceLabel: text.named(record?.source),
      currencies: useCurrencyCodes(form.screen.allowed, record?.value?.currency),
      owner: useOwnerChoice(form.editing ? UPDATE : CREATE, record?.owner),
    },
  };
}
export type LeadFieldsProps = ReturnType<typeof useLeadFormScreen>['fields'];
